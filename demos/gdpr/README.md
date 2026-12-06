# AgenTrust and GDPR

This demo shows what a support agent can see, what gets logged, and how a privacy officer can retrieve one customer’s full record.

## Run it

1. Install Python 3.10 or newer. No packages or API keys are needed.
2. Clone the repo and run `./demos/gdpr/run_demo.sh` from its root. The runner tries to open the demo in your browser. You can also open `demos/gdpr/out/showcase.html` yourself or pass `--no-browser` to skip opening it.
3. From `demos/gdpr`, run `python3 access_request.py --customer C003 --approved-by "Privacy Officer"` to make a separate access request. The report is in `out/`.
4. Run `python3 verify.py` from the same folder to check the log for tampering. The runner also writes `out/findings.md`.

For a client walkthrough, open the masked email lookup, show the two tamper checks, then open the approved access report.

## GDPR guide rows

- **Art. 5(1)(c) and Art. 25:** The gateway masks contact details and blocks protected or unlisted fields by default.
- **Art. 5(1)(f) and Art. 5(2):** Each call leaves a signed record of the policy decision. Verification catches an edited decision and a deleted record.
- **Art. 15:** The approved read gives the officer a full copy for one customer. The controller still supplies details such as recipients and retention.

The log holds pseudonyms and field names. That reduces exposure, while retention and erasure still need to be handled under Art. 5(1)(e) and Art. 17. See `out/findings.md` for the evidence from your run. [GDPR text](https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=CELEX%3A32016R0679)

## Scope

This is one scripted agent using fictional data. The Python gateway and JSON rules stand in for cMCP, DLP and Cedar. The agent identity stands in for an Agent Manifest, and the HMAC-signed log and approval flag simulate TRACE and human approval.

The demo covers calls through the gateway. Redaction is neither anonymisation nor a lawful basis.
