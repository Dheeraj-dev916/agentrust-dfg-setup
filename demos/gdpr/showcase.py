import argparse
import json
import subprocess
import sys
import webbrowser
from html import escape
from string import Template

import agent
from access_request import write_report
from audit_log import LOG_PATH, ROOT
from gateway import Gateway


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
    for (label, (rows, decisions, message)), record in zip(results, records):
        decisions_html = "".join(
            f'<li><span>{escape(field.replace("_", " "))}</span>'
            f'<strong class="{escape(decision)}">{escape(decision.title())}</strong></li>'
            for field, decision in decisions.items()
        )
        output = evidence(rows) if rows else f"<p>{escape(message)}</p>"
        sections.append(
            f"<details><summary>{escape(label)} <small>Audit #{record['index']}</small></summary>"
            f"<div class='pair'><div><h3>Policy decisions</h3><ul class='decisions'>{decisions_html}</ul></div>"
            f"<div><h3>Returned to the agent</h3>{output}</div></div></details>"
        )
    return "".join(sections)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-browser", action="store_true", help="Build the browser view without opening it")
    args = parser.parse_args()

    LOG_PATH.unlink(missing_ok=True)
    results = agent.main()
    output = ROOT / "out"
    actor = "Privacy Officer"
    report = write_report(Gateway(officer=True), "C003", actor, output)
    print(f"\nWrote {report.name}.md and {report.name}.json to out/")
    print("The controller must assemble the access response. The audit log alone cannot answer it.", flush=True)

    subprocess.run([sys.executable, "-m", "unittest"], cwd=ROOT, check=True)
    verification = subprocess.run(
        [sys.executable, "verify.py", "--findings"], cwd=ROOT, stdout=subprocess.PIPE, text=True,
    )
    print(verification.stdout, end="")
    verification.check_returncode()

    records = [json.loads(line) for line in LOG_PATH.read_text().splitlines()][-6:]
    report_file = report.with_suffix(".json")
    report_data = json.loads(report_file.read_text())
    checks = "".join(
        f'<li><strong class="allow">PASS</strong> {escape(line.removeprefix("PASS "))}</li>'
        for line in verification.stdout.splitlines() if line.startswith("PASS ")
    )
    template = Template((ROOT / "showcase.html").read_text(encoding="utf-8"))
    page = output / "showcase.html"
    page.write_text(template.substitute(
        comparison=field_comparison(results[:3]),
        lookups=lookup_sections(results, records[:-1]),
        checks=checks,
        audit=evidence(records),
        copy=evidence(report_data["data_copy"]),
        information=evidence(report_data["supplementary_information"]),
        access_index=records[-1]["index"],
        report_file=escape(report.with_suffix(".md").name),
    ), encoding="utf-8")
    print("Wrote out/findings.md")
    print(f"Browser view: {page}")
    if not args.no_browser:
        if sys.platform == "darwin":
            opened = subprocess.run(["open", str(page)], capture_output=True).returncode == 0
        else:
            opened = webbrowser.open(page.resolve().as_uri(), new=2)
        if not opened:
            print("Open that HTML file in your browser to view the demo.")


if __name__ == "__main__":
    main()
