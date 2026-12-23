import json
import logging
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(DEMO_ROOT))

from access_request import CONTROLLER_INPUT, write_report
from audit_log import (
    AuditLog,
    ENV_PSEUDONYM_KEY,
    ENV_SIGNING_KEY,
    ROOT,
    SessionKeys,
    load_keys,
    pseudonym,
    verify_chain,
)
from erasure_request import execute_erasure
from gateway import Gateway, mask
from memory_store import MemoryStore, scrub_text
from verify import contains_raw_values, tamper_test, verify_erasure


class DemoTests(unittest.TestCase):
    def setUp(self):
        gdpr_logger = logging.getLogger("gdpr_demo")
        previous_level = gdpr_logger.level
        gdpr_logger.setLevel(logging.CRITICAL)
        self.addCleanup(gdpr_logger.setLevel, previous_level)

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.output = Path(directory.name)
        self.log = self.output / "audit.jsonl"
        self.memory_path = self.output / "memory_store.json"
        self.keys = SessionKeys.generate()
        self.audit_log = AuditLog(path=self.log, keys=self.keys)
        self.memory_store = MemoryStore(path=self.memory_path)
        self.gateway = Gateway(audit_log=self.audit_log, memory_store=self.memory_store)
        self.officer = Gateway(audit_log=self.audit_log, memory_store=self.memory_store, officer=True)
        self.erasure_officer = Gateway(
            audit_log=self.audit_log,
            memory_store=self.memory_store,
            officer=True,
            purpose="subject_erasure",
        )

    def records(self):
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]

    def test_lookup_rules_and_audit(self):
        fields = [
            "first_name", "city", "plan", "email", "phone",
            "national_id", "health_note", "source", "clover@example.com",
        ]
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
        self.assertEqual(records[0]["subject_ids"], [self.audit_log.pseudonym("C003")])
        self.assertFalse(contains_raw_values(records, self.gateway.customers))
        self.assertTrue(contains_raw_values([{"metadata": "leak: clover@example.com"}], self.gateway.customers))
        # Shared values must not trigger false positives.
        self.assertFalse(contains_raw_values(
            [{"metadata": "Example web signup Demo Basic", "flag": True, "count": 0}],
            self.gateway.customers,
        ))
        self.assertIsNone(verify_chain(self.log, signing_key=self.keys.signing_key))

    def test_search(self):
        rows, decisions, _ = self.gateway.search_customers("Sample Bay")
        self.assertEqual(len(rows), 5)
        expected = dict.fromkeys(("customer_id", "first_name", "city", "plan", "order_count"), "allow")
        self.assertEqual(decisions, expected)
        self.assertTrue(all(row.keys() == expected.keys() for row in rows))
        self.assertEqual(
            self.records()[0]["subject_ids"],
            [self.audit_log.pseudonym(row["customer_id"]) for row in rows],
        )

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
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertNotEqual(missing_approval.returncode, 0)
        self.assertIn("--approved-by", missing_approval.stderr)

    def test_missing_customer_does_not_log_allow_all(self):
        rows, decisions, message = self.officer.access_request("DOES-NOT-EXIST", "Privacy Officer")
        self.assertEqual(rows, [])
        self.assertEqual(decisions, {})
        self.assertIn("Customer not found", message)
        self.assertFalse(self.log.exists())

        receipt, e_decisions, e_message = self.erasure_officer.erasure_request("DOES-NOT-EXIST", "Privacy Officer")
        self.assertIsNone(receipt)
        self.assertEqual(e_decisions, {})
        self.assertIn("Customer not found", e_message)
        self.assertFalse(self.log.exists())

    def test_access_copy_includes_pseudonymised_audit_history(self):
        self.gateway.lookup_customer("C003", ["first_name", "email"])
        self.gateway.search_customers("Sample Bay")
        report = write_report(self.officer, "C003", "Privacy Officer", self.output)
        payload = json.loads(report.with_suffix(".json").read_text(encoding="utf-8"))
        customer = next(row for row in self.officer.customers if row["customer_id"] == "C003")
        self.assertEqual(payload["data_copy"], customer)
        information = payload["supplementary_information"]
        for field in ("purposes", "recipients", "retention"):
            self.assertEqual(information[field], CONTROLLER_INPUT)
        self.assertEqual(information["source"], customer["source"])
        self.assertIn("excluded_system_fields", information)

        history = payload["audit_history"]
        self.assertEqual(len(history), 3)
        self.assertEqual([h["tool"] for h in history], ["lookup_customer", "search_customers", "access_request"])
        for entry in history:
            self.assertEqual(entry["subject_id_pseudonym"], self.audit_log.pseudonym("C003"))
            self.assertNotIn("signature", entry)
            self.assertNotIn("previous_hash", entry)
            self.assertNotIn("hash", entry)
            self.assertNotIn("subject_ids", entry)

        markdown = report.with_suffix(".md").read_text(encoding="utf-8")
        self.assertEqual(json.loads(markdown.split("```")[1].removeprefix("json\n")), customer)
        self.assertIn("## Pseudonymised audit history", markdown)
        self.assertIn(information["rights"], markdown)
        record = self.records()[-1]
        self.assertEqual(
            record["human_approval"]["approver_id"],
            pseudonym("Privacy Officer", "approver", key=self.keys.pseudonym_key),
        )
        self.assertEqual(record["subject_ids"], [self.audit_log.pseudonym("C003")])
        self.assertEqual(record["decisions"], dict.fromkeys(customer, "allow"))
        self.assertFalse(contains_raw_values([record], self.officer.customers))
        self.assertIsNone(verify_chain(self.log, signing_key=self.keys.signing_key))

    def test_memory_write_scrub_read_and_default_deny(self):
        entry, decisions, message = self.gateway.write_memory(
            "C003",
            "SESS-1",
            "support_note",
            "Contact clover@example.com or +1-202-555-0103; ID FAKE-NATIONAL-003 on 2026-12-24",
        )
        self.assertEqual(decisions, {"content": "redact"})
        self.assertIn("Scrubbed", message)
        self.assertNotIn("clover@example.com", entry["content"])
        self.assertNotIn("+1-202-555-0103", entry["content"])
        self.assertNotIn("FAKE-NATIONAL-003", entry["content"])
        self.assertIn("2026-12-24", entry["content"])
        self.assertIn("[REDACTED_EMAIL]", entry["content"])
        self.assertIn("[REDACTED_PHONE]", entry["content"])
        self.assertIn("[REDACTED_NATIONAL_ID]", entry["content"])
        self.assertEqual(entry["retention_tag"], "ephemeral_session")
        self.assertFalse(entry["erased"])

        entries, read_decisions, _ = self.gateway.read_memory("C003")
        self.assertEqual(read_decisions, {"content": "allow"})
        self.assertEqual(len(entries), 1)
        self.assertIn("C003", self.memory_store.cache)

        # Unauthorized role cannot write memory; unlisted purpose cannot read memory.
        denied_write, dw_dec, dw_msg = self.officer.write_memory("C003", "SESS-1", "note", "blocked")
        self.assertIsNone(denied_write)
        self.assertEqual(dw_dec, {"content": "deny"})
        self.assertIn("Denied by policy", dw_msg)

        unauthorized = Gateway(audit_log=self.audit_log, memory_store=self.memory_store, purpose="unlisted")
        denied_read, dr_dec, dr_msg = unauthorized.read_memory("C003")
        self.assertEqual(denied_read, [])
        self.assertEqual(dr_dec, {"content": "deny"})
        self.assertIn("Denied by policy", dr_msg)

        scrubbed, kinds = scrub_text("Clean note with no PII")
        self.assertEqual((scrubbed, kinds), ("Clean note with no PII", []))

    def test_erasure_default_deny_and_allowed_purge_with_reports(self):
        # Unauthorized erasure attempts must be denied.
        for gateway, approval in (
            (self.gateway, "Privacy Officer"),
            (self.officer, "Privacy Officer"),
            (self.erasure_officer, "  "),
        ):
            receipt, decisions, message = gateway.erasure_request("C003", approval, report_dir=self.output)
            self.assertIsNone(receipt)
            self.assertEqual(decisions, {"erasure": "deny"})
            self.assertIn("Denied by policy", message)

        # Create memory + reports for both C003 (to erase) and C001 (must remain).
        self.gateway.write_memory("C003", "SESS-1", "support_note", "Note for C003")
        self.gateway.write_memory("C001", "SESS-2", "support_note", "Note for C001")
        c003_report = write_report(self.officer, "C003", "Privacy Officer", self.output)
        c001_report = write_report(self.officer, "C001", "Privacy Officer", self.output)
        self.assertTrue(c003_report.with_suffix(".json").exists())
        self.assertTrue(c001_report.with_suffix(".json").exists())

        receipt, decisions, message = execute_erasure(
            self.erasure_officer, "C003", "Privacy Officer", output=self.output,
        )
        self.assertEqual(decisions, {"erasure": "allow"})
        self.assertEqual(message, "")
        self.assertEqual(receipt["status"], "erased")
        self.assertEqual(receipt["art_19_notification"]["status"], "placeholder_not_sent")
        self.assertIn("not anonymised", receipt["pseudonym_notice"])
        self.assertFalse(c003_report.with_suffix(".json").exists())
        self.assertFalse(c003_report.with_suffix(".md").exists())
        self.assertTrue(c001_report.with_suffix(".json").exists())
        self.assertTrue(c001_report.with_suffix(".md").exists())
        self.assertNotIn("C003", self.memory_store.cache)
        self.assertEqual([e["subject_id"] for e in self.memory_store.read_entries()], ["C001"])

        records = self.records()
        passed, issues = verify_erasure(receipt["snapshot"], self.memory_store, self.output, records)
        self.assertTrue(passed, f"Unexpected erasure issues: {issues}")

        # Negative test: leaking a unique email or memory_id must be caught.
        leaked_passed, leaked_issues = verify_erasure(
            receipt["snapshot"], self.memory_store, self.output,
            [{"index": 99, "note": "clover@example.com"}],
        )
        self.assertFalse(leaked_passed)
        self.assertTrue(leaked_issues)

        # Shared values must NOT trigger false positives in erasure verification.
        shared_passed, shared_issues = verify_erasure(
            receipt["snapshot"], self.memory_store, self.output,
            [{"index": 99, "note": "Example web signup Demo Basic", "flag": True, "n": 0}],
        )
        self.assertTrue(shared_passed, f"False positive on shared values: {shared_issues}")

    def test_erasure_legal_hold_and_identity_placeholder(self):
        self.gateway.write_memory(
            "C004", "SESS-H1", "support_note", "Dispute record", retention_tag="legal_hold",
        )
        held, decisions, message = execute_erasure(
            self.erasure_officer, "C004", "Privacy Officer", output=self.output,
        )
        self.assertEqual(decisions, {"erasure": "deny"})
        self.assertEqual(held["status"], "retained_legal_hold")
        self.assertIn("Art. 17(3)", message)
        self.assertEqual(len(self.memory_store.read_entries("C004")), 1)
        self.assertEqual(self.records()[-1]["status"], "retained_legal_hold")

        rejected, r_dec, _ = execute_erasure(
            self.erasure_officer, "C004", "Privacy Officer", output=self.output, identity_verified=False,
        )
        self.assertEqual(r_dec, {"erasure": "deny"})
        self.assertEqual(rejected["status"], "rejected_identity")

    def test_chain_rejects_bad_signature_malformed_and_tail_truncation(self):
        self.gateway.lookup_customer("C003", ["first_name"])
        self.gateway.lookup_customer("C003", ["national_id"])
        self.gateway.lookup_customer("C003", ["city"])
        records = self.records()
        passed, _ = tamper_test(records, signing_key=self.keys.signing_key)
        self.assertTrue(passed)

        # Direct tail truncation check.
        truncated = self.output / "truncated.jsonl"
        truncated.write_text("\n".join(map(json.dumps, records[:-1])) + "\n", encoding="utf-8")
        self.assertIsNone(verify_chain(truncated, signing_key=self.keys.signing_key))
        self.assertEqual(verify_chain(truncated, signing_key=self.keys.signing_key, expected_count=3), 3)

        records[1]["signature"] = "0" * 64
        self.log.write_text("\n".join(map(json.dumps, records)) + "\n", encoding="utf-8")
        self.assertEqual(verify_chain(self.log, signing_key=self.keys.signing_key), 2)
        self.log.write_text(json.dumps(records[0]) + "\nnull\n", encoding="utf-8")
        self.assertEqual(verify_chain(self.log, signing_key=self.keys.signing_key), 2)

    def test_key_handling_and_no_hardcoded_keys(self):
        audit_src = (ROOT / "audit_log.py").read_text(encoding="utf-8")
        self.assertNotIn("dev3-demo-pseudonym-key", audit_src)
        self.assertNotIn("dev3-demo-signing-key", audit_src)

        hex_a = "ab" * 32
        hex_b = "cd" * 32
        loaded_hex = load_keys(env={ENV_PSEUDONYM_KEY: hex_a, ENV_SIGNING_KEY: hex_b})
        self.assertEqual(loaded_hex.pseudonym_key, bytes.fromhex(hex_a))
        self.assertEqual(loaded_hex.signing_key, bytes.fromhex(hex_b))

        loaded_utf8 = load_keys(env={ENV_PSEUDONYM_KEY: "alpha-pass", ENV_SIGNING_KEY: "beta-pass"})
        self.assertEqual(loaded_utf8.pseudonym_key, b"alpha-pass")
        self.assertEqual(loaded_utf8.signing_key, b"beta-pass")

        ephemeral_a = load_keys(env={})
        ephemeral_b = load_keys(env={})
        self.assertEqual(len(ephemeral_a.pseudonym_key), 32)
        self.assertNotEqual(ephemeral_a.signing_key, ephemeral_b.signing_key)

        with self.assertRaises(ValueError):
            load_keys(env={ENV_PSEUDONYM_KEY: "only-one-set"})

        existing_log = self.output / "existing.jsonl"
        existing_log.write_text("{}\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            load_keys(require_env_if_exists=existing_log, env={})

        # Standalone verify.py must fail clearly if out/audit.jsonl exists without env vars.
        clean_env = {k: v for k, v in os.environ.items() if k not in (ENV_PSEUDONYM_KEY, ENV_SIGNING_KEY)}
        self.gateway.lookup_customer("C003", ["first_name"])
        if (ROOT / "out" / "audit.jsonl").exists():
            proc = subprocess.run(
                [sys.executable, str(ROOT / "verify.py")],
                capture_output=True, text=True, encoding="utf-8", env=clean_env,
            )
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn(ENV_PSEUDONYM_KEY, proc.stdout + proc.stderr)
        with mock.patch.dict(os.environ, clean_env, clear=True):
            with self.assertRaises(ValueError):
                load_keys(require_env_if_exists=self.log)

    def test_mask_handles_short_and_non_string_values(self):
        self.assertEqual(mask("email", "clover@example.com"), "c***@example.com")
        self.assertEqual(mask("phone", "+1-202-555-0103"), "***0103")
        self.assertEqual(mask("phone", "abc"), "***")
        self.assertEqual(mask("phone", "abcd"), "***")
        self.assertEqual(mask("phone", 12345), "***2345")
        self.assertEqual(mask("phone", 12), "***")
