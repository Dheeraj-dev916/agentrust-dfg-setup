import json
from pathlib import Path
from datetime import datetime, timezone

INPUT = Path("evidence/audit-bundle.json")
OUTPUT_JSON = Path("evidence/incident-review.json")
OUTPUT_MD = Path("evidence/incident-review.md")


def main():
    bundle = json.loads(INPUT.read_text(encoding="utf-8-sig"))
    entries = bundle.get("entries", [])

    if not entries:
        raise ValueError("Audit bundle contains no entries.")

    session_ids = {entry.get("session_id") for entry in entries}
    if len(session_ids) != 1 or None in session_ids:
        raise ValueError("Inconsistent or missing session IDs.")

    denied_calls = []
    allowed_calls = []

    for entry in entries:
        if entry.get("entry_type") != "tool_call":
            continue

        event = {
            "sequence_number": entry.get("sequence_number"),
            "timestamp_utc": entry.get("timestamp_utc"),
            "call_id": entry.get("call_id"),
            "tool_name": entry.get("tool_name"),
            "policy_decision": entry.get("policy_decision"),
            "policy_rule_matched": entry.get("policy_rule_matched"),
            "request_payload_hash": entry.get("request_payload_hash"),
            "response_payload_hash": entry.get("response_payload_hash"),
            "entry_hash": entry.get("entry_hash"),
        }

        decision = str(entry.get("policy_decision", "")).lower()

        if decision == "deny":
            denied_calls.append(event)
        elif decision == "allow":
            allowed_calls.append(event)

    findings = []

    for event in denied_calls:
        findings.append({
            "finding_type": "policy_denial",
            "severity": "review_required",
            "status": "open_for_human_review",
            "tool_name": event["tool_name"],
            "sequence_number": event["sequence_number"],
            "timestamp_utc": event["timestamp_utc"],
            "call_id": event["call_id"],
            "reason": event["policy_rule_matched"],
            "evidence_entry_hash": event["entry_hash"],
            "recommended_review": [
                "Confirm whether the requested operation was expected.",
                "Review the applicable Cedar policy and authorization scope.",
                "Check whether repeated or related denied requests exist.",
                "Record the reviewer, decision, and any corrective action."
            ]
        })

    report = {
        "report_type": "NIST AI RMF demo incident review",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "session_id": next(iter(session_ids)),
        "source_evidence": str(INPUT),
        "bundle_signature_present": bool(bundle.get("bundle_signature")),
        "event_summary": {
            "total_entries": len(entries),
            "allowed_tool_calls": len(allowed_calls),
            "denied_tool_calls": len(denied_calls),
            "findings_requiring_review": len(findings),
        },
        "allowed_calls": allowed_calls,
        "denied_calls": denied_calls,
        "findings": findings,
        "limitations": [
            "This report is generated from the supplied audit bundle only.",
            "A policy denial is not automatically a confirmed security incident.",
            "Human review and incident disposition are not automated.",
            "The presence of a bundle signature does not itself establish "
            "signature validity; use cmcp verify for cryptographic verification.",
            "This report does not establish that a complete incident-response "
            "program is operational."
        ]
    }

    OUTPUT_JSON.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8"
    )

    lines = [
        "# Incident Review Report",
        "",
        f"- Session ID: `{report['session_id']}`",
        f"- Generated: `{report['generated_at_utc']}`",
        f"- Source: `{report['source_evidence']}`",
        f"- Bundle signature present: `{report['bundle_signature_present']}`",
        "",
        "## Event Summary",
        "",
        f"- Total audit entries: {len(entries)}",
        f"- Allowed calls: {len(allowed_calls)}",
        f"- Denied calls: {len(denied_calls)}",
        f"- Findings requiring review: {len(findings)}",
        "",
        "## Findings",
        ""
    ]

    if not findings:
        lines.append("No policy-denial findings were detected.")
    else:
        for index, finding in enumerate(findings, start=1):
            lines.extend([
                f"### Finding {index}: {finding['tool_name']}",
                "",
                f"- Classification: `{finding['finding_type']}`",
                f"- Severity: `{finding['severity']}`",
                f"- Status: `{finding['status']}`",
                f"- Time: `{finding['timestamp_utc']}`",
                f"- Reason: {finding['reason']}",
                f"- Evidence entry hash: `{finding['evidence_entry_hash']}`",
                "",
                "**Recommended human review:**",
                ""
            ])
            lines.extend(f"- {item}" for item in finding["recommended_review"])
            lines.append("")

    lines.extend([
        "## Limitations",
        "",
        *[f"- {item}" for item in report["limitations"]],
        ""
    ])

    OUTPUT_MD.write_text("\n".join(lines), encoding="utf-8")

    print("Incident review generated.")
    print(f"Session: {report['session_id']}")
    print(f"Allowed calls: {len(allowed_calls)}")
    print(f"Denied calls: {len(denied_calls)}")
    print(f"Findings requiring review: {len(findings)}")
    print(f"JSON report: {OUTPUT_JSON}")
    print(f"Markdown report: {OUTPUT_MD}")


if __name__ == "__main__":
    main()
