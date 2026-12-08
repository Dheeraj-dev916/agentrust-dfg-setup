import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(DEMO_ROOT))

from access_request import CONTROLLER_INPUT, write_report
from audit_log import ROOT, pseudonym, verify_chain
from gateway import Gateway, mask
from verify import contains_raw_values


class DemoTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.output = Path(directory.name)
        self.log = self.output / "audit.jsonl"
        self.gateway = Gateway(log_path=self.log)
        self.officer = Gateway(log_path=self.log, officer=True)

    def records(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def test_lookup_rules_and_audit(self):
        fields = ["first_name", "city", "plan", "email", "phone", "national_id", "health_note",
                  "source", "clover@example.com"]
        rows, decisions, message = self.gateway.lookup_customer("C003", fields)
        self.assertEqual(rows, [{
            "first_name": "Clover", "city": "Sample Bay", "plan": "Demo Basic",
            "email": "c***@example.com", "phone": "***0103",
        }])
        self.assertIn("Denied by policy", message)
        self.assertEqual(list(decisions.values()), ["allow"] * 3 + ["redact"] * 2 + ["deny"] * 4)
        self.gateway.lookup_customer("C003", ["national_id", "health_note"])
        self.gateway.lookup_customer("missing", ["first_name"])
        self.gateway.purpose = "unlisted_purpose"
        self.assertEqual(self.gateway.lookup_customer("C003", ["first_name"])[0], [])
        records = self.records()
        self.assertEqual(len(records), 4)
        self.assertEqual(records[0]["subject_ids"], [pseudonym("C003")])
        self.assertFalse(contains_raw_values(records, self.gateway.customers))
        self.assertTrue(contains_raw_values([{"metadata": "leak: clover@example.com"}], self.gateway.customers))
        self.assertIsNone(verify_chain(self.log))

    def test_search(self):
        rows, decisions, _ = self.gateway.search_customers("Sample Bay")
        self.assertEqual(len(rows), 5)
        expected = dict.fromkeys(("customer_id", "first_name", "city", "plan", "order_count"), "allow")
        self.assertEqual(decisions, expected)
        self.assertTrue(all(row.keys() == expected.keys() for row in rows))
        self.assertEqual(self.records()[0]["subject_ids"], [pseudonym(row["customer_id"]) for row in rows])

    def test_access_requires_role_and_approval(self):
        for gateway, approval in ((self.gateway, ""), (self.gateway, "Privacy Officer"), (self.officer, " ")):
            rows, decisions, message = gateway.access_request("C003", approval)
            self.assertEqual(rows, [])
            self.assertEqual(set(decisions.values()), {"deny"})
            self.assertIn("Denied by policy", message)
        self.assertEqual(len(self.records()), 3)
        self.assertTrue(all("human_approval" not in record for record in self.records()))
        missing_approval = subprocess.run(
            [sys.executable, str(ROOT / "access_request.py"), "--customer", "C003"],
            capture_output=True, text=True,
        )
        self.assertNotEqual(missing_approval.returncode, 0)
        self.assertIn("--approved-by", missing_approval.stderr)

    def test_access_copy_and_audit(self):
        report = write_report(self.officer, "C003", "Privacy Officer", self.output)
        payload = json.loads(report.with_suffix(".json").read_text())
        customer = next(row for row in self.officer.customers if row["customer_id"] == "C003")
        self.assertEqual(payload["data_copy"], customer)
        information = payload["supplementary_information"]
        for field in ("purposes", "recipients", "retention"):
            self.assertEqual(information[field], CONTROLLER_INPUT)
        self.assertEqual(information["source"], customer["source"])
        markdown = report.with_suffix(".md").read_text(encoding="utf-8")
        self.assertEqual(json.loads(markdown.split("```")[1].removeprefix("json\n")), customer)
        self.assertIn(information["rights"], markdown)
        record, = self.records()
        self.assertEqual(record["human_approval"]["approver_id"], pseudonym("Privacy Officer", "approver"))
        self.assertEqual(record["subject_ids"], [pseudonym("C003")])
        self.assertEqual(record["decisions"], dict.fromkeys(customer, "allow"))
        self.assertFalse(contains_raw_values([record], self.officer.customers))
        self.assertIsNone(verify_chain(self.log))

    def test_chain_rejects_bad_signature_and_malformed_record(self):
        self.gateway.lookup_customer("C003", ["first_name"])
        self.gateway.lookup_customer("C003", ["national_id"])
        records = self.records()
        records[1]["signature"] = "0" * 64
        self.log.write_text("\n".join(map(json.dumps, records)) + "\n")
        self.assertEqual(verify_chain(self.log), 2)
        self.log.write_text(json.dumps(records[0]) + "\nnull\n")
        self.assertEqual(verify_chain(self.log), 2)

    def test_mask_handles_short_and_non_string_values(self):
        self.assertEqual(mask("email", "clover@example.com"), "c***@example.com")
        self.assertEqual(mask("phone", "+1-202-555-0103"), "***0103")
        self.assertEqual(mask("phone", "abc"), "***")
        self.assertEqual(mask("phone", "abcd"), "***")
        self.assertEqual(mask("phone", 12345), "***2345")
        self.assertEqual(mask("phone", 12), "***")
