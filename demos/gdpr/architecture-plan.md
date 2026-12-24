# GDPR Demo Architecture Plan, Sequence Flows & Synthetic Test Schemas

> **Metadata**
> - **Document:** GDPR Demo Architecture Plan
> - **Last reviewed:** `2026-12-24`
> - **Status:** Draft — Awaiting independent review by Demo Lead (Alvin)
> - **Spec version note:** Exact published version numbers for AgenTrust specifications (`agentrust-trace` / `TRACE`, `agent-manifest`, `cMCP`, `cA2A`, and `agentrust-telemetry`) are **pending maintainer confirmation**.

> [!IMPORTANT]
>
> **Not legal advice.** This architecture plan is technical documentation written by student volunteers for the AgenTrust open-source project. It is not legal advice, and it does not certify or guarantee compliance with the General Data Protection Regulation (GDPR) or any other law. Consult a qualified lawyer or Data Protection Officer (DPO) before relying on it.
>
> **Technical guardrails vs. controller obligations.** AgenTrust and this demo illustrate technical guardrails only (policy enforcement, field redaction/masking, synthetic PII scrubbing, simulated memory erasure, and hash-chained audit logging). Selecting a lawful basis, verifying data subject identities, meeting access and erasure deadlines, conducting Data Protection Impact Assessments (DPIAs), and fulfilling all other controller and processor obligations remain the responsibility of the deploying organisation.

---

## 1. Purpose, Scope & Regulatory Alignment

This document describes the architecture, data flows, synthetic schemas, and security boundaries of the local Python GDPR demonstration in [`demos/gdpr/`](README.md).

- **Implemented demo:** Uses the Python standard library only (zero third-party dependencies) to illustrate AgenTrust boundary patterns (`cMCP`, `TRACE`, and `Agent Manifest`) locally. It intercepts simulated tool calls, a JSON-backed mock agent memory store (`memory_store.py`, `demos/gdpr/out/memory_store.json`) with an in-memory `cache` dict, Art. 15 access-request reports including matching pseudonymised `audit_history` (excluding cryptographic chain internals and third-party `subject_ids`), and a simulated Art. 17 erasure lifecycle (`erasure_request.py`) covering both an eligible purge and an Art. 17(3) `legal_hold` refusal.
- **Key management (`SessionKeys`):** Hardcoded HMAC keys have been removed from `audit_log.py`. Keys are loaded from `GDPR_DEMO_PSEUDONYM_KEY` and `GDPR_DEMO_SIGNING_KEY` (hex strings of 16+ characters or raw UTF-8 strings) or generated ephemerally at runtime via `secrets.token_bytes(32)` per session (never written to disk). Standalone CLIs fail with an actionable error if `out/audit.jsonl` exists and either environment variable is unset. Retained HMAC-pseudonymised audit records remain **personal data** to anyone holding the key (not anonymised).

### Regulatory & XRSI Alignment Note

- **Clause-level legal basis:** This design references currently enacted **Regulation (EU) 2016/679 (GDPR)** on EUR-Lex ([ELI](http://data.europa.eu/eli/reg/2016/679/oj)) for Articles 5, 6, 15, 17, 19, 22, 25, and 30, alongside EDPB guidance noted in [`docs/research/gdpr-ai-scope.md`](../../docs/research/gdpr-ai-scope.md).
- **Live AgenTrust library caveat:** This demo runs **no** live AgenTrust libraries (`agentrust-trace`, `agent-manifest`, or `cMCP`). It demonstrates local Python design patterns rather than verifying AgenTrust runtime coverage. Follow up with maintainers before joint validation on aligning with `examples/multi-tenant-saas` or `cMCP` conventions.

---

## 2. Component Architecture Diagram

> **Trust boundary caveat:** In the current Python implementation, `role` and `purpose` are **caller-declared** inside the same process (`agent.py` / `access_request.py` / `erasure_request.py` instantiate `Gateway(...)` directly), and nothing in the Python code prevents a caller from reading `data/customers.json` directly instead of going through `Gateway`.

```mermaid
flowchart LR
    subgraph Drivers["Entry Points & UI (same OS process — caller-declared role/purpose)"]
        SH["run_demo.sh / CLI"]
        SC["showcase.py (end-to-end runner, SessionKeys, HTML builder)"]
        AG["agent.py (support_agent scenario)"]
        AR["access_request.py (privacy_officer Art. 15 CLI)"]
        ER["erasure_request.py (privacy_officer Art. 17 CLI)"]
    end

    subgraph Boundary["Simulated AgenTrust Boundary (Python stdlib — not live TEE/Cedar)"]
        GW["gateway.py (Gateway: role/purpose check, mask(), memory & erasure routing)"]
        POL["policy.json (default: deny, fields, support, memory, access_request, erasure_request)"]
        AL["audit_log.py (SessionKeys, AuditLog, canonical JSON, SHA-256 chain + HMAC sig)"]
    end

    subgraph Data["Synthetic Data & Mock Memory (no OS-level read barrier)"]
        CUST["data/customers.json (10 mock records, zero real PII)"]
        MEM["memory_store.py (out/memory_store.json + in-memory cache dict)"]
    end

    subgraph Outputs["Generated Artifacts (demos/gdpr/out/, gitignored)"]
        LOG["out/audit.jsonl (12 records per showcase run, session/env HMAC keys)"]
        RPT["out/access_report_<pseudonym>.json/.md (Art. 15 copy + audit_history)"]
        FND["out/findings.md (verification summary)"]
        HTML["out/showcase.html (static walkthrough page)"]
    end

    subgraph Verify["Verification & Tests"]
        VER["verify.py (verify_all, expected_count, tamper_test, verify_erasure, write_findings)"]
        TST["tests/test_demo.py (11 unittest cases)"]
    end

    SH --> SC
    SC --> AG
    SC --> AR
    SC --> ER
    SC --> VER
    SC --> TST
    AG -->|"simulated tool & memory calls"| GW
    AR -->|"Gateway(officer=True)"| GW
    ER -->|"Gateway(officer=True, purpose=subject_erasure)"| GW
    GW --> POL
    GW --> CUST
    GW --> MEM
    AG -.->|"unblocked direct file read risk"| CUST
    GW -->|"append_record()"| AL
    AL --> LOG
    AR --> RPT
    ER -.->|"purges matching reports"| RPT
    VER --> LOG
    VER --> CUST
    VER --> MEM
    VER --> RPT
    VER --> FND
    SC -->|"renders showcase.html"| HTML
```

### Component Mapping to AgenTrust Concepts

| Demo file | Role in demo | Simulated AgenTrust concept | Honest boundary note |
|---|---|---|---|
| `agent.py` | Runs 8 scripted `support_agent` calls (`lookup_customer` ×3, `search_customers`, blocked `access_request`, `write_memory`, `read_memory`, blocked `erasure_request`) | AI agent invoking MCP tools & mock memory | Calls Python methods directly; no live LLM runtime |
| `gateway.py` | Checks caller-declared `role`/`purpose`, applies `"default": "deny"`, `allow`/`redact`/`deny`, `mask()`, memory routing, missing-customer guards, and erasure lifecycle | `cMCP` boundary gateway + Cedar policy evaluation | Local simulation only; no TEE/Cedar engine; cannot stop direct file reads |
| `policy.json` | Declares field classifications, `support`, `memory`, `access_request`, and `erasure_request` rules | Policy bundle (hashed into `policy_bundle_hash`) | SHA-256 of raw file bytes recorded per call |
| `memory_store.py` | JSON-backed mock agent memory store (`out/memory_store.json`) and in-memory `cache` dict; scrubs synthetic PII patterns on write | Agent memory/cache store with write interception | Local stdlib simulation; no embeddings or vector database |
| `audit_log.py` | Manages `SessionKeys` (env vars or `secrets.token_bytes(32)`), HMAC-SHA256 pseudonyms, SHA-256 chain, HMAC signatures, and `expected_count` checks | `TRACE` audit record pattern | Production tail-truncation detection requires an external anchor; HMAC records remain personal data to key holders |
| `access_request.py` | Requires `privacy_officer` role, `subject_access` purpose, and non-empty `--approved-by`; emits Art. 15 data copy plus matching pseudonymised `audit_history` | Human-approval-gated privileged read | Unauthenticated CLI string; controller still completes purposes, recipients, retention, and identity checks |
| `erasure_request.py` | Requires `privacy_officer` role, `subject_erasure` purpose, and non-empty `--approved-by`; runs mock identity check, Art. 17(1)/17(3) check, purge, and Art. 19 placeholder | Human-approval-gated erasure workflow | Mock identity check and Art. 19 placeholder only; static `data/customers.json` fixture retained for repeatability |
| `verify.py` | Runs `verify_all()`: chain check (with `expected_count`), edited-decision/deleted-record/tail-truncation tamper tests, unique-value raw scan, `verify_erasure()` snapshot check, and `write_findings()` | Audit & erasure verifier (fail-closed) | Requires `expected_count` / external anchor for clean tail truncation |
| `showcase.py` / `showcase.html` | Resets `out/`, generates one ephemeral `SessionKeys` pair, runs full scenario (12 audit records), runs 11 unit tests and `verify_all()` in-process, writes `out/showcase.html` | Demo orchestrator & visual walkthrough | Writes strictly to gitignored `demos/gdpr/out/` |
| `tests/test_demo.py` | 11 `unittest` cases covering policy rules, masking, search, memory write/scrub/read/deny, erasure purge/legal-hold/identity-placeholder, Art. 15 `audit_history`, missing-customer guard, key handling, and tail truncation | Automated smoke/regression suite | Compatible with `unittest` and `pytest` |

---

## 3. Sequence Flows

### 3.1 Flow A — Implemented (Tool-Call Interception, PII Masking & Art. 15 Access Request)

*Trust boundary note: `role` and `purpose` are caller-declared in Python, and `agent.py` is not technically prevented from reading `data/customers.json` directly. The Art. 15 report includes matching pseudonymised `audit_history` while excluding chain internals (`hash`, `previous_hash`, `signature`, `policy_bundle_hash`) and third-party `subject_ids`.*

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
    AL->>AL: Chain previous_hash, compute SHA-256 hash and HMAC signature (SessionKeys env or ephemeral)
    AL-->>GW: Written to out/audit.jsonl
    GW-->>AG: Filtered rows (public allowed, email/phone masked, others omitted) plus denial message

    Note over AG,AL: Privileged Art. 15 Access Request (caller-declared role privacy_officer, purpose subject_access)
    Op->>AG: access_request.py --customer C003 --approved-by "Privacy Officer"
    AG->>GW: access_request("C003", approved_by)
    GW->>POL: Verify role=privacy_officer, purpose=subject_access, require_human_approval=true
    GW->>DB: Fetch full synthetic record for C003 (skips allow audit if customer missing)
    GW->>AL: append_record(..., human_approval approver_id as HMAC pseudonym)
    GW-->>AG: Full synthetic record (all 15 fields allowed)
    AG->>AL: extract_subject_audit_history(audit_log, subject_pseudo)
    AL-->>AG: Matching pseudonymised entries (chain internals and third-party subject_ids excluded)
    AG-->>Op: Write out/access_report_<pseudonym>.json and .md (data_copy, audit_history, supplementary_information)

    Note over Op,VER: Post-Run Integrity, Raw-PII & Erasure Verification
    Op->>VER: verify.py --findings (or in-process verify_all from showcase.py)
    VER->>AL: verify_chain(out/audit.jsonl, signing_key, expected_count=12)
    VER->>VER: tamper_test() on temp copies (edited decision, deleted record, tail truncation)
    VER->>VER: contains_raw_values(records, customers) on unique fields and exact IDs
    VER-->>Op: PASS/FAIL status plus out/findings.md
```

### 3.2 Flow B — Implemented (Mock Agent Memory & Simulated Art. 17 Erasure)

> **Status: Implemented (`memory_store.py` & `erasure_request.py`).** Uses a minimal JSON mock agent memory store (`demos/gdpr/out/memory_store.json`) and in-memory `cache` dict — no real embeddings or vector database — supporting `write_memory`, `read_memory`, and `erasure_request` interception through `gateway.py`.

```mermaid
sequenceDiagram
    autonumber
    actor PO as Privacy Officer / Controller
    participant ER as erasure_request.py
    participant GW as gateway.py (Gateway)
    participant POL as policy.json (erasure_request rule)
    participant MEM as memory_store.py (out/memory_store.json + cache)
    participant RPT as out/access_report_* (generated artifacts)
    participant AL as audit_log.py (out/audit.jsonl, append-only)
    participant VER as verify.py

    Note over PO,MEM: Mock memory write interception (performed via Gateway.write_memory)
    GW->>MEM: Scrub [REDACTED_EMAIL], [REDACTED_PHONE], [REDACTED_NATIONAL_ID] before storing entry
    MEM-->>GW: Return stored entry and redacted_kinds list

    Note over PO,MEM: Art. 17 erasure lifecycle (allowed purge for C003, Art. 17(3) legal_hold refusal for C004)
    PO->>ER: erasure_request.py --customer C003 --approved-by "Privacy Officer"
    ER->>GW: execute_erasure() -> gateway.erasure_request(customer_id, approved_by)
    GW->>POL: Step 1 — Match explicit erasure_request rule (privacy_officer, subject_erasure, human approval)
    GW->>GW: Step 2 — Run mock identity_verified check and Art. 17(1)/17(3) hold_retention_tags check
    GW->>MEM: Step 3a — Snapshot pre-deletion state, purge matching memory entries and evict cache
    MEM-->>GW: Return purged memory_id list
    GW->>RPT: Step 3b — Purge prior out/access_report_* files containing that subject data
    RPT-->>GW: Return purged report filenames
    GW->>GW: Step 4 — Log Art. 19 recipient-notification placeholder (placeholder_not_sent)
    GW->>AL: Step 5 — Append erasure_request event (HMAC pseudonym only, zero deleted raw PII)
    Note over AL: Retained HMAC-pseudonymised records remain personal data to anyone holding the key (not anonymised)
    GW-->>ER: Return pseudonymised erasure receipt, fixture retention note, and residual-layer caveats
    PO->>VER: Step 6 — verify_all() checks chain (expected_count) and verify_erasure() against snapshot
    Note over VER: Unique fields and IDs checked (excludes shared values like "Example", "web signup", "Demo Basic")
    VER-->>PO: Confirm zero target IDs or unique values remain and audit chain passes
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
  "memory": {
    "tools": ["write_memory", "read_memory"],
    "write_roles": [
      {"role": "support_agent", "purpose": "customer_support"}
    ],
    "read_roles": [
      {"role": "support_agent", "purpose": "customer_support"},
      {"role": "privacy_officer", "purpose": "subject_access"},
      {"role": "privacy_officer", "purpose": "subject_erasure"}
    ],
    "scrub_patterns": ["email", "phone", "national_id"]
  },
  "access_request": {
    "role": "privacy_officer",
    "purpose": "subject_access",
    "require_human_approval": true
  },
  "erasure_request": {
    "role": "privacy_officer",
    "purpose": "subject_erasure",
    "require_human_approval": true,
    "hold_retention_tags": ["legal_hold", "statutory_retention"]
  }
}
```

### 4.3 Audit Record Schema (`demos/gdpr/out/audit.jsonl`, written by `audit_log.py`)

Each line is canonical sorted JSON (`separators=(",", ":")`) terminated by `\n`. Each `showcase.py` run emits **12** records:

| Field | Type | Description |
|---|---|---|
| `index` | `integer` | 1-based monotonic sequence number |
| `timestamp` | `string` | ISO-8601 UTC timestamp (`datetime.now(timezone.utc).isoformat()`) |
| `agent_id` | `string` | `"demo-agent"` (`support_agent`) or `"demo-officer"` (`privacy_officer`) |
| `role` | `string` | Caller-declared role (`"support_agent"` or `"privacy_officer"`) |
| `purpose` | `string` | Caller-declared purpose (`"customer_support"`, `"subject_access"`, or `"subject_erasure"`) |
| `tool` | `string` | `"lookup_customer"`, `"search_customers"`, `"write_memory"`, `"read_memory"`, `"access_request"`, or `"erasure_request"` |
| `subject_ids` | `array<string>` | Hex HMAC-SHA256 pseudonyms of `"subject:<customer_id>"` (pseudonymised, not anonymised) |
| `requested_fields` | `array<string>` | Requested field names (unlisted names replaced with `unknown_field_N`) |
| `decisions` | `object` | Map of each key in `requested_fields` to `"allow"`, `"redact"`, or `"deny"` |
| `policy_bundle_hash` | `string` | 64-char hex SHA-256 hash of raw `policy.json` bytes |
| `human_approval` | `object` *(optional)* | Present on authorized `access_request` and authorized `erasure_request`: `{"approver_id": "<hex HMAC-SHA256 of 'approver:<name>'>"}` |
| `memory_ids` | `array<string>` *(optional)* | Present on `write_memory`, `read_memory`, and held `erasure_request` events |
| `retention_tag` | `string` *(optional)* | Present on authorized `write_memory` events (e.g., `"ephemeral_session"`, `"legal_hold"`) |
| `scrubbed_categories` | `array<string>` *(optional)* | Present on `write_memory` when patterns were redacted (`"email"`, `"phone"`, `"national_id"`) |
| `status` | `string` *(optional)* | Present on `erasure_request` events (`"denied"`, `"rejected_identity"`, `"retained_legal_hold"`, `"ineligible"`, or `"erased"`) |
| `identity_check` | `string` *(optional)* | Present on allowed `erasure_request` events (`"mock_placeholder_passed"`) |
| `purged_memory_ids` | `array<string>` *(optional)* | Present on allowed `erasure_request` events |
| `purged_report_count` | `integer` *(optional)* | Present on allowed `erasure_request` events |
| `held_retention_tags` | `array<string>` *(optional)* | Present on Art. 17(3) held `erasure_request` events |
| `art_19_notification` | `string` *(optional)* | Present on allowed `erasure_request` events (`"placeholder_not_sent"`) |
| `pseudonym_notice` | `string` *(optional)* | States that retained HMAC-pseudonymised audit records remain personal data to anyone holding the key (not anonymised) |
| `previous_hash` | `string` | `"0" * 64` for index `1`, otherwise prior record's `hash` |
| `hash` | `string` | 64-char hex SHA-256 of canonical record (before `hash` and `signature`) |
| `signature` | `string` | 64-char hex HMAC-SHA256 of `hash` signed with `SessionKeys.signing_key` |

### 4.4 Implemented Mock Agent Memory Store Schema (`demos/gdpr/out/memory_store.json`)

Implemented in `memory_store.py` using pure Python stdlib, a gitignored JSON file (`demos/gdpr/out/memory_store.json`), and an in-memory `cache` dict — no live LLM, embeddings, or vector database:

| Field | Type | Example synthetic value | Policy & lifecycle handling |
|---|---|---|---|
| `memory_id` | `string` | `"MEM-001"` | Unique record key used for pre-/post-erasure snapshot checks |
| `subject_id` | `string` | `"C003"` | Links entry to subject; logged only as HMAC pseudonym in `audit.jsonl` |
| `session_id` | `string` | `"SESS-2026-001"` | Groups short-lived conversation/cache entries |
| `source` | `string` | `"support_note"` | Origin label (`support_note`, etc.) |
| `content` | `string` | `"Follow-up for Clover: reach at [REDACTED_EMAIL] or [REDACTED_PHONE] about Demo Basic."` | Scrubbed by `scrub_text()` on `write_memory`; purged on `erasure_request` |
| `created_at` | `string` (ISO-8601 UTC) | `"2026-12-23T16:50:38.140537+00:00"` | Supports TTL / storage-limitation checks (Art. 5(1)(e)) |
| `retention_tag` | `string` | `"ephemeral_session"` or `"legal_hold"` | Distinguishes purgeable memory from Art. 17(3)-exempt records |
| `erased` | `boolean` | `false` | Excluded when `true`; eligible entries are physically removed on erasure |

**Implemented redaction placeholders (`memory_store.SCRUB_PATTERNS`):**
- `email` → `[REDACTED_EMAIL]`
- `phone` → `[REDACTED_PHONE]` (tightened regex so ISO dates such as `2026-12-24` are preserved)
- `national_id` (`FAKE-NATIONAL-\d+`) → `[REDACTED_NATIONAL_ID]`

**Implemented `gateway.py` interception rules:**
- **`write_memory`:** Requires a role/purpose listed in `policy.json["memory"]["write_roles"]`; scrubs text via `memory_store.scrub_text()`, sets decision to `"redact"` when patterns are matched (otherwise `"allow"`), and logs pseudonymised `subject_id`, `memory_id`, `retention_tag`, and optional `scrubbed_categories`.
- **`read_memory`:** Requires a role/purpose listed in `policy.json["memory"]["read_roles"]`; excludes `erased == true` entries and populates `memory_store.cache` for the subject.
- **`erasure_request`:** Requires `policy.json["erasure_request"]` (`privacy_officer`, `subject_erasure`, non-empty `approved_by`); checks mock identity and Art. 17(3) `hold_retention_tags`; on allowed erasure, physically removes matching records from `out/memory_store.json`, evicts the subject from `memory_store.cache`, deletes matching `out/access_report_*` files, logs the Art. 19 placeholder (`placeholder_not_sent`), and appends a non-PII erasure record with `pseudonym_notice`.

### 4.5 Art. 15 Access Report Schema (`demos/gdpr/out/access_report_<pseudonym>.json/.md`)

Generated by `access_request.py` (`write_report()`):
- **`data_copy`:** Full 15-field synthetic customer record.
- **`audit_history`:** Matching pseudonymised records for the requesting subject from `out/audit.jsonl` (includes `index`, `timestamp`, `role`, `purpose`, `tool`, `subject_id_pseudonym`, `requested_fields`, `decisions`, and applicable optional memory/erasure/approval fields). Excludes cryptographic chain internals (`hash`, `previous_hash`, `signature`, `policy_bundle_hash`) and third-party `subject_ids`.
- **`supplementary_information`:** Controller placeholders (`purposes`, `recipients`, `retention`), `source`, `rights`, and `excluded_system_fields` explaining the omitted system fields and stating that retained HMAC-pseudonymised records remain personal data to key holders.

### 4.6 Zero-PII Guarantee

- All 10 records in `demos/gdpr/data/customers.json` are **100% synthetic mock data**: RFC 2606 `@example.com` emails, NANP reserved `555-0101`–`555-0110` phone numbers, fictional street addresses (`Imaginary Lane`), synthetic cities (`Sample Bay`, `Mock Harbor`), and prefixed mock identifiers (`FAKE-NATIONAL-*`, `FAKE-ORDER-*`).
- **Zero real personal data** is stored in the repository or emitted by the demo.
- Masked outputs (`c***@example.com`, `***0103`), scrubbed memory placeholders, and HMAC outputs remain **pseudonymised** personal data (Recital 26, Art. 4(5)), not anonymised data.

---

## 5. Security Boundaries, Resolved Items & Remaining Limitations

### Resolved in the Implemented Demo
1. **Hardcoded HMAC keys removed (`audit_log.py`):** Replaced with `SessionKeys`, supporting `GDPR_DEMO_PSEUDONYM_KEY` and `GDPR_DEMO_SIGNING_KEY` env vars (hex 16+ chars or raw UTF-8) and runtime `secrets.token_bytes(32)` fallback when no existing `out/audit.jsonl` is present. Retained HMAC-pseudonymised audit records remain personal data to anyone holding the key (not anonymised).
2. **In-session tail-truncation detection (`audit_log.py` / `verify.py` / `showcase.py`):** `showcase.py` passes `expected_count=12` into `verify_all()`, and `tamper_test()` verifies edited decision, deleted interior record, and tail truncation.
3. **Art. 15 report audit history (`access_request.py`):** Added `audit_history` with chain internals (`hash`, `previous_hash`, `signature`, `policy_bundle_hash`) and third-party `subject_ids` excluded and explained via `excluded_system_fields`.
4. **Structured `logging`:** Replaced `print()` calls across `demos/gdpr/*.py` with Python `logging` (`INFO`, `WARNING`, `ERROR`).
5. **Missing-customer audit-log guard (`gateway.py`):** Authorized `access_request` and `erasure_request` calls for a nonexistent `customer_id` skip writing an `allow`-all audit record.
6. **Verification precision & UTF-8 I/O (`verify.py`):** `contains_raw_values()` and `verify_erasure()` check unique fields and IDs against a pre-deletion snapshot (excluding shared values like `"Example"`, `"web signup"`, `"Demo Basic"`, booleans, and small ints); all `read_text()`/`write_text()` calls specify `encoding="utf-8"`.
7. **LF line endings (`run_demo.sh` / `.gitattributes`):** Added `demos/gdpr/.gitattributes` (`*.sh text eol=lf`).

### Remaining Limitations (Documented)
1. **Local stdlib simulation only:** No live `agentrust-trace`, `agent-manifest`, `cMCP`, or Cedar runtime is executed; spec versions are pending maintainer confirmation.
2. **No live LLM or vector database:** `memory_store.py` simulates prompt/memory interception locally using JSON and a Python `dict` cache.
3. **Caller-declared identity & no OS-level file barrier:** `role` and `purpose` are passed in-process, and Python code in the same process can still read `data/customers.json` directly instead of calling `Gateway`.
4. **Production tail truncation requires an external anchor:** Passing `expected_count` detects clean tail truncation inside an anchored check or single session; production deployments still require an external checkpoint or immutable store.
5. **Mock placeholders & static fixture retention:** Identity/authority verification (`identity_verified`) and Art. 19 recipient notification (`placeholder_not_sent`) are mock placeholders. Static `data/customers.json` is kept on disk for repeatable demo runs; backups and model weights remain outside runtime erasure.
6. **Maintainer alignment check:** Confirm with maintainers whether `requirements.txt` + `venv`, `Faker`, `pytest`, or PyPI `agentrust-trace` / `agent-manifest` / `examples/multi-tenant-saas` / `cMCP` alignment are required before final handoff.

---

## 6. Independent Approval

- **Prepared by:** Francis Maddumba (Guide Lead)
- **Independent Reviewer:** Pending Alvin (Demo Lead)
- **Status:** Draft — Awaiting independent review
- **Date:** `2026-12-24`
