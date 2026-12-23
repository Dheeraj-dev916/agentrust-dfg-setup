# AgenTrust and the General Data Protection Regulation (GDPR)

> **Last reviewed:** `2026-12-23`

> [!IMPORTANT]
>
> **Not legal advice.** This demo and documentation are technical examples written by student volunteers for the AgenTrust open-source project. They are not legal advice, and they do not certify or guarantee compliance with the GDPR or any other law. Consult a qualified lawyer or Data Protection Officer before relying on them.
>
> **Technical guardrails vs. controller obligations.** AgenTrust and this demo illustrate technical guardrails only (policy filtering, field masking, and tamper-evident audit logging). Lawful basis selection, identity verification, access and erasure deadlines, Data Protection Impact Assessments (DPIAs), and all other controller and processor obligations remain the responsibility of the deploying organisation.

This demo shows what a support agent can see, what gets logged, and how a privacy officer can retrieve one customer’s full record.

## Setup steps

1. Install Python 3.10 or newer. This demo currently uses the Python standard library only (no `requirements.txt`, `Faker`, or PyPI `agentrust-trace` package yet). Creating and activating a Python virtual environment (`venv`) is recommended so reviewers test in an isolated environment.
2. Run `./demos/gdpr/run_demo.sh` from the repo root. In Windows PowerShell or CMD, run `python demos/gdpr/showcase.py` instead. Each showcase run replaces `out/audit.jsonl` with a fresh six-record audit trail. Pass `--no-browser` to generate the page without opening it, then open `demos/gdpr/out/showcase.html` manually.
3. From `demos/gdpr`, run `python3 access_request.py --customer C003 --approved-by "Privacy Officer"` to make a separate access request. The report is in `out/`.
4. Run `python3 verify.py --findings` from the same folder to check the audit chain, run the tamper and raw-value checks, and regenerate `out/findings.md`. The standalone access request in step 3 adds a record to the chain. On Windows, use `python` in steps 3 and 4.

Run the automated tests (`unittest`) from the repo root with `python3 -m unittest discover -s demos/gdpr/tests` (use `python` on Windows). `pytest` can also run these `unittest` cases if preferred by repository CI.

For a client walkthrough, open the masked email lookup, show the two tamper checks, then open the approved access report.

## GDPR guide rows

These results apply to the demo. [Read the regulation](https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=CELEX%3A32016R0679) and see `out/findings.md` for evidence from your run.

<table>
<thead>
<tr><th>Rule</th><th>How AgenTrust helps</th><th>Proof it leaves</th><th>Covered?</th></tr>
</thead>
<tbody>
<tr><td>Art. 5(1)(c), use only the data needed</td><td>The gateway limits what the agent sees.</td><td>The browser shows visible, masked and hidden fields.</td><td>Partly. The demo tests one support workflow.</td></tr>
<tr><td>Art. 5(1)(f), protect data</td><td>The audit log links and signs records.</td><td>Verification catches an edited decision and a deleted record.</td><td>Partly. The test covers log integrity.</td></tr>
<tr><td>Art. 5(2), show how rules were followed</td><td>The gateway logs each decision and the approval.</td><td>Audit records show which rules were used and what they decided.</td><td>Partly. The log covers gateway calls.</td></tr>
<tr><td>Art. 25, protect data by default</td><td>The gateway blocks fields unless the policy permits them.</td><td>Tests show protected and unlisted fields are blocked.</td><td>Partly. The demo tests the gateway policy.</td></tr>
<tr><td>Art. 15, give people access to their data</td><td>The approved flow produces one customer’s full data copy.</td><td>The access report and the logged read.</td><td>Partly. The controller assembles the response.</td></tr>
<tr><td>Art. 5(1)(e) and Art. 17, retention and erasure</td><td>The log uses substitute identifiers and field names.</td><td>The raw-data scan finds no customer values in the log.</td><td>Partly. This reduces exposure. Retention and erasure still need a process.</td></tr>
</tbody>
</table>

## What AgenTrust does not cover

The organisation decides why it can lawfully use the data, verifies who is asking for it, and handles access requests, retention and erasure. Masked data can still identify someone. This demo covers one agent using fictional data through one monitored gateway.

The Python gateway and local policy file simulate AgenTrust’s data controls and Cedar policy rules. A fixed agent identity, approval flag and keyed signatures simulate the Agent Manifest, human approval and TRACE audit records.

## Current Demo Scope & Known Hygiene Follow-Ups

- **Implemented scope:** This demo currently covers **Art. 15 access-copy assembly, gateway PII masking/denial, and hash-chained audit logging**.
- **Art. 17 erasure:** This demo does **not** yet implement a simulated Art. 17 vector-store/cache erasure workflow (scope decision pending).
- **Dependencies & data:** Uses Python standard library only and static synthetic JSON (`data/customers.json`); no `requirements.txt`, `Faker`, or PyPI `agentrust-trace` / `agent-manifest` packages are pinned or integrated yet.
- **Known code hygiene follow-ups (Roadmap):**
  - `audit_log.py` currently uses hardcoded demo HMAC keys (`dev3-demo-pseudonym-key`, `dev3-demo-signing-key`) instead of runtime-generated or environment-variable keys.
  - Scripts (`agent.py`, `access_request.py`, `verify.py`, `showcase.py`) currently use `print()` rather than Python’s `logging` module with structured levels (e.g., `INFO`, `WARNING`).
