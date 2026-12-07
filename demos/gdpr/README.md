# AgenTrust and the General Data Protection Regulation (GDPR)

This demo shows what a support agent can see, what gets logged, and how a privacy officer can retrieve one customer’s full record.

## Setup steps

1. Install Python 3.10 or newer. No extra packages or account credentials are needed.
2. Clone the repo and run `./demos/gdpr/run_demo.sh` from its root (on Windows PowerShell/CMD, run `python showcase.py` from `demos/gdpr`). The runner tries to open the demo in your browser. You can also open `demos/gdpr/out/showcase.html` yourself or pass `--no-browser` to skip opening it.
3. From `demos/gdpr`, run `python3 access_request.py --customer C003 --approved-by "Privacy Officer"` to make a separate access request. The report is in `out/`.
4. Run `python3 verify.py` from the same folder to check the log for tampering. The runner also writes `out/findings.md`.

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
