# GDPR Demo Architecture Plan, Sequence Flows & Synthetic Test Schemas

> **Metadata**
> - **Document:** GDPR Demo Architecture Plan
> - **Last reviewed:** `2026-12-23`
> - **Status:** Draft — Awaiting independent review by Demo Lead (Alvin)
> - **Spec version note:** Exact published version numbers for AgenTrust specifications (`agentrust-trace` / `TRACE`, `agent-manifest`, `cMCP`, `cA2A`, and `agentrust-telemetry`) are **pending maintainer confirmation**.

> [!IMPORTANT]
>
> **Not legal advice.** This architecture plan is technical documentation written by student volunteers for the AgenTrust open-source project. It is not legal advice, and it does not certify or guarantee compliance with the General Data Protection Regulation (GDPR) or any other law. Consult a qualified lawyer or Data Protection Officer (DPO) before relying on it.
>
> **Technical guardrails vs. controller obligations.** AgenTrust and this demo illustrate technical guardrails only (policy enforcement, field redaction/masking, and hash-chained audit logging). Selecting a lawful basis, verifying data subject identities, meeting access and erasure deadlines, conducting Data Protection Impact Assessments (DPIAs), and fulfilling all other controller and processor obligations remain the responsibility of the deploying organisation.

---

## 1. Purpose, Scope & Regulatory Alignment

This document describes the architecture, data flows, synthetic schemas, and security boundaries of the local Python GDPR demonstration in [`demos/gdpr/`](README.md).

- **Current implementation:** Uses the Python standard library only to illustrate AgenTrust boundary patterns (`cMCP`, `TRACE`, and `Agent Manifest`) locally. It intercepts **simulated tool calls only** and currently has **no agent memory or cache component**. It illustrates data minimisation (Art. 5(1)(c)), default-deny policy enforcement (Art. 25), hash-chained pseudonymised audit logging (Arts. 5(1)(f), 5(2)), and Art. 15 access-request data-copy assembly. *(Note: the Art. 15 access report currently omits audit records about the requesting person, and the current log is **not** truly tamper-evident because demo HMAC keys are hardcoded in source — see Section 5.)*
- **Planned extension (not yet implemented):** Section 3.2 and Section 4.4 specify a minimal **JSON mock agent memory store** (no real embeddings needed) supporting `write`, `read`, and `erase` interception alongside a simulated Art. 17 erasure lifecycle.

### Regulatory & XRSI Alignment Note

- **Clause-level legal basis:** This design references currently enacted **Regulation (EU) 2016/679 (GDPR)** on EUR-Lex ([ELI](http://data.europa.eu/eli/reg/2016/679/oj)) for Articles 5, 6, 15, 17, 19, 22, 25, and 30, alongside EDPB guidance noted in [`docs/research/gdpr-ai-scope.md`](../../docs/research/gdpr-ai-scope.md).
- **Live AgenTrust library caveat:** This demo runs **no** live AgenTrust libraries (`agentrust-trace`, `agent-manifest`, or `cMCP`). It demonstrates local Python design patterns rather than verifying AgenTrust runtime coverage. Follow up with maintainers before joint validation on aligning with `examples/multi-tenant-saas` or `cMCP` conventions.

---

## 2. Component Architecture Diagram

> **Trust boundary caveat:** In the current Python implementation, `role` and `purpose` are **caller-declared** inside the same process (`agent.py` / `access_request.py` instantiate `Gateway(officer=...)` directly), and nothing in the Python code prevents a caller from reading `data/customers.json` directly instead of going through `Gateway`.

```mermaid
flowchart LR
    subgraph Drivers["Entry Points & UI (same OS process — caller-declared role/purpose)"]
        SH["run_demo.sh / CLI"]
        SC["showcase.py (end-to-end runner & HTML builder)"]
        AG["agent.py (support_agent scenario)"]
        AR["access_request.py (privacy_officer CLI)"]
    end

    subgraph Boundary["Simulated AgenTrust Boundary (Python stdlib — not live TEE/Cedar)"]
        GW["gateway.py (Gateway: role/purpose check, mask(), unknown_field_N)"]
        POL["policy.json (default: deny, field classes, redact_fields, tool allow-lists)"]
        AL["audit_log.py (canonical JSON, HMAC pseudonyms, SHA-256 chain + HMAC sig)"]
    end

    subgraph Data["Synthetic Data Store (no OS-level read barrier)"]
        CUST["data/customers.json (10 mock records, zero real PII)"]
    end

    subgraph Outputs["Generated Artifacts (demos/gdpr/out/, gitignored)"]
        LOG["out/audit.jsonl (append-only log — hardcoded keys undercut tamper-evidence)"]
        RPT["out/access_report_<pseudonym>.json/.md (Art. 15 copy, omits audit records)"]
        FND["out/findings.md (verification summary)"]
        HTML["out/showcase.html (static walkthrough page)"]
    end

    subgraph Verify["Verification & Tests"]
        VER["verify.py (chain check, tamper_test, raw-value scan, write_findings)"]
        TST["tests/test_demo.py (6 unittest cases)"]
    end

    SH --> SC
    SC --> AG
    SC --> AR
    SC --> VER
    SC --> TST
    AG -->|"simulated tool calls"| GW
    AR -->|"Gateway(officer=True)"| GW
    GW --> POL
    GW --> CUST
    AG -.->|"unblocked direct file read risk"| CUST
    GW -->|"append_record()"| AL
    AL --> LOG
    AR --> RPT
    VER --> LOG
    VER --> CUST
    VER --> RPT
    VER --> FND
    SC -->|"renders showcase.html"| HTML
```

### Component Mapping to AgenTrust Concepts

| Demo file | Role in demo | Simulated AgenTrust concept | Honest boundary note |
|---|---|---|---|
| `agent.py` | Runs 5 scripted `support_agent` calls (`lookup_customer` ×3, `search_customers`, blocked `access_request`) | AI agent invoking MCP tools | Calls Python methods directly, no LLM runtime, no memory/cache |
| `gateway.py` | Checks caller-declared `role`/`purpose`, applies `"default": "deny"`, `allow`/`redact`/`deny`, and `mask()` | `cMCP` boundary gateway + Cedar policy evaluation | Local simulation only, no TEE/Cedar engine, cannot stop direct file reads |
| `policy.json` | Declares field classifications, `support` allow-list/redaction rules, and `access_request` approval rule | Policy bundle (hashed into `policy_bundle_hash`) | SHA-256 of raw file bytes recorded per call |
| `audit_log.py` | Computes keyed HMAC-SHA256 pseudonyms, hash-chains records, signs `hash`, and verifies chain | `TRACE` audit record pattern | **Hardcoded keys (`audit_log.py:17,21`) undercut Arts. 5(1)(f)/5(2) claims** until moved out of source |
| `access_request.py` | Requires `privacy_officer` role and non-empty `--approved-by`, outputs Art. 15 data copy + placeholders | Human-approval-gated privileged read | Unauthenticated CLI string, copy omits audit records about the person |
| `verify.py` | Checks chain integrity, runs edited-decision/deleted-record tamper tests, scans for raw PII values | Audit verifier (fail-closed) | Clean tail truncation is undetected, naive scan risks false positives |
| `showcase.py` / `showcase.html` | Resets `out/audit.jsonl`, runs full scenario + tests + verification, writes `out/showcase.html` | Demo orchestrator & visual walkthrough | Writes strictly to gitignored `demos/gdpr/out/` |
| `tests/test_demo.py` | 6 `unittest` cases covering policy rules, masking, search, access gating, and chain verification | Automated smoke/regression suite | Compatible with `unittest` and `pytest` |

---

## 3. Sequence Flows

### 3.1 Flow A — Current Implemented (Tool-Call Interception, PII Masking & Art. 15 Access Request)

*Trust boundary note: `role` and `purpose` are caller-declared in Python, and `agent.py` is not technically prevented from reading `data/customers.json` directly. The Art. 15 report omits audit-log entries about the subject.*

```mermaid
sequenceDiagram
    autonumber
    actor Op as Operator / Reviewer
    participant AG as agent.py / access_request.py
    participant GW as gateway.py (Gateway)
    participant POL as policy.json
    participant DB as data/customers.json
    participant AL as audit_log.py (out/audit.jsonl)
    participant VER as verify.py

    Note over AG,POL: Support Agent Lookup or Search (caller-declared role support_agent, purpose customer_support)
    AG->>GW: lookup_customer("C003", ["email", "phone", ...])
    GW->>POL: Check default="deny", caller-declared role/purpose/tool, field classifications
    GW->>DB: Filter matching synthetic customer rows
    GW->>GW: Apply decisions (allow, redact via mask(), or deny, unknown fields mapped to unknown_field_N)
    GW->>AL: append_record(HMAC-pseudonymised subject_ids, field names, decisions, policy_bundle_hash)
    AL->>AL: Chain previous_hash, compute SHA-256 hash and HMAC signature (hardcoded demo keys)
    AL-->>GW: Written to out/audit.jsonl
    GW-->>AG: Filtered rows (public allowed, email/phone masked, others omitted) plus denial message

    Note over AG,AL: Privileged Art. 15 Access Request (caller-declared role privacy_officer, purpose subject_access)
    Op->>AG: access_request.py --customer C003 --approved-by "Privacy Officer"
    AG->>GW: access_request("C003", approved_by)
    GW->>POL: Verify role=privacy_officer, purpose=subject_access, require_human_approval=true
    GW->>DB: Fetch full synthetic record for C003
    GW->>AL: append_record(..., human_approval approver_id as HMAC pseudonym)
    GW-->>AG: Full synthetic record (all 15 fields allowed, audit records about subject omitted)
    AG-->>Op: Write out/access_report_<pseudonym>.json and .md (with controller placeholders)

    Note over Op,VER: Post-Run Integrity & Raw-PII Verification
    Op->>VER: verify.py --findings
    VER->>AL: verify_chain(out/audit.jsonl)
    VER->>VER: tamper_test() on temp copies (edited decision and deleted interior record)
    VER->>VER: contains_raw_values(records, customers)
    VER-->>Op: PASS/FAIL status plus out/findings.md
```

### 3.2 Flow B — Planned / Not Yet Implemented (Mock Agent Memory & Simulated Art. 17 Erasure)

> **Status: Planned / Not Yet Implemented (next demo iteration).** The current `demos/gdpr/` codebase does **not** include an erasure script, mock agent memory store, or cache. No real embeddings are required — the planned extension uses a minimal JSON mock agent memory store (schema in Section 4.4) supporting `write`, `read`, and `erase` interception.

```mermaid
sequenceDiagram
    autonumber
    actor PO as Privacy Officer / Controller
    participant ER as erasure.py (planned)
    participant GW as gateway.py (Gateway)
    participant POL as policy.json (erasure_request rule)
    participant MEM as Mock Agent Memory & Cache (JSON, planned)
    participant RPT as out/access_report_* (generated artifacts)
    participant AL as audit_log.py (out/audit.jsonl, append-only)
    participant VER as verify.py

    Note over PO,MEM: Pre-checks before deletion
    PO->>ER: Request erasure for customer_id (with requester proof and approved_by)
    ER->>ER: Step 1 — Verify requester identity and authority before acting
    ER->>ER: Step 2 — Check Art. 17(1) eligibility and Art. 17(3) retention exceptions
    ER->>GW: Submit erasure_request (privacy_officer, subject_erasure, approved_by)
    GW->>POL: Step 3 — Match explicit erasure_request rule (prevents default deny from blocking)
    GW->>MEM: Step 4a — Snapshot pre-deletion state, purge matching memory records and cached entries
    MEM-->>GW: Confirm purged memory_id list and cache eviction
    GW->>RPT: Step 4b — Purge prior out/access_report_* files containing that subject data
    RPT-->>GW: Confirm deleted report files (or none present)
    ER->>ER: Step 5 — Record placeholder step for Art. 19 recipient notification
    GW->>AL: Step 6 — Append erasure_request event (HMAC pseudonym only, zero deleted raw PII)
    Note over AL: Retained HMAC-pseudonymised records remain personal data to anyone holding the key (not anonymised)
    GW-->>ER: Return pseudonymised erasure receipt and residual-layer caveats (backups, model weights)
    PO->>VER: Step 7 — Verify chain intact and compare post-erasure store against pre-deletion snapshot or unique IDs
    Note over VER: Avoid naive substring matching that triggers false positives on shared values like "Example"
    VER-->>PO: Confirm zero target record IDs remain and audit chain passes
```

---

## 4. Synthetic Data Schemas & Zero-PII Guarantee

### 4.1 Customer Dataset Schema (`demos/gdpr/data/customers.json`)

The file contains a JSON array of **10 strictly synthetic customer records** (`C001`–`C010`). Field classifications and `support_agent` vs. `privacy_officer` decisions below match [`policy.json`](policy.json) and [`gateway.py`](gateway.py) exactly.

| Field name | Type | Mock value format (`customers.json`) | `policy.json` classification | `support_agent` decision | `privacy_officer` (`access_request`) decision |
|---|---|---|---|---|---|
| `customer_id` | `string` | `"C001"` – `"C010"` | `public` | `allow` | `allow` |
| `first_name` | `string` | Botanical names (`"Aster"`, `"Clover"`, ...) | `public` | `allow` | `allow` |
| `last_name` | `string` | `"Example"` (all records) | `personal` | `deny` | `allow` |
| `email` | `string` | `"<first>@example.com"` (RFC 2606 domain) | `personal` *(in `redact_fields`)* | `redact` (`c***@example.com`, pseudonymised) | `allow` |
| `phone` | `string` | `"+1-202-555-0101"` – `"+1-202-555-0110"` | `personal` *(in `redact_fields`)* | `redact` (`***0103`, pseudonymised) | `allow` |
| `address` | `string` | `"1 Imaginary Lane"` – `"10 Imaginary Lane"` | `personal` | `deny` | `allow` |
| `city` | `string` | `"Sample Bay"` or `"Mock Harbor"` | `public` | `allow` | `allow` |
| `date_of_birth` | `string` (ISO date) | `"1990-01-01"` – `"1990-01-10"` | `personal` | `deny` | `allow` |
| `national_id` | `string` | `"FAKE-NATIONAL-001"` – `"FAKE-NATIONAL-010"` | `restricted` | `deny` | `allow` |
| `health_note` | `string` | `"Synthetic health note 1"` – `"... 10"` | `special_category` | `deny` | `allow` |
| `marketing_consent` | `boolean` | `true` / `false` | `personal` | `deny` | `allow` |
| `plan` | `string` | `"Demo Basic"` or `"Demo Plus"` | `public` | `allow` | `allow` |
| `order_count` | `integer` | `0`, `1`, or `2` | `public` | `allow` | `allow` |
| `orders` | `array<string>` | `[]` or `["FAKE-ORDER-001-1", ...]` | `personal` | `deny` | `allow` |
| `source` | `string` | `"web signup"` (all records) | `personal` | `deny` | `allow` |

*Any requested field name not listed in `policy.json["fields"]` defaults to `deny` and is recorded in the audit log as `unknown_field_1`, `unknown_field_2`, etc. (1-indexed by position in the request).*

### 4.2 Policy Configuration Schema (`demos/gdpr/policy.json`)

```json
{
  "default": "deny",
  "fields": { "<field_name>": "public | personal | restricted | special_category" },
  "support": {
    "role": "support_agent",
    "purpose": "customer_support",
    "tools": ["lookup_customer", "search_customers"],
    "allow_classification": "public",
    "redact_fields": ["email", "phone"]
  },
  "access_request": {
    "role": "privacy_officer",
    "purpose": "subject_access",
    "require_human_approval": true
  }
}
```

### 4.3 Audit Record Schema (`demos/gdpr/out/audit.jsonl`, written by `audit_log.py`)

Each line is canonical sorted JSON (`separators=(",", ":")`) terminated by `\n`:

| Field | Type | Description |
|---|---|---|
| `index` | `integer` | 1-based monotonic sequence number |
| `timestamp` | `string` | ISO-8601 UTC timestamp (`datetime.now(timezone.utc).isoformat()`) |
| `agent_id` | `string` | `"demo-agent"` (`support_agent`) or `"demo-officer"` (`privacy_officer`) |
| `role` | `string` | Caller-declared role (`"support_agent"` or `"privacy_officer"`) |
| `purpose` | `string` | Caller-declared purpose (`"customer_support"` or `"subject_access"`) |
| `tool` | `string` | `"lookup_customer"`, `"search_customers"`, or `"access_request"` |
| `subject_ids` | `array<string>` | Hex HMAC-SHA256 pseudonyms of `"subject:<customer_id>"` (pseudonymised, not anonymised) |
| `requested_fields` | `array<string>` | Requested field names (unlisted names replaced with `unknown_field_N`) |
| `decisions` | `object` | Map of each key in `requested_fields` to `"allow"`, `"redact"`, or `"deny"` |
| `policy_bundle_hash` | `string` | 64-char hex SHA-256 hash of raw `policy.json` bytes |
| `human_approval` | `object` *(optional)* | Present only on authorized `access_request`: `{"approver_id": "<hex HMAC-SHA256 of 'approver:<name>'>"}` |
| `previous_hash` | `string` | `"0" * 64` for index `1`, otherwise prior record's `hash` |
| `hash` | `string` | 64-char hex SHA-256 of canonical record (before `hash` and `signature`) |
| `signature` | `string` | 64-char hex HMAC-SHA256 of `hash` |

### 4.4 Planned Mock Agent Memory Store Schema *(Not Yet Implemented)*

A minimal JSON file (e.g., `demos/gdpr/out/memory_store.json`) initialized from synthetic fixtures — no real embeddings or vector database needed — to demonstrate `write`, `read`, and `erase` interception in the next demo iteration:

| Field | Type | Example synthetic value | Policy & lifecycle handling |
|---|---|---|---|
| `memory_id` | `string` | `"MEM-001"` | Unique record key used for pre-/post-erasure snapshot checks |
| `subject_id` | `string` | `"C003"` | Links entry to subject; logged only as HMAC pseudonym in `audit.jsonl` |
| `session_id` | `string` | `"SESS-2026-001"` | Groups short-lived conversation/cache entries |
| `source` | `string` | `"support_note"` | Origin label (`support_note`, `cached_lookup`, `session_summary`) |
| `content` | `string` | `"Synthetic follow-up note for Demo Basic plan"` | Scanned by `gateway.py` on `write`/`read`; purged on `erase` |
| `created_at` | `string` (ISO-8601 UTC) | `"2026-12-23T12:00:00+00:00"` | Supports TTL / storage-limitation checks (Art. 5(1)(e)) |
| `retention_tag` | `string` | `"ephemeral_session"` | Distinguishes purgeable memory from Art. 17(3)-exempt records |
| `erased` | `boolean` | `false` | Set on tombstone/purge verification (physical removal tested against snapshot) |

**Planned `gateway.py` interception rules:**
- **`write`:** Require authorized `role`/`purpose`; apply redaction/deny rules before persisting `content` and log pseudonymised `subject_id` + `memory_id`.
- **`read`:** Filter entries by `role`/`purpose` and `erased == false`; exclude purged entries from agent context.
- **`erase`:** Require explicit `erasure_request` rule in `policy.json` (`privacy_officer` + `human_approval`), physically remove matching records from the mock JSON store/cache and matching `out/access_report_*` files, and append a non-PII erasure receipt to `out/audit.jsonl`.

### 4.5 Zero-PII Guarantee

- All 10 records in `demos/gdpr/data/customers.json` are **100% synthetic mock data**: RFC 2606 `@example.com` emails, NANP reserved `555-0101`–`555-0110` phone numbers, fictional street addresses (`Imaginary Lane`), synthetic cities (`Sample Bay`, `Mock Harbor`), and prefixed mock identifiers (`FAKE-NATIONAL-*`, `FAKE-ORDER-*`).
- **Zero real personal data** is stored in the repository or emitted by the demo.
- Note that masked outputs (`c***@example.com`, `***0103`) and HMAC outputs remain **pseudonymised** personal data (Recital 26, Art. 4(5)), not anonymised data.

---

## 5. Security Limitations & Required Fixes Before Next Milestone

> **Critical integrity caveat:** With hardcoded HMAC keys committed in source (`audit_log.py:17` `b"dev3-demo-pseudonym-key"` and `audit_log.py:21` `b"dev3-demo-signing-key"`), the current `out/audit.jsonl` is **not** truly tamper-evident. Anyone with repository access can rewrite log entries, recompute and re-sign valid hashes, and reverse subject pseudonyms by hashing `C001`–`C010`. Claims under **Arts. 5(1)(f)** and **5(2)** are undercut until keys are removed from source and loaded from environment variables or generated at runtime.

1. **Remove hardcoded HMAC keys (`audit_log.py:17,21`) — Security Blocker:** Replace static byte literals with environment variables (`GDPR_DEMO_PSEUDONYM_KEY` / `GDPR_DEMO_SIGNING_KEY`) or runtime-generated keys (`secrets.token_bytes(32)`), keeping any local key files gitignored.
2. **Enforce real trust boundary caveats (`gateway.py` / `agent.py`):** Document or isolate direct reads to `data/customers.json` and note that in-process `role`/`purpose` strings are caller-declared, not cryptographically authenticated.
3. **Clean tail truncation undetected (`audit_log.py` / `verify.py`):** Deleting the final complete JSONL line leaves `verify_chain()` returning `None` (valid) because there is no external anchor or expected record count.
4. **Art. 15 report omits audit records (`access_request.py`):** Generated `out/access_report_*` files assemble the customer row copy only and omit pseudonymised `audit.jsonl` entries concerning the requester (to be assessed against EDPB Guidelines 01/2022).
5. **`print()` vs. structured `logging`:** 18 `print()` calls across `agent.py`, `access_request.py`, `verify.py`, and `showcase.py` should migrate to Python's `logging` module with structured levels (`INFO`, `WARNING`, `ERROR`).
6. **Missing-customer audit-log edge case (`gateway.py` / `access_request.py`):** An authorized `access_request` for a nonexistent `customer_id` writes an `allow`-all audit record before `write_report()` raises `"Customer not found"`.
7. **Verification precision & UTF-8 I/O (`verify.py` / file helpers):** Replace naive substring checks in `contains_raw_values()` (which can false-positive on shared values like `"Example"` or small ints `0`/`1`/`2`) with pre-deletion snapshot and unique-ID comparisons, and add explicit `encoding="utf-8"` to remaining `read_text()`/`write_text()` calls.
8. **Maintainer alignment check:** Confirm with maintainers whether `requirements.txt` + `venv`, `Faker`, `pytest`, or PyPI `agentrust-trace` / `agent-manifest` / `examples/multi-tenant-saas` / `cMCP` alignment are required before final handoff.

---

## 6. Independent Approval

- **Prepared by:** Francis Maddumba (Guide Lead)
- **Independent Reviewer:** Pending Alvin (Demo Lead)
- **Status:** Draft — Awaiting independent review
- **Date:** `2026-12-23`
