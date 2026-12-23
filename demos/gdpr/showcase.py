import argparse
import json
import logging
import subprocess
import sys
import webbrowser
from html import escape
from string import Template

import agent
from access_request import write_report
from audit_log import AuditLog, LOG_PATH, ROOT, SessionKeys, configure_logging
from erasure_request import execute_erasure
from gateway import Gateway
from memory_store import MEMORY_PATH, MemoryStore
from verify import verify_all

logger = logging.getLogger("gdpr_demo.showcase")


def evidence(data):
    return f"<pre>{escape(json.dumps(data, indent=2, ensure_ascii=False))}</pre>"


def field_comparison(results):
    labels = {"allow": "Visible", "redact": "Masked", "deny": "Hidden"}
    comparison = []
    for _, (rows, decisions, _) in results:
        returned = rows[0] if rows else {}
        for field, decision in decisions.items():
            field_name = escape(field.replace("_", " ").capitalize())
            value = (
                f"<code>{escape(str(returned[field]))}</code>" if field in returned
                else '<span class="hidden-value" aria-hidden="true"></span><span>Not sent</span>'
            )
            comparison.append(
                f'<tr><th scope="row">{field_name}</th>'
                f'<td><span class="status {decision}">{labels[decision]}</span></td>'
                f'<td><div class="received">{value}</div></td></tr>'
            )
    return "".join(comparison)


def lookup_sections(results, records):
    sections = []
    for (label, (payload, decisions, message)), record in zip(results, records):
        decisions_html = "".join(
            f'<li><span>{escape(field.replace("_", " "))}</span>'
            f'<strong class="{escape(decision)}">{escape(decision.title())}</strong></li>'
            for field, decision in decisions.items()
        )
        if payload:
            output = evidence(payload) + (f"<p>{escape(message)}</p>" if message else "")
        else:
            output = f"<p>{escape(message)}</p>"
        sections.append(
            f"<details><summary>{escape(label)} <small>Audit #{record['index']}</small></summary>"
            f"<div class='pair'><div><h3>Policy decisions</h3><ul class='decisions'>{decisions_html}</ul></div>"
            f"<div><h3>Returned to the agent</h3>{output}</div></div></details>"
        )
    return "".join(sections)


def _reset_outputs(output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    LOG_PATH.unlink(missing_ok=True)
    MEMORY_PATH.unlink(missing_ok=True)
    for report_file in output_dir.glob("access_report_*"):
        report_file.unlink(missing_ok=True)


def main():
    configure_logging()
    parser = argparse.ArgumentParser(description="Run the full local GDPR demo end-to-end.")
    parser.add_argument("--no-browser", action="store_true", help="Build the browser view without opening it")
    args = parser.parse_args()

    output = ROOT / "out"
    _reset_outputs(output)

    # Single in-memory session keypair shared across all components (never written to disk).
    keys = SessionKeys.generate()
    audit_log = AuditLog(path=LOG_PATH, keys=keys)
    memory_store = MemoryStore(path=MEMORY_PATH)

    support_gateway = Gateway(audit_log=audit_log, memory_store=memory_store)
    access_gateway = Gateway(audit_log=audit_log, memory_store=memory_store, officer=True)
    erasure_gateway = Gateway(
        audit_log=audit_log,
        memory_store=memory_store,
        officer=True,
        purpose="subject_erasure",
    )

    results = agent.main(gateway=support_gateway)

    # Seed one Art. 17(3) held subject entry via gateway so both erasure outcomes are demonstrated.
    held_subject = "C004"
    erased_subject = "C003"
    actor = "Privacy Officer"
    held_entry, _, held_msg = support_gateway.write_memory(
        held_subject,
        "SESS-2026-002",
        "support_note",
        "Synthetic dispute record retained under legal hold.",
        retention_tag="legal_hold",
    )
    logger.info("Seeded held memory entry %s (%s)", held_entry["memory_id"], held_entry["retention_tag"])
    if held_msg:
        logger.info("%s", held_msg)

    report = write_report(access_gateway, erased_subject, actor, output)
    report_file = report.with_suffix(".json")
    report_data = json.loads(report_file.read_text(encoding="utf-8"))
    logger.info("\nWrote %s.md and %s.json to out/ (before erasure).", report.name, report.name)
    logger.info("The controller must assemble the access response. The audit log alone cannot answer it.")

    erasure_receipt, _, erasure_msg = execute_erasure(erasure_gateway, erased_subject, actor, output=output)
    if erasure_msg:
        logger.warning("%s", erasure_msg)
    erasure_summary = {k: v for k, v in erasure_receipt.items() if k != "snapshot"}
    logger.info("\nArt. 17 erasure receipt (%s):\n%s", erased_subject, json.dumps(erasure_summary, indent=2))

    held_receipt, _, held_erasure_msg = execute_erasure(erasure_gateway, held_subject, actor, output=output)
    if held_erasure_msg:
        logger.warning("%s", held_erasure_msg)
    held_summary = {k: v for k, v in held_receipt.items() if k != "snapshot"}
    logger.info("\nArt. 17(3) retained receipt (%s):\n%s", held_subject, json.dumps(held_summary, indent=2))

    records = audit_log.read_records()
    expected_count = len(records)

    subprocess.run([sys.executable, "-m", "unittest"], cwd=ROOT, check=True)

    passed, check_lines = verify_all(
        log_path=LOG_PATH,
        keys=keys,
        expected_count=expected_count,
        memory_store=memory_store,
        erasure_snapshot=erasure_receipt["snapshot"],
        customer_id=erased_subject,
        approver_name=actor,
        report_data=report_data,
        report_name=report.name,
        erasure_receipt=erasure_receipt,
        held_receipt=held_receipt,
        write_findings_file=True,
        output_dir=output,
    )
    if not passed:
        logger.error("Verification failed.")
        return 1

    checks = "".join(
        f'<li><strong class="allow">PASS</strong> {escape(line.removeprefix("PASS "))}</li>'
        for line in check_lines if line.startswith("PASS ")
    )
    access_record = next(
        r for r in records
        if r.get("tool") == "access_request" and "allow" in r.get("decisions", {}).values()
    )
    erasure_record = next(
        r for r in records
        if r.get("tool") == "erasure_request" and r.get("status") == "erased"
    )
    held_record = next(
        r for r in records
        if r.get("tool") == "erasure_request" and r.get("status") == "retained_legal_hold"
    )
    memory_write_result = results[5][1][0]

    template = Template((ROOT / "showcase.html").read_text(encoding="utf-8"))
    page = output / "showcase.html"
    page.write_text(template.substitute(
        comparison=field_comparison(results[:3]),
        lookups=lookup_sections(results, records[:len(results)]),
        memory_entry=evidence(memory_write_result),
        memory_remaining=evidence(memory_store.read_entries()),
        erasure_summary=evidence(erasure_summary),
        held_summary=evidence(held_summary),
        checks=checks,
        audit=evidence(records),
        record_count=expected_count,
        copy=evidence(report_data["data_copy"]),
        audit_history=evidence(report_data["audit_history"]),
        information=evidence(report_data["supplementary_information"]),
        access_index=access_record["index"],
        erasure_index=erasure_record["index"],
        held_index=held_record["index"],
        report_name=escape(report.name),
    ), encoding="utf-8")
    logger.info("Wrote out/findings.md")
    logger.info("Browser view: %s", page)
    if not args.no_browser:
        if sys.platform == "darwin":
            opened = subprocess.run(["open", str(page)], capture_output=True).returncode == 0
        else:
            opened = webbrowser.open(page.resolve().as_uri(), new=2)
        if not opened:
            logger.info("Open that HTML file in your browser to view the demo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
