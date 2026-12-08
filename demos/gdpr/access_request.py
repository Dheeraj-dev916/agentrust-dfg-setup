import argparse
import json

from audit_log import ROOT, pseudonym
from gateway import Gateway

CONTROLLER_INPUT = "TO BE COMPLETED BY THE CONTROLLER"


def write_report(gateway, customer_id, approved_by, output):
    rows, _, message = gateway.access_request(customer_id, approved_by)
    if not rows:
        raise ValueError(message or "Customer not found")
    data = rows[0]
    information = {
        "purposes": CONTROLLER_INPUT,
        "recipients": CONTROLLER_INPUT,
        "retention": CONTROLLER_INPUT,
        "source": data["source"],
        "rights": ("You can ask the controller to rectify or erase personal data or restrict its "
                   "processing, object to processing, and lodge a complaint with a supervisory authority."),
    }
    output.mkdir(parents=True, exist_ok=True)
    report = output / f"access_report_{pseudonym(customer_id)}"
    report.with_suffix(".json").write_text(json.dumps({
        "data_copy": data, "supplementary_information": information,
    }, indent=2) + "\n")
    report.with_suffix(".md").write_text(
        "# Access request\n\n## Data copy\n\n```json\n" + json.dumps(data, indent=2)
        + "\n```\n\n## Supplementary information\n\n"
        + "".join(f"- **{key.title()}** — {value}\n" for key, value in information.items()),
        encoding="utf-8",
    )
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--customer", required=True)
    parser.add_argument("--approved-by", required=True)
    args = parser.parse_args()
    if not args.approved_by.strip():
        parser.error("--approved-by must identify the approver")
    try:
        report = write_report(Gateway(officer=True), args.customer, args.approved_by, ROOT / "out")
    except ValueError as error:
        parser.error(str(error))
    print(f"Wrote {report.name}.md and {report.name}.json to out/")
    print("The controller must assemble the access response. The audit log alone cannot answer it.")


if __name__ == "__main__":
    main()
