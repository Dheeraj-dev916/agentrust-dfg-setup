import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from audit_log import LOG_PATH, ROOT, pseudonym, verify_chain
from gateway import CUSTOMERS_PATH


def values(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from values(item)
    elif isinstance(value, list):
        for item in value:
            yield from values(item)
    else:
        yield value


def contains_raw_values(records, customers):
    customer_values = list(values(customers))
    for record in records:
        metadata = {key: value for key, value in record.items() if key != "index"}
        for value in values(metadata):
            for raw in customer_values:
                if isinstance(value, str) and isinstance(raw, str) and raw and raw in value:
                    return True
                if type(value) is type(raw) and value == raw:
                    return True
    return False


def tamper_test(records):
    middle = sorted(range(1, len(records) - 1), key=lambda offset: abs(offset - len(records) // 2))
    target = next((offset for offset in middle if "deny" in records[offset]["decisions"].values()), None)
    if target is None:
        print("FAIL tamper test needs an interior record with a denied field")
        return False
    edited = json.loads(json.dumps(records))
    decisions = edited[target]["decisions"]
    field = next(field for field, decision in decisions.items() if decision == "deny")
    decisions[field] = "allow"
    passed = True
    with TemporaryDirectory() as directory:
        path = Path(directory) / "audit.jsonl"
        for label, sample in (("edited decision", edited), ("deleted record", records[:target] + records[target + 1:])):
            path.write_text("".join(json.dumps(record) + "\n" for record in sample))
            broken = verify_chain(path)
            caught = broken == target + 1
            print(f"{'PASS' if caught else 'FAIL'} {label}: verification returned broken index {broken}"
                  f" (expected {target + 1})")
            passed &= caught
    return passed


def write_findings(records, customer):
    expected_lookup = dict.fromkeys(("first_name", "city", "plan"), "allow")
    start = next(
        (i for i in range(len(records) - 6, -1, -1)
         if records[i].get("tool") == "lookup_customer" and records[i].get("decisions") == expected_lookup),
        None,
    )
    if start is None:
        raise ValueError("Scenario evidence differs from the expected policy or data copy")
    lookup, contact, denied, search, blocked, access = records[start:start + 6]
    report = f"access_report_{pseudonym(customer['customer_id'])}"
    report_data = json.loads((ROOT / "out" / f"{report}.json").read_text())
    if (lookup["decisions"] != dict.fromkeys(("first_name", "city", "plan"), "allow")
            or contact["decisions"] != dict.fromkeys(("email", "phone"), "redact")
            or denied["decisions"] != dict.fromkeys(("national_id", "health_note"), "deny")
            or search["decisions"] != dict.fromkeys(("customer_id", "first_name", "city", "plan", "order_count"), "allow")
            or blocked["decisions"] != dict.fromkeys(customer, "deny")
            or access["decisions"] != dict.fromkeys(customer, "allow")
            or access.get("human_approval", {}).get("approver_id") != pseudonym("Privacy Officer", "approver")
            or access["subject_ids"] != [pseudonym(customer["customer_id"])]
            or report_data["data_copy"] != customer):
        raise ValueError("Scenario evidence differs from the expected policy or data copy")
    (ROOT / "out" / "findings.md").write_text(f"""# GDPR demo findings

Verdicts apply to the mechanisms exercised by the demo.

| Provision | Evidence | Suggested verdict |
| --- | --- | --- |
| Art. 5(1)(c) minimisation | Audit {lookup['index']}–{search['index']} and gateway tests. Only permitted fields and masked contact values reached the agent. | Confirmed |
| Art. 5(1)(f) integrity | `audit.jsonl` passed verification. Both tamper tests detected the first affected record. | Confirmed for audit integrity |
| Art. 5(2) accountability | Audit {lookup['index']}–{access['index']} captured decisions, the policy bundle hash and the pseudonymous approval. | Confirmed for boundary traceability |
| Art. 25 by design and default | Audit {denied['index']} and {blocked['index']} and default-deny tests. Protected fields, unknown fields and agent access requests were blocked. | Confirmed for the demo policy |
| Art. 15 access | Audit {access['index']} and [data copy]({report}.md). The verified copy contains every field for the chosen subject. Controller details remain pending. | Downgraded to data-copy support |
| Art. 5(1)(e) / Art. 17 log tension | `audit.jsonl` passed the raw-value scan. Subject pseudonyms remain linkable. Retention and erasure handling were outside the exercise. | Downgraded to reduced log exposure |
""", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--findings", action="store_true")
    args = parser.parse_args()
    broken = verify_chain(LOG_PATH)
    if broken is not None:
        print(f"FAIL audit chain at record {broken}")
        return 1
    print("PASS audit chain")
    records = [json.loads(line) for line in LOG_PATH.read_text().splitlines()]
    customers = json.loads(CUSTOMERS_PATH.read_text())
    tamper_passed = tamper_test(records)
    scan_passed = not contains_raw_values(records, customers)
    print(f"{'PASS' if scan_passed else 'FAIL'} raw customer values scan")
    if not (tamper_passed and scan_passed):
        return 1
    if args.findings:
        try:
            write_findings(records, next(row for row in customers if row["customer_id"] == "C003"))
        except (ValueError, OSError, KeyError) as error:
            print(f"FAIL findings evidence: {error}")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
