import argparse
import json
import logging
from pathlib import Path
from tempfile import TemporaryDirectory

from audit_log import LOG_PATH, PSEUDONYM_NOTICE, ROOT, configure_logging, load_keys, pseudonym, verify_chain
from gateway import CUSTOMERS_PATH
from memory_store import MEMORY_PATH, MemoryStore

UNIQUE_CUSTOMER_FIELDS = (
    "email",
    "phone",
    "address",
    "date_of_birth",
    "national_id",
    "health_note",
    "orders",
)

logger = logging.getLogger("gdpr_demo.verify")


def _iter_values(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from _iter_values(item)
    elif isinstance(value, list):
        for item in value:
            yield from _iter_values(item)
    else:
        yield value


def extract_unique_values(customers):
    """Collect uniquely identifying string values from customer records.

    Intentionally excludes shared fields such as ``last_name`` ("Example"),
    ``source`` ("web signup"), ``plan`` ("Demo Basic"), booleans, and small ints
    to avoid false positives.
    """
    unique = set()
    for customer in customers:
        for field in UNIQUE_CUSTOMER_FIELDS:
            raw = customer.get(field)
            if isinstance(raw, list):
                for item in raw:
                    if isinstance(item, str) and item:
                        unique.add(item)
            elif isinstance(raw, str) and raw:
                unique.add(raw)
    return unique


def contains_raw_values(records, customers):
    unique_values = extract_unique_values(customers)
    exact_ids = {row["customer_id"] for row in customers if row.get("customer_id")}
    for record in records:
        metadata = {key: value for key, value in record.items() if key != "index"}
        for value in _iter_values(metadata):
            if not isinstance(value, str) or not value:
                continue
            if value in exact_ids:
                return True
            if any(raw in value for raw in unique_values):
                return True
    return False


def verify_erasure(snapshot, memory_store, report_dir, audit_records):
    """Verify erasure against a pre-deletion snapshot using unique fields and IDs.

    Returns ``(passed, issues)``. Shared values (e.g. "Example", "web signup",
    "Demo Basic", booleans, small ints) are intentionally excluded.
    """
    issues = []
    customer_id = snapshot["customer_id"]
    subject_pseudo = snapshot["subject_pseudonym"]
    customer = snapshot["customer"]
    memory_ids = {entry["memory_id"] for entry in snapshot.get("memory_entries", [])}

    remaining_entries = memory_store.read_entries(include_erased=True)
    for entry in remaining_entries:
        if entry.get("subject_id") == customer_id or entry.get("memory_id") in memory_ids:
            issues.append(f"Memory entry still present after erasure: {entry.get('memory_id')}")
    if customer_id in memory_store.cache:
        issues.append("Simulated cache still holds entries for erased subject")

    report_dir = Path(report_dir)
    if report_dir.exists():
        for report_path in report_dir.glob("access_report_*"):
            if subject_pseudo in report_path.name:
                issues.append(f"Access report file still present: {report_path.name}")
                continue
            if report_path.suffix == ".json":
                try:
                    payload = json.loads(report_path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                if payload.get("data_copy", {}).get("customer_id") == customer_id:
                    issues.append(f"Access report still contains erased subject data: {report_path.name}")

    unique_values = extract_unique_values([customer])
    for record in audit_records:
        metadata = {key: value for key, value in record.items() if key != "index"}
        for value in _iter_values(metadata):
            if not isinstance(value, str):
                continue
            if value == customer_id or any(raw in value for raw in unique_values):
                issues.append(f"Audit record #{record.get('index')} contains raw pre-deletion value")
                break

    return not issues, issues


def tamper_test(records, *, signing_key):
    middle = sorted(range(1, len(records) - 1), key=lambda offset: abs(offset - len(records) // 2))
    target = next((offset for offset in middle if "deny" in records[offset].get("decisions", {}).values()), None)
    if target is None:
        logger.warning("FAIL tamper test needs an interior record with a denied field")
        return False, []
    edited = json.loads(json.dumps(records))
    decisions = edited[target]["decisions"]
    field = next(field for field, decision in decisions.items() if decision == "deny")
    decisions[field] = "allow"
    passed = True
    results = []
    with TemporaryDirectory() as directory:
        path = Path(directory) / "audit.jsonl"
        cases = (
            ("edited decision", edited, None, target + 1),
            ("deleted record", records[:target] + records[target + 1:], None, target + 1),
            ("tail truncation", records[:-1], len(records), len(records)),
        )
        for label, sample, expected_count, expected_broken in cases:
            path.write_text("".join(json.dumps(record) + "\n" for record in sample), encoding="utf-8")
            broken = verify_chain(path, signing_key=signing_key, expected_count=expected_count)
            caught = broken == expected_broken
            line = (
                f"{'PASS' if caught else 'FAIL'} {label}: verification returned broken index "
                f"{broken} (expected {expected_broken})"
            )
            if caught:
                logger.info("%s", line)
            else:
                logger.warning("%s", line)
            results.append(line)
            passed &= caught
    return passed, results


def write_findings(
    records,
    customer,
    *,
    pseudonym_key,
    approver_name=None,
    report_data=None,
    report_name=None,
    erasure_receipt=None,
    held_receipt=None,
    output_dir=None,
):
    output_dir = Path(output_dir) if output_dir is not None else ROOT / "out"
    subject_pseudo = pseudonym(customer["customer_id"], key=pseudonym_key)
    report_file = report_name or f"access_report_{subject_pseudo}"
    if report_data is None:
        report_json_path = output_dir / f"{report_file}.json"
        if report_json_path.exists():
            report_data = json.loads(report_json_path.read_text(encoding="utf-8"))

    by_tool = {}
    for record in records:
        by_tool.setdefault(record.get("tool"), []).append(record)

    lookup_records = by_tool.get("lookup_customer", [])
    search_records = by_tool.get("search_customers", [])
    access_records = [
        r for r in by_tool.get("access_request", [])
        if r.get("decisions") == dict.fromkeys(customer, "allow")
        and r.get("subject_ids") == [subject_pseudo]
    ]
    blocked_access = [
        r for r in by_tool.get("access_request", [])
        if set(r.get("decisions", {}).values()) == {"deny"}
    ]
    memory_writes = by_tool.get("write_memory", [])
    erasure_records = by_tool.get("erasure_request", [])

    if not lookup_records or not search_records or not blocked_access or not access_records:
        raise ValueError("Audit trail is missing required tool-call or access_request evidence")

    access = access_records[-1]
    if approver_name and access.get("human_approval", {}).get("approver_id") != pseudonym(approver_name, "approver", key=pseudonym_key):
        raise ValueError("Approver pseudonym in audit record does not match expected approver")
    if report_data is not None and report_data.get("data_copy") != customer:
        raise ValueError("Access report data copy does not match expected customer record")

    denied_lookup = next((r for r in lookup_records if set(r.get("decisions", {}).values()) == {"deny"}), lookup_records[-1])
    mem_note = (
        f"Audit {', '.join(str(r['index']) for r in memory_writes)}. Synthetic PII patterns were scrubbed before storing mock memory."
        if memory_writes else "No memory writes recorded in this run."
    )
    erasure_note = (
        f"Audit {', '.join(str(r['index']) for r in erasure_records)}. "
        f"Erased status: {erasure_receipt['status'] if erasure_receipt else 'n/a'}; "
        f"held status: {held_receipt['status'] if held_receipt else 'n/a'}. {PSEUDONYM_NOTICE}"
        if erasure_records else f"No erasure requests recorded in this run. {PSEUDONYM_NOTICE}"
    )

    findings_path = output_dir / "findings.md"
    findings_path.write_text(
        f"""# GDPR demo findings

Verdicts apply strictly to the local Python stdlib simulation exercised by this demo. Not legal advice.

| Provision | Evidence | Suggested verdict |
| --- | --- | --- |
| Art. 5(1)(c) minimisation | Audit {lookup_records[0]['index']}–{search_records[-1]['index']} and {len(memory_writes)} memory write(s). Permitted fields, masked contacts, and scrubbed memory notes only. | Illustrates guardrail |
| Art. 5(1)(f) integrity | `audit.jsonl` passed chain verification with session keys. Tamper tests caught edited decision, deleted record, and tail truncation (requires external anchor in production). | Illustrates guardrail |
| Art. 5(2) accountability | Audit records capture decisions, `policy_bundle_hash`, and HMAC-pseudonymised approvals. | Illustrates boundary traceability |
| Art. 25 by design and default | Audit {denied_lookup['index']} and {blocked_access[0]['index']}. Protected, unlisted, and unauthorized requests default to deny. | Illustrates default-deny policy |
| Art. 15 access | Audit {access['index']}. Report includes full data copy plus subject's pseudonymised audit history (system internals excluded). Controller details remain pending. | Data-copy & audit-extract support |
| Art. 5(1)(e) / Art. 17 memory & erasure | {mem_note} {erasure_note} | Simulated lifecycle (static fixture retained) |
| Art. 19 notification | Mock placeholder logged on erasure; downstream notification not automated. | Placeholder only |
""",
        encoding="utf-8",
    )
    return findings_path


def verify_all(
    *,
    log_path=LOG_PATH,
    keys,
    expected_count=None,
    memory_store=None,
    erasure_snapshot=None,
    customer_id=None,
    approver_name=None,
    report_data=None,
    report_name=None,
    erasure_receipt=None,
    held_receipt=None,
    write_findings_file=False,
    output_dir=None,
):
    lines = []
    broken = verify_chain(log_path, signing_key=keys.signing_key, expected_count=expected_count)
    if broken is not None:
        msg = f"FAIL audit chain at record {broken}"
        logger.warning("%s", msg)
        return False, [msg]
    chain_msg = "PASS audit chain" + (f" (count={expected_count})" if expected_count is not None else "")
    logger.info("%s", chain_msg)
    lines.append(chain_msg)

    records = [json.loads(line) for line in Path(log_path).read_text(encoding="utf-8").splitlines() if line.strip()]
    customers = json.loads(CUSTOMERS_PATH.read_text(encoding="utf-8"))

    tamper_passed, tamper_lines = tamper_test(records, signing_key=keys.signing_key)
    lines.extend(tamper_lines)

    scan_passed = not contains_raw_values(records, customers)
    scan_msg = f"{'PASS' if scan_passed else 'FAIL'} raw unique customer values scan"
    if scan_passed:
        logger.info("%s", scan_msg)
    else:
        logger.warning("%s", scan_msg)
    lines.append(scan_msg)

    erasure_passed = True
    if erasure_snapshot is not None and memory_store is not None:
        target_dir = Path(output_dir) if output_dir is not None else Path(log_path).parent
        erasure_passed, issues = verify_erasure(erasure_snapshot, memory_store, target_dir, records)
        erasure_msg = (
            "PASS pre-deletion-snapshot erasure check"
            if erasure_passed else f"FAIL pre-deletion-snapshot erasure check: {'; '.join(issues)}"
        )
        if erasure_passed:
            logger.info("%s", erasure_msg)
        else:
            logger.warning("%s", erasure_msg)
        lines.append(erasure_msg)

    if not (tamper_passed and scan_passed and erasure_passed):
        return False, lines

    if write_findings_file:
        if customer_id is not None:
            customer = next((row for row in customers if row["customer_id"] == customer_id), None)
        else:
            allowed_access = [
                r for r in records
                if r.get("tool") == "access_request" and "allow" in r.get("decisions", {}).values()
            ]
            target_pseudos = set(allowed_access[-1].get("subject_ids", [])) if allowed_access else set()
            customer = next(
                (row for row in customers if pseudonym(row["customer_id"], key=keys.pseudonym_key) in target_pseudos),
                None,
            )
        if customer is None:
            target_label = customer_id or "auto-detected access_request subject"
            msg = f"FAIL findings evidence: customer_id not found ({target_label})"
            logger.error("%s", msg)
            lines.append(msg)
            return False, lines
        try:
            write_findings(
                records,
                customer,
                pseudonym_key=keys.pseudonym_key,
                approver_name=approver_name,
                report_data=report_data,
                report_name=report_name,
                erasure_receipt=erasure_receipt,
                held_receipt=held_receipt,
                output_dir=output_dir,
            )
        except (ValueError, OSError, KeyError) as error:
            msg = f"FAIL findings evidence: {error}"
            logger.error("%s", msg)
            lines.append(msg)
            return False, lines
    return True, lines


def main():
    configure_logging()
    parser = argparse.ArgumentParser(description="Verify audit chain, tamper checks, and optional findings.")
    parser.add_argument("--findings", action="store_true")
    parser.add_argument("--customer", help="Customer ID to verify in findings (defaults to first record).")
    parser.add_argument("--approved-by", help="Expected approver name for findings verification.")
    parser.add_argument("--expected-count", type=int, help="Expected number of records (tail-truncation anchor).")
    args = parser.parse_args()
    try:
        keys = load_keys(require_env_if_exists=LOG_PATH)
    except ValueError as error:
        logger.error("%s", error)
        return 1
    passed, _ = verify_all(
        log_path=LOG_PATH,
        keys=keys,
        expected_count=args.expected_count,
        memory_store=MemoryStore(MEMORY_PATH),
        customer_id=args.customer,
        approver_name=args.approved_by,
        write_findings_file=args.findings,
        output_dir=ROOT / "out",
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
