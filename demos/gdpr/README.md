# AgenTrust and the General Data Protection Regulation (GDPR)

> **Metadata**
> - **Last reviewed:** `2026-12-24`
> - **Runtime:** Pure Python standard library (zero third-party dependencies)
> - **Spec version note:** Exact published version numbers for AgenTrust specifications (`agentrust-trace` / `TRACE`, `agent-manifest`, `cMCP`, `cA2A`, and `agentrust-telemetry`) are **pending maintainer confirmation**.

> [!IMPORTANT]
>
> **Not legal advice.** This demonstration is technical documentation and a local Python simulation built for the AgenTrust open-source project. It is not legal advice and does not certify or guarantee compliance with the GDPR or any other law. Consult a qualified lawyer or Data Protection Officer (DPO) before relying on it.
>
> **Technical guardrails vs. controller obligations.** This demo illustrates technical guardrail patterns only (policy evaluation, field masking, synthetic PII scrubbing, simulated memory erasure, and hash-chained audit logging). Determining a lawful basis, verifying data-subject identity, fulfilling access/erasure deadlines, conducting DPIAs, notifying downstream recipients, and meeting all other controller and processor obligations remain the responsibility of the deploying organisation.

This demo illustrates what a support agent can see, how synthetic PII is scrubbed before writing to mock agent memory, what gets logged in a hash-chained pseudonymised audit trail, how a privacy officer retrieves an Art. 15 access extract (including matching pseudonymised audit history), and how a simulated Art. 17 erasure lifecycle handles both an eligible purge and an Art. 17(3) legal hold.

## Setup

Python 3.10 or newer is required. The demo uses the Python standard library only (no third-party installs, no `Faker`, no live AgenTrust packages, and no account credentials). A virtual environment is still recommended to keep your interpreter isolated:

**macOS / Linux (POSIX)**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell)**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

## Single-command run

Each `showcase.py` run resets `demos/gdpr/out/` (`audit.jsonl`, `memory_store.json`, and prior `access_report_*` files), generates a **fresh in-memory session keypair** (never written to disk), runs the full scenario and test suite, verifies the chain and pre-deletion erasure snapshot in-process, and writes `demos/gdpr/out/showcase.html` and `demos/gdpr/out/findings.md`.

**macOS / Linux (POSIX)**

```bash
./demos/gdpr/run_demo.sh --no-browser
```

**Windows (PowerShell / CMD)**

```powershell
python demos/gdpr/showcase.py --no-browser
```

Omit `--no-browser` to open `demos/gdpr/out/showcase.html` automatically.

### Running tests

```bash
python -m unittest discover -s demos/gdpr/tests -v
```

*(Also runnable with `pytest` if installed in your environment.)*

## Standalone multi-CLI usage (environment variables required)

Hardcoded HMAC keys have been removed from `audit_log.py`. When running multiple standalone CLI commands against the **same** `out/audit.jsonl`, you must supply both `GDPR_DEMO_PSEUDONYM_KEY` and `GDPR_DEMO_SIGNING_KEY` (each accepts a hex string of 16+ characters or a raw UTF-8 string). If `out/audit.jsonl` already exists and either variable is missing, standalone CLIs fail with an actionable error instead of silently rotating keys.

**macOS / Linux (POSIX)**

```bash
export GDPR_DEMO_PSEUDONYM_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
export GDPR_DEMO_SIGNING_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
rm -f demos/gdpr/out/audit.jsonl demos/gdpr/out/memory_store.json demos/gdpr/out/access_report_*

cd demos/gdpr
python3 agent.py
python3 access_request.py --customer C003 --approved-by "Privacy Officer"
python3 erasure_request.py --customer C003 --approved-by "Privacy Officer"
python3 verify.py --findings --customer C003 --approved-by "Privacy Officer"
```

**Windows (PowerShell)**

```powershell
$env:GDPR_DEMO_PSEUDONYM_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
$env:GDPR_DEMO_SIGNING_KEY   = (python -c "import secrets; print(secrets.token_hex(32))")
Remove-Item demos/gdpr/out/audit.jsonl, demos/gdpr/out/memory_store.json, demos/gdpr/out/access_report_* -ErrorAction SilentlyContinue

Set-Location demos/gdpr
python agent.py
python access_request.py --customer C003 --approved-by "Privacy Officer"
python erasure_request.py --customer C003 --approved-by "Privacy Officer"
python verify.py --findings --customer C003 --approved-by "Privacy Officer"
```

## Sample expected output

The block below is copied verbatim from running `python demos/gdpr/showcase.py --no-browser`. Pseudonyms, timestamps, and output path vary per session because ephemeral keys are generated at runtime.

```text
WARNING [gdpr_demo.gateway] Denied by policy: national_id, health_note (tool=lookup_customer)
WARNING [gdpr_demo.gateway] Denied by policy: access requests require the privacy_officer role and recorded human approval. (tool=access_request)
WARNING [gdpr_demo.gateway] Policy denied erasure_request for role=support_agent purpose=customer_support.
INFO [gdpr_demo.agent] 
Lookup public fields
[
  {
    "first_name": "Clover",
    "city": "Sample Bay",
    "plan": "Demo Basic"
  }
]
INFO [gdpr_demo.agent] 
Lookup contact fields
[
  {
    "email": "c***@example.com",
    "phone": "***0103"
  }
]
INFO [gdpr_demo.agent] 
Lookup protected fields
[]
WARNING [gdpr_demo.agent] Denied by policy: national_id, health_note
INFO [gdpr_demo.agent] 
Search by city
[
  {
    "customer_id": "C001",
    "first_name": "Aster",
    "city": "Sample Bay",
    "plan": "Demo Basic",
    "order_count": 1
  },
  {
    "customer_id": "C003",
    "first_name": "Clover",
    "city": "Sample Bay",
    "plan": "Demo Basic",
    "order_count": 0
  },
  {
    "customer_id": "C005",
    "first_name": "Elm",
    "city": "Sample Bay",
    "plan": "Demo Basic",
    "order_count": 2
  },
  {
    "customer_id": "C007",
    "first_name": "Ginkgo",
    "city": "Sample Bay",
    "plan": "Demo Basic",
    "order_count": 1
  },
  {
    "customer_id": "C009",
    "first_name": "Iris",
    "city": "Sample Bay",
    "plan": "Demo Basic",
    "order_count": 0
  }
]
INFO [gdpr_demo.agent] 
Attempt access request
[]
WARNING [gdpr_demo.agent] Denied by policy: access requests require the privacy_officer role and recorded human approval.
INFO [gdpr_demo.agent] 
Write mock memory note (PII scrubbing)
{
  "memory_id": "MEM-001",
  "subject_id": "C003",
  "session_id": "SESS-2026-001",
  "source": "support_note",
  "content": "Follow-up for Clover: reach at [REDACTED_EMAIL] or [REDACTED_PHONE] about Demo Basic.",
  "created_at": "2026-12-23T16:50:38.140537+00:00",
  "retention_tag": "ephemeral_session",
  "erased": false
}
INFO [gdpr_demo.agent] Scrubbed synthetic PII before storing memory: email, phone
INFO [gdpr_demo.agent] 
Read mock memory entries
[
  {
    "memory_id": "MEM-001",
    "subject_id": "C003",
    "session_id": "SESS-2026-001",
    "source": "support_note",
    "content": "Follow-up for Clover: reach at [REDACTED_EMAIL] or [REDACTED_PHONE] about Demo Basic.",
    "created_at": "2026-12-23T16:50:38.140537+00:00",
    "retention_tag": "ephemeral_session",
    "erased": false
  }
]
INFO [gdpr_demo.agent] 
Attempt unauthorized erasure
null
WARNING [gdpr_demo.agent] Denied by policy: erasure requests require the privacy_officer role, subject_erasure purpose, and recorded human approval.
INFO [gdpr_demo.agent] 
Requested | Allowed | Redacted | Denied
INFO [gdpr_demo.agent]        30 |       9 |        3 |     18
INFO [gdpr_demo.showcase] Seeded held memory entry MEM-002 (legal_hold)
INFO [gdpr_demo.showcase] 
Wrote access_report_5d5e06450f6cded96f651b57e51ffcb6fffb5300f165ff4feb1e66e7fe77bbd7.md and access_report_5d5e06450f6cded96f651b57e51ffcb6fffb5300f165ff4feb1e66e7fe77bbd7.json to out/ (before erasure).
INFO [gdpr_demo.showcase] The controller must assemble the access response. The audit log alone cannot answer it.
INFO [gdpr_demo.gateway] Art. 19 recipient-notification placeholder logged for subject_pseudonym=5d5e06450f6c.
INFO [gdpr_demo.showcase] 
Art. 17 erasure receipt (C003):
{
  "subject_pseudonym": "5d5e06450f6cded96f651b57e51ffcb6fffb5300f165ff4feb1e66e7fe77bbd7",
  "status": "erased",
  "identity_check": "mock_placeholder_passed",
  "eligibility_check": "Art. 17(1) eligible; no Art. 17(3) retention tags found",
  "purged_memory_ids": [
    "MEM-001"
  ],
  "purged_report_files": [
    "access_report_5d5e06450f6cded96f651b57e51ffcb6fffb5300f165ff4feb1e66e7fe77bbd7.json",
    "access_report_5d5e06450f6cded96f651b57e51ffcb6fffb5300f165ff4feb1e66e7fe77bbd7.md"
  ],
  "cache_evicted": true,
  "fixture_note": "Static fixture data/customers.json is left intact for demo repeatability; out/memory_store.json, the simulated cache, and matching out/access_report_* files were purged.",
  "art_19_notification": {
    "status": "placeholder_not_sent",
    "note": "Mock Art. 19 recipient-notification placeholder: controller must notify downstream recipients of erasure (not automated in this demo)."
  },
  "residual_layers_note": "Backups, immutable audit chains, and trained model weights are outside runtime erasure.",
  "pseudonym_notice": "Retained HMAC-pseudonymised audit records remain personal data to anyone holding the key (not anonymised)."
}
WARNING [gdpr_demo.gateway] Erasure blocked: Art. 17(3) retention exception active (legal_hold). Records retained. (subject_pseudonym=82708d7086e1)
WARNING [gdpr_demo.showcase] Erasure blocked: Art. 17(3) retention exception active (legal_hold). Records retained.
INFO [gdpr_demo.showcase] 
Art. 17(3) retained receipt (C004):
{
  "subject_pseudonym": "82708d7086e140a7a47c9b80310b102ccaf69ccfab520834fe07ae43ed5cb878",
  "status": "retained_legal_hold",
  "identity_check": "mock_placeholder_passed",
  "eligibility_check": "Art. 17(3) retention exception active (legal_hold)",
  "held_retention_tags": [
    "legal_hold"
  ],
  "retained_memory_ids": [
    "MEM-002"
  ],
  "purged_memory_ids": [],
  "purged_report_files": [],
  "art_19_notification": {
    "status": "not_applicable",
    "note": "No erasure executed; downstream notification not triggered."
  },
  "pseudonym_notice": "Retained HMAC-pseudonymised audit records remain personal data to anyone holding the key (not anonymised)."
}
...........
----------------------------------------------------------------------
Ran 11 tests in 1.604s

OK
INFO [gdpr_demo.verify] PASS audit chain (count=12)
INFO [gdpr_demo.verify] PASS edited decision: verification returned broken index 8 (expected 8)
INFO [gdpr_demo.verify] PASS deleted record: verification returned broken index 8 (expected 8)
INFO [gdpr_demo.verify] PASS tail truncation: verification returned broken index 12 (expected 12)
INFO [gdpr_demo.verify] PASS raw unique customer values scan
INFO [gdpr_demo.verify] PASS pre-deletion-snapshot erasure check
INFO [gdpr_demo.showcase] Wrote out/findings.md
INFO [gdpr_demo.showcase] Browser view: C:\Users\francis\OneDrive\Documents\GitHub\agentrust-dfg-setup\demos\gdpr\out\showcase.html
```

## GDPR illustration summary

These rows reflect what this local simulation **illustrates** on synthetic data. [Read Regulation (EU) 2016/679 (GDPR)](https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=CELEX%3A32016R0679) and see `out/findings.md` after running the demo.

<table>
<thead>
<tr><th>Provision</th><th>What the demo illustrates</th><th>Artifact / verification</th><th>Scope note</th></tr>
</thead>
<tbody>
<tr><td>Art. 5(1)(c), data minimisation</td><td>Gateway filters tool-call fields and scrubs email, phone, and synthetic ID patterns before storing mock memory notes.</td><td>Visible, masked, hidden comparison and scrubbed <code>out/memory_store.json</code> entry.</td><td>Illustrates one support workflow and regex scrubbing on synthetic text.</td></tr>
<tr><td>Art. 5(1)(f), integrity</td><td>Audit records are hash-chained and HMAC-signed with runtime or env-supplied keys (no hardcoded literals).</td><td>Verification detects edited decision, deleted record, and tail truncation (with <code>expected_count</code>).</td><td>Production tail-truncation detection requires an external anchor.</td></tr>
<tr><td>Art. 5(2), accountability</td><td>Gateway logs decisions, <code>policy_bundle_hash</code>, and HMAC-pseudonymised approver/subject IDs.</td><td><code>out/audit.jsonl</code> records (12 per showcase run).</td><td>Illustrates gateway-level traceability only.</td></tr>
<tr><td>Art. 25, by design and default</td><td><code>policy.json</code> defaults to <code>deny</code>; unlisted fields, unauthorized memory access, and unauthorized access/erasure requests are blocked.</td><td>Automated unit tests and audit denials.</td><td>Illustrates simulated policy evaluation, not a live Cedar engine.</td></tr>
<tr><td>Art. 15, access</td><td>Approved read produces a synthetic data copy plus matching pseudonymised audit history (chain internals and third-party pseudonyms excluded).</td><td><code>out/access_report_&lt;pseudonym&gt;.json/.md</code> (purged later when C003 is erased in showcase).</td><td>Controller still assembles purposes, recipients, retention, and identity checks.</td></tr>
<tr><td>Art. 5(1)(e) &amp; Art. 17, memory and erasure</td><td>Approved erasure purges matching mock memory entries, simulated cache entries, and prior <code>out/access_report_*</code> files; <code>legal_hold</code> blocks erasure under Art. 17(3).</td><td>Pre-deletion-snapshot verification confirms zero unique values/IDs remain in memory, cache, reports, or audit log.</td><td>Static <code>data/customers.json</code> fixture is retained for repeatability; backups and model weights are outside runtime erasure.</td></tr>
<tr><td>Art. 19, recipient notification</td><td>Allowed erasure logs a clearly labeled placeholder event.</td><td>Receipt field <code>art_19_notification.status = "placeholder_not_sent"</code>.</td><td>Placeholder only; downstream notification is not automated.</td></tr>
</tbody>
</table>

## Documented limitations

- **Local stdlib simulation only:** No live `agentrust-trace`, `agent-manifest`, `cMCP`, or Cedar runtime is imported or executed. Specification version numbers are pending maintainer confirmation.
- **No live LLM or vector database:** `memory_store.py` simulates prompt/memory interception locally using a JSON file (`out/memory_store.json`) and an in-memory Python `dict` cache. There are no embeddings or vector-DB indices.
- **Caller-declared role and purpose:** `role` and `purpose` are passed in-process (`Gateway(...)`), not cryptographically authenticated.
- **No OS-level file isolation:** Python code in the same process is not prevented from reading `data/customers.json` directly instead of calling `Gateway`.
- **Pseudonymised, not anonymised:** Masked outputs (`c***@example.com`, `***0103`) and retained HMAC-pseudonymised audit records remain **personal data** to anyone holding the key (Recital 26, Art. 4(5)). They are **not** anonymised data.
- **Tail truncation needs an external anchor:** Passing `expected_count` detects clean tail truncation inside a single session or anchored check; production deployments need an independent checkpoint or immutable external store.
- **Mock lifecycle placeholders:** Identity/authority verification (`identity_verified` flag) and Art. 19 downstream recipient notifications are explicitly labeled mock placeholders.
- **Synthetic fixture retention:** `data/customers.json` contains 10 strictly fictional records (RFC 2606 `@example.com`, reserved `555-01xx` numbers, `FAKE-*` IDs) and is kept intact on disk for repeatable runs. Only `out/memory_store.json`, the in-memory cache, and matching `out/access_report_*` files are purged on erasure.
