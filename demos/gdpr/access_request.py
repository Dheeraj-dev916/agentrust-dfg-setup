import argparse
import json
import logging

from audit_log import LOG_PATH, PSEUDONYM_NOTICE, ROOT, configure_logging, load_keys
from gateway import Gateway

CONTROLLER_INPUT = "TO BE COMPLETED BY THE CONTROLLER"
EXCLUDED_SYSTEM_FIELDS = (
    "hash",
    "previous_hash",
    "signature",
    "policy_bundle_hash",
    "other subjects' subject_ids",
)

logger = logging.getLogger("gdpr_demo.access_request")


def extract_subject_audit_history(audit_log, subject_pseudo):
    history = []
    for record in audit_log.read_records():
        if subject_pseudo not in record.get("subject_ids", []):
            continue
        entry = {
            "index": record.get("index"),
            "timestamp": record.get("timestamp"),
            "role": record.get("role"),
            "purpose": record.get("purpose"),
            "tool": record.get("tool"),
            "subject_id_pseudonym": subject_pseudo,
            "requested_fields": record.get("requested_fields"),
            "decisions": record.get("decisions"),
        }
        for optional_key in (
            "status",
            "memory_ids",
            "retention_tag",
            "scrubbed_categories",
            "purged_memory_ids",
            "held_retention_tags",
            "art_19_notification",
            "human_approval",
        ):
            if optional_key in record:
                entry[optional_key] = record[optional_key]
        history.append(entry)
    return history


def write_report(gateway, customer_id, approved_by, output):
    rows, _, message = gateway.access_request(customer_id, approved_by)
    if not rows:
        raise ValueError(message or "Customer not found")
    data = rows[0]
    subject_pseudo = gateway.pseudonym(customer_id)
    audit_history = extract_subject_audit_history(gateway.audit_log, subject_pseudo)
    information = {
        "purposes": CONTROLLER_INPUT,
        "recipients": CONTROLLER_INPUT,
        "retention": CONTROLLER_INPUT,
        "source": data["source"],
        "rights": (
            "You can ask the controller to rectify or erase personal data or restrict its "
            "processing, object to processing, and lodge a complaint with a supervisory authority."
        ),
        "excluded_system_fields": (
            f"Cryptographic chain internals and third-party pseudonyms ({', '.join(EXCLUDED_SYSTEM_FIELDS)}) "
            "are omitted from the subject's extract. " + PSEUDONYM_NOTICE
        ),
    }
    output.mkdir(parents=True, exist_ok=True)
    report = output / f"access_report_{subject_pseudo}"
    payload = {
        "data_copy": data,
        "audit_history": audit_history,
        "supplementary_information": information,
    }
    report.with_suffix(".json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    report.with_suffix(".md").write_text(
        "# Access request\n\n## Data copy\n\n```json\n"
        + json.dumps(data, indent=2)
        + "\n```\n\n## Pseudonymised audit history\n\n"
        + f"Matched {len(audit_history)} record(s) for this subject.\n\n```json\n"
        + json.dumps(audit_history, indent=2)
        + "\n```\n\n## Supplementary information\n\n"
        + "".join(f"- **{key.replace('_', ' ').title()}** — {value}\n" for key, value in information.items()),
        encoding="utf-8",
    )
    return report


def main():
    configure_logging()
    parser = argparse.ArgumentParser(description="Generate a simulated Art. 15 access report.")
    parser.add_argument("--customer", required=True)
    parser.add_argument("--approved-by", required=True)
    args = parser.parse_args()
    if not args.approved_by.strip():
        parser.error("--approved-by must identify the approver")
    try:
        keys = load_keys(require_env_if_exists=LOG_PATH)
        gateway = Gateway(officer=True, keys=keys)
        report = write_report(gateway, args.customer, args.approved_by, ROOT / "out")
    except ValueError as error:
        logger.error("%s", error)
        parser.error(str(error))
    logger.info("Wrote %s.md and %s.json to out/", report.name, report.name)
    logger.info("The controller must assemble the access response. The audit log alone cannot answer it.")


if __name__ == "__main__":
    main()
