# GDPR Compliance Mapping Table

> **Metadata**
> - **Last reviewed:** `2026-12-23`
> - **Source baseline:** [`docs/research/gdpr-ai-scope.md`](../research/gdpr-ai-scope.md)
> - **Demo baseline:** [`demos/gdpr/`](../../demos/gdpr/README.md)
> - **Status:** Draft
> - **Guide path note:** This document references `guides/gdpr-compliance-guide.md` to match repository `README.md` and `CONTRIBUTING.md`.
> - **Spec version note:** Exact version numbers for `agentrust-trace` / `TRACE`, `agent-manifest`, `cMCP`, `cA2A`, and `agentrust-telemetry` are **pending maintainer confirmation**.

> [!IMPORTANT]
>
> **Not legal advice.** This mapping table is technical documentation written by student volunteers for the AgenTrust open-source project. It is not legal advice, and it does not certify or guarantee compliance with the General Data Protection Regulation (GDPR) or any other law. Consult a qualified lawyer or Data Protection Officer (DPO) before relying on it.
>
> **Technical guardrails vs. controller obligations.** AgenTrust provides technical guardrails at the agent-tool boundary (policy enforcement, field redaction, and tamper-evident audit logs). Choosing a lawful basis, verifying data subject identities, meeting access and erasure deadlines, running a Data Protection Impact Assessment (DPIA), and meeting all other controller and processor obligations under the GDPR remain the responsibility of the deploying organisation.

---

## 1. Purpose and How to Read This Document

This document maps GDPR requirements for Large Language Model (LLM) agents to **AgenTrust** (`agentrust-io.com`) and the local Python reference demonstration in [`demos/gdpr/`](../../demos/gdpr/README.md). It builds on [`docs/research/gdpr-ai-scope.md`](../research/gdpr-ai-scope.md) and serves as the source mapping for the GDPR guide (`guides/gdpr-compliance-guide.md`).

To keep table cells scannable on GitHub and accessible to screen readers (avoiding 150-word cells and `<br>` line breaks), **Section 2** provides a compact 5-column summary matrix and **Section 3** provides the full per-provision analysis, proof artifacts, and controller/DPIA dependencies.

### Assessment Columns & Guide Crosswalk

Each provision is evaluated across two distinct dimensions:

1. **Status (AgenTrust Capability Scope):** Measures how much of the GDPR requirement AgenTrust's published architecture (`agentrust-io.com`) addresses as a technical guardrail layer.
2. **Demo Evidence (`demos/gdpr/`):** Records what the local Python reference demo actually executes (`Demonstrated (simulated)`, `Not demonstrated`, or `Contradicted`). Because `demos/gdpr/` runs a local Python `Gateway` and `policy.json` with an HMAC-SHA256 hash chain rather than a live `cmcp-runtime` Trusted Execution Environment (TEE), Cedar engine, or transparency-anchored `TRACE` deployment, demonstrated behaviors are labeled **`Demonstrated (simulated)`** rather than `Verified`.

| Status (`gdpr-mapping.md`) | Guide Crosswalk (`guides/`) | Meaning in This Document |
|---|---|---|
| **Supported** | **Yes** | Documented AgenTrust capability directly handles the technical requirement at the agent-tool boundary. (Rare for GDPR provisions, because legal accountability remains with the controller.) |
| **Partially Supported** | **Partly** | Documented AgenTrust capability addresses part of the requirement (such as boundary filtering or audit logging), while the rest depends on application storage, model hosting, or organisational governance. |
| **Not Supported** | **No** | No documented AgenTrust capability addresses the requirement, or the feature is outside AgenTrust's technical scope. |
| **NA** | **No** *(N/A to technical layer)* | The provision governs purely statutory or organisational duties (such as appointing a DPO) that a software gateway cannot perform. |

> **Repo alignment note:** As of 2026-12-15, `docs/compliance/` contains no sibling compliance tables. [`guides/TEMPLATE.md`](../../guides/TEMPLATE.md) and [`CONTRIBUTING.md`](../../CONTRIBUTING.md) use a 4-column table (`Rule | How AgenTrust helps | Proof it leaves | Covered?` with `Yes`, `Partly`, `No`) for guides under `guides/`. This file uses the `Supported` / `Partially Supported` / `Not Supported` / `NA` labels and maps them directly to `Yes` / `Partly` / `No` via the table above.

---

## 2. Summary Compliance Matrix

The matrix is organised into **Tier 1 (Core Acceptance Criteria)** and **Tier 2 (Supporting & Boundary Provisions)** required to interpret Tier 1 and `demos/gdpr/` accurately.

| GDPR Provision | Obligation Summary | Status | Demo Evidence | Key Scope & Boundary Note |
|---|---|---|---|---|
| **Tier 1 — Core Acceptance Criteria** | | | | |
| **Art. 5(1)(c)**<br>Data minimisation | Process only personal data adequate, relevant, and limited to what is necessary. | **Partially Supported** | **Demonstrated (simulated)** | Gateway enforces default-deny and field redaction/allow-lists; masked values remain personal data (Recital 26). |
| **Art. 17**<br>Right to erasure | Erase personal data without undue delay when Art. 17(1) applies. | **Not Supported** | **Not demonstrated** | No deletion workflow in AgenTrust or `demos/gdpr/`; deleting log entries breaks the SHA-256 hash chain. |
| **Art. 22**<br>Automated decision-making | Restrict solely automated decisions with legal or similarly significant effects. | **Partially Supported** *(narrowly scoped)* | **Not demonstrated** | Spec supports recording human-approval steps, which cannot prove *meaningful* human authority; demo gate covers Art. 15 only. |
| **Art. 25**<br>Data protection by design & default | Implement technical/organisational measures (25(1)) and protective defaults (25(2)). | **Partially Supported** | **Demonstrated (simulated)** | Default-deny policy and fail-closed verification support Art. 25, but legal duty binds the controller. |
| **Tier 2 — Supporting & Boundary Provisions** | | | | |
| **Art. 5(1)(b)**<br>Purpose limitation | Collect data for specified, explicit, legitimate purposes and prevent incompatible reuse. | **Partially Supported** | **Demonstrated (simulated)** | Policy binds agent role and declared purpose (`customer_support` vs. `subject_access`) to allow-listed tools. |
| **Art. 5(1)(e)**<br>Storage limitation | Keep identifiable personal data no longer than necessary. | **Not Supported** | **Not demonstrated** | Audit logs are append-only; TTLs, log rotation, and key-expiry governance remain controller duties. |
| **Art. 5(1)(f)**<br>Integrity & confidentiality | Protect personal data against unauthorised processing, loss, or tampering. | **Partially Supported** | **Demonstrated (simulated)** | Hash-chained, HMAC-signed `audit.jsonl` detects tampering; symmetric HMAC lacks third-party non-repudiation. |
| **Art. 5(2)**<br>Accountability | Controller must be able to demonstrate compliance with Art. 5(1) principles. | **Partially Supported** | **Demonstrated (simulated)** | Policy hashes, decision logs, and approval events provide runtime evidence, but cannot prove legal compliance alone. |
| **Art. 6(1)**<br>Lawfulness of processing | Establish a valid lawful basis before processing personal data. | **Not Supported** | **Not demonstrated** | A technical gateway cannot establish or validate a lawful basis or complete an Art. 6(1)(f) balancing test. |
| **Art. 9(1)–(2)**<br>Special categories of data | Prohibit health/biometric/sensitive data unless an Art. 9(2) ground applies. | **Partially Supported** | **Demonstrated (simulated)** | Demo classifies `health_note` as `special_category` and denies it to `support_agent`, but cannot supply an Art. 9(2) ground. |
| **Art. 15**<br>Right of access *(demo focus)* | Confirm processing, provide a data copy, and supply supplementary information. | **Partially Supported** | **Demonstrated (simulated)** | `access_request.py` compiles the subject data copy under `privacy_officer` approval; controller must complete notices and ID checks. |
| **Art. 30**<br>Records of processing activities | Maintain structured records of processing purposes, categories, recipients, and security. | **Partially Supported** | **Demonstrated (simulated)** | Policy bundles and structured `audit.jsonl` traces supply technical evidence inputs for controller RoPA entries. |
| **Art. 32**<br>Security of processing | Implement risk-appropriate technical security measures (pseudonymisation, integrity, access control). | **Partially Supported** | **Demonstrated (simulated)** | Default-deny gateway, keyed HMAC pseudonyms, and fail-closed `verify.py` support boundary security; key storage is controller-owned. |
| **Art. 35**<br>Data Protection Impact Assessment | Assess high-risk processing (including automated profiling or large-scale Art. 9 data) before deployment. | **Not Supported** | **Not demonstrated** | Purely a controller governance obligation; flagged as a mandatory organisational dependency across all high-risk workflows. |
| **Arts. 37–39**<br>Data Protection Officer (DPO) | Designate, position, and involve a DPO where required by law. | **NA** | **Not demonstrated** | Statutory governance role outside the scope of a technical gateway or runtime layer. |

### Provisions Not Assessed in Full Detail Above
To keep this table focused on the core scope and `demos/gdpr/` artifacts, the following GDPR provisions from [`docs/research/gdpr-ai-scope.md`](../research/gdpr-ai-scope.md) are **not mapped as standalone rows** here and remain controller responsibilities unless noted: **Art. 5(1)(a)** (lawfulness, fairness, transparency — see Section 3 *Art. 5* of [`gdpr-ai-scope.md`](../research/gdpr-ai-scope.md)), **Art. 5(1)(d)** (accuracy of probabilistic LLM outputs — see Section 3 *Art. 5* of [`gdpr-ai-scope.md`](../research/gdpr-ai-scope.md)), **Arts. 12–14** (transparency notices and statutory response timelines), **Art. 16** (rectification), **Arts. 18–21** (restriction, recipient notification, portability, objection), **Art. 28** (processor agreements with hosted LLM providers), **Arts. 33–34** (breach notification), and **Arts. 44–49** (international data transfers).

---

## 3. Detailed Per-Provision Analysis & Evidence

### Tier 1 — Core Acceptance Criteria

#### Art. 5(1)(c) — Data Minimisation
- **Status:** `Partially Supported` | **Demo Evidence:** `Demonstrated (simulated)` *(local Python simulation; synthetic data; single agent)*
- **How AgenTrust Helps:**
  - **Spec:** Confidential Model Context Protocol (`cMCP`) gateway applies policy rules and Data Loss Prevention (DLP) egress controls to filter tool inputs and outputs before data enters the model context.
  - **Demo:** Local Python `Gateway` enforces `policy.json` with `"default": "deny"`. For `support_agent` (`purpose: "customer_support"`), only `"public"` fields (`customer_id`, `first_name`, `city`, `plan`, `order_count`) are `allow`ed; `"redact_fields"` (`email`, `phone`, classified `"personal"`) are masked (`c***@example.com` for emails with `@`, `***` + last 4 characters for strings > 4 chars, or `***` if ≤ 4 chars); all other `"personal"`, `"restricted"` (`national_id`), and `"special_category"` (`health_note`) fields default to `deny`. Unlisted fields are denied and logged as `unknown_field_1`, `unknown_field_2`, etc.
- **Proof It Leaves:** Hash-chained entries in `out/audit.jsonl` written for **every** tool call (allowed, redacted, and denied), recording `agent_id`, `role`, `purpose`, `tool`, HMAC-SHA256 `subject_ids`, `requested_fields` (or `unknown_field_N`), `decisions`, and `policy_bundle_hash`—with zero raw customer values.
- **Organisational & DPIA Dependency:** Controller must define purpose-specific allow-lists, block non-gateway data paths to the LLM, treat masked values (such as `c***@example.com`) as personal data under Recital 26 rather than anonymous data, and document necessity in a DPIA (Art. 35).
- **Sources:** GDPR Art. 5(1)(c), Art. 4(5), Recital 26; EDPB Opinion 28/2024, paras. 97–98 (sources checked 2026-12-13).

#### Art. 17 — Right to Erasure ("Right to Be Forgotten")
- **Status:** `Not Supported` | **Demo Evidence:** `Not demonstrated` *(no erasure workflow exists in `demos/gdpr/`)*
- **How AgenTrust Helps:**
  - **Spec:** End-to-end deletion across operational databases, vector stores, model weights, and backups is not a specified AgenTrust capability.
  - **Demo:** `demos/gdpr/` implements no erasure script, vector index purge, or cache eviction. Both `demos/gdpr/README.md` and `verify.py` (`write_findings`) explicitly note that retention and erasure handling are outside the exercise. Deleting records from append-only `out/audit.jsonl` would break the SHA-256 hash chain in `verify_chain()`.
  - **Scope Note:** Even if simulated Art. 17 erasure against a mock vector store/cache were added as demo application code, storage-layer deletion remains a controller/application responsibility rather than an AgenTrust capability, so this row remains `Not Supported`.
- **Proof It Leaves:** None for erasure execution. (`out/audit.jsonl` avoids raw PII by storing keyed HMAC pseudonyms and field names only, which is compatible with erasure-minimising log design without implementing erasure itself.)
- **Organisational & DPIA Dependency:** Controller must implement cascading deletion across databases, agent memory, and vector stores (including index compaction/rebuilds); exclude personal data from fine-tuning sets (frozen model weights cannot trivially delete single rows); manage backup cycles and third-party LLM retention (Art. 28); and document audit-log retention bases (for example, assessing with legal counsel whether Art. 17(3)(e) legal claims or legitimate-interest/security grounds may be argued for retaining pseudonymised logs) plus HMAC key lifecycle in a DPIA.
- **Sources:** GDPR Art. 17, Art. 19, Recital 26; EDPB Opinion 28/2024, paras. 34, 102, 107, 114; EDPB ChatGPT Taskforce Report, para. 7 (sources checked 2026-12-13).

#### Art. 22 — Automated Individual Decision-Making & Profiling
- **Status:** `Partially Supported` *(narrowly scoped to recording that an approval step occurred)* | **Demo Evidence:** `Not demonstrated`
- **How AgenTrust Helps:**
  - **Spec:** AgenTrust Agent Manifests (`cA2A` / `TRACE` approval-lifecycle records; **pending maintainer confirmation** of published `cA2A` / `TRACE` spec versions and exact schema attribution) can record whether a human-approval event preceded a gated action.
  - **Demo:** `access_request.py` gates Art. 15 data-copy assembly behind `Gateway(officer=True)` (`role="privacy_officer"`) and a non-empty `--approved-by` CLI string (not backed by identity-provider authentication). Releasing a subject's own data to them is not an automated decision about them, so **this demo gate is not Art. 22 evidence**.
- **Proof It Leaves:** `human_approval` event in `out/audit.jsonl` containing `approver_id` (keyed HMAC pseudonym of `--approved-by.strip()`), role, timestamp, and `policy_bundle_hash`. In `demos/gdpr/`, this evidences access control and accountability (Arts. 5(2), 25, 32), not Art. 22 compliance.
- **Organisational & DPIA Dependency:** Technical approval logs prove only that a human step was recorded—not that human oversight was *meaningful* rather than a rubber stamp. Controller must determine legally whether an agent output or score has legal or similarly significant effects (including scores relied upon by third parties per CJEU *SCHUFA*, Case C-634/21), ensure reviewers have real authority and competence to override outputs (WP251rev.01), enforce Art. 22(4) restrictions on special-category data, and conduct a mandatory DPIA under Art. 35(3)(a).
- **Sources:** GDPR Art. 22; CJEU *SCHUFA* (Case C-634/21, paras. 43–52, 73); WP29/EDPB Guidelines WP251rev.01, Part IV.A (sources checked 2026-12-13).

#### Art. 25 — Data Protection by Design and by Default
- **Status:** `Partially Supported` | **Demo Evidence:** `Demonstrated (simulated)` *(local Python simulation of default-deny gateway and fail-closed verification)*
- **How AgenTrust Helps:**
  - **Spec:** Enforces policy-at-the-boundary controls (`cMCP`, policy engine, attenuated delegation, and `TRACE` integrity) rather than relying on fragile prompt instructions.
  - **Demo:** `Gateway` enforces `"default": "deny"` across tools, roles, purposes, and unlisted fields (`unknown_field_N`). `verify.py` operates fail-closed (exiting with status `1` on chain, signature, trailing-newline, or raw-PII failure, and `0` only when all checks pass), including `tamper_test()` verification against modified decisions and deleted interior records. *(Note: `demos/gdpr/` uses a local Python `Gateway` and `policy.json`, not a live TEE or Cedar runtime.)*
- **Proof It Leaves:** `policy.json` configuration, SHA-256 `policy_bundle_hash` embedded in every `out/audit.jsonl` record, and fail-closed verification output from `verify.py`.
- **Organisational & DPIA Dependency:** Art. 25 binds data controllers (Recital 78 only encourages tool producers to consider it). Controller must configure least-privilege roles, retention periods, and access limits across the full system and assess state of the art, implementation cost, and risks to individuals in a DPIA (Art. 35).
- **Sources:** GDPR Art. 25(1)–(2), Recital 78; EDPB Guidelines 4/2019, Section 2.2 (sources checked 2026-12-13).

---

### Tier 2 — Supporting & Boundary Provisions

#### Art. 5(1)(b) — Purpose Limitation
- **Status:** `Partially Supported` | **Demo Evidence:** `Demonstrated (simulated)`
- **How AgenTrust Helps:** `policy.json` separates routine lookups (`role: "support_agent"`, `purpose: "customer_support"`, `tools: ["lookup_customer", "search_customers"]`) from privileged access requests (`role: "privacy_officer"`, `purpose: "subject_access"`, `require_human_approval: true`) and denies mismatched purpose-tool requests.
- **Proof It Leaves:** `out/audit.jsonl` entries recording declared `purpose`, `role`, `tool`, and field-level decisions.
- **Organisational & DPIA Dependency:** Controller defines valid, compatible purposes in privacy notices and policies and prevents downstream reuse of logs or Retrieval-Augmented Generation (RAG) stores.
- **Sources:** GDPR Art. 5(1)(b) (sources checked 2026-12-13).

#### Art. 5(1)(e) — Storage Limitation
- **Status:** `Not Supported` | **Demo Evidence:** `Not demonstrated`
- **How AgenTrust Helps:** AgenTrust produces append-only audit logs (`TRACE`) and does not automate retention schedules, TTL eviction, or cryptographic key destruction.
- **Proof It Leaves:** None for retention enforcement.
- **Organisational & DPIA Dependency:** Controller must set TTLs for session/KV caches, establish log retention schedules, and govern HMAC key lifecycle (logs remain personal data while the HMAC key exists under Art. 4(5)).
- **Sources:** GDPR Art. 5(1)(e), Art. 4(5); EDPB Guidelines 01/2025 (sources checked 2026-12-13).

#### Art. 5(1)(f) — Integrity and Confidentiality
- **Status:** `Partially Supported` | **Demo Evidence:** `Demonstrated (simulated)`
- **How AgenTrust Helps:**
  - **Spec:** Signed, tamper-evident `TRACE` records anchored to external transparency logs (such as SCITT) and hardware-isolated `cMCP` execution.
  - **Demo:** `audit_log.py` writes SHA-256 hash-chained `out/audit.jsonl` signed with a demo HMAC key; `verify.py` detects tampered decisions, deleted interior records, missing trailing newlines, and raw customer values. **Caveats:** Symmetric HMAC provides tamper-evidence, not third-party non-repudiation; `verify_chain()` does not detect clean whole-line tail truncation of the final complete entry because no external anchor or expected record count is stored.
- **Proof It Leaves:** `out/audit.jsonl` (hash chain, HMAC signature, `policy_bundle_hash`) and `verify.py` output.
- **Organisational & DPIA Dependency:** Controller must manage production keys in a Hardware Security Module (HSM) or Key Management Service (KMS) and anchor log heads externally to prevent tail truncation.
- **Sources:** GDPR Art. 5(1)(f), Art. 32 (sources checked 2026-12-13).

#### Art. 5(2) — Accountability
- **Status:** `Partially Supported` | **Demo Evidence:** `Demonstrated (simulated)`
- **How AgenTrust Helps:** Combines deterministic policy enforcement (`policy_bundle_hash`), complete logging of allowed and denied tool calls, and named-approver records in `out/audit.jsonl`.
- **Proof It Leaves:** Verifiable audit trail linking runtime tool executions and approval events to a specific policy bundle hash.
- **Organisational & DPIA Dependency:** Runtime logs demonstrate *what technical controls ran*, not *that processing was lawful or fair*. Controller retains full accountability for governance policies, DPIAs, and legal assessments.
- **Sources:** GDPR Art. 5(2) (sources checked 2026-12-13).

#### Art. 6(1) — Lawfulness of Processing
- **Status:** `Not Supported` | **Demo Evidence:** `Not demonstrated`
- **How AgenTrust Helps:** Neither a gateway nor a policy file can establish, validate, or prove a lawful basis under Art. 6(1). Under EDPB Opinion 28/2024 (paras. 97–98), baseline compliance measures such as data minimisation should not be assumed to count as extra "mitigating measures" that tip a legitimate-interest balancing test (Art. 6(1)(f)); treat any reliance on technical filters in a balancing test conservatively and confirm with legal counsel.
- **Proof It Leaves:** None for legal validity (`audit.jsonl` only records technical rule enforcement after the controller selects a basis).
- **Organisational & DPIA Dependency:** Controller must document a valid Art. 6(1) basis for training, RAG ingestion, tool calls, and logging, and complete a Legitimate Interests Assessment (LIA) where relying on Art. 6(1)(f).
- **Sources:** GDPR Art. 6(1); EDPB Opinion 28/2024, paras. 60, 66–107 (sources checked 2026-12-13).

#### Art. 9(1)–(2) — Special Categories of Personal Data
- **Status:** `Partially Supported` | **Demo Evidence:** `Demonstrated (simulated)`
- **How AgenTrust Helps:** `policy.json` classifies `"health_note": "special_category"`. Because `support` only allows `"public"` fields and only redacts `"personal"` fields in `redact_fields`, `health_note` is `deny`ed for `support_agent` (and only `allow`ed in `access_request` for `privacy_officer` with `human_approval`). Blocking a field prevents unauthorised model exposure, but cannot supply an Art. 9(2) legal exception.
- **Proof It Leaves:** `out/audit.jsonl` entry logging `health_note: "deny"` for `support_agent`.
- **Organisational & DPIA Dependency:** Controller must classify special-category fields in source stores, establish an Art. 9(2) exception before any processing, and run a mandatory DPIA for large-scale Art. 9 processing (Art. 35(3)(b)).
- **Sources:** GDPR Art. 9(1)–(2), Art. 35(3)(b) (sources checked 2026-12-13).

#### Art. 15 — Right of Access *(Extended Demo Context)*
- **Status:** `Partially Supported` | **Demo Evidence:** `Demonstrated (simulated)`
- **How AgenTrust Helps:** `access_request.py` requires `Gateway(officer=True)` (`privacy_officer` role) and non-empty `--approved-by`, queries subject records, and writes `out/access_report_<pseudonym>.json` and `out/access_report_<pseudonym>.md` containing `data_copy` and `supplementary_information` (`purposes`, `recipients`, and `retention` set to `"TO BE COMPLETED BY THE CONTROLLER"`; `source` populated from `data["source"]`; `rights` populated with a static Art. 15–21/77 summary).
- **Proof It Leaves:** `human_approval` record in `out/audit.jsonl` and generated `out/access_report_<pseudonym>.json`/`.md`.
- **Organisational & DPIA Dependency:** Controller must verify requester identity, meet the 1-month deadline (Art. 12(3)), populate all `TO BE COMPLETED BY THE CONTROLLER` fields, and decide whether pseudonymous `audit.jsonl` entries fall within the Art. 15 copy (EDPB Guidelines 01/2022).
- **Sources:** GDPR Art. 12, Art. 15; EDPB Guidelines 01/2022, Section 2 (sources checked 2026-12-13).

#### Art. 30 — Records of Processing Activities (RoPA)
- **Status:** `Partially Supported` | **Demo Evidence:** `Demonstrated (simulated)`
- **How AgenTrust Helps:** Declarative `policy.json` definitions (roles, declared purposes, tool allow-lists, and field classifications) and structured `out/audit.jsonl` traces provide machine-readable evidence of technical data flows and safeguards.
- **Proof It Leaves:** Versioned `policy.json` (`policy_bundle_hash`) and structured tool/purpose logs in `out/audit.jsonl`.
- **Organisational & DPIA Dependency:** Controller must maintain the full Art. 30 register covering controller/DPO contact details, retention schedules, recipient categories, and international transfer safeguards.
- **Sources:** GDPR Art. 30(1)–(2) (sources checked 2026-12-13).

#### Art. 32 — Security of Processing
- **Status:** `Partially Supported` | **Demo Evidence:** `Demonstrated (simulated)`
- **How AgenTrust Helps:** Combines boundary isolation (`cMCP` spec / default-deny `Gateway` demo), pseudonymisation of subject/approver identifiers via keyed HMAC-SHA256, and fail-closed integrity checks (`verify.py`).
- **Proof It Leaves:** `out/audit.jsonl` hash-chain and HMAC verification results plus policy enforcement records.
- **Organisational & DPIA Dependency:** Controller must manage production cryptographic keys in HSM/KMS, secure underlying databases and LLM endpoints, and test resilience across the full stack.
- **Sources:** GDPR Art. 32(1)–(2) (sources checked 2026-12-13).

#### Art. 35 — Data Protection Impact Assessment (DPIA)
- **Status:** `Not Supported` | **Demo Evidence:** `Not demonstrated`
- **How AgenTrust Helps:** Conducting a DPIA is an organisational risk-management and legal obligation that cannot be automated by a gateway.
- **Proof It Leaves:** None (policy configs and audit logs serve only as technical inputs into the controller's DPIA documentation).
- **Organisational & DPIA Dependency:** Controller must complete a DPIA prior to high-risk deployment (Art. 35(3)(a)–(c)) and consult the supervisory authority under Art. 36 if residual high risk cannot be mitigated.
- **Sources:** GDPR Art. 35, Art. 36 (sources checked 2026-12-13).

#### Arts. 37–39 — Data Protection Officer (DPO)
- **Status:** `NA` | **Demo Evidence:** `Not demonstrated`
- **How AgenTrust Helps:** Not applicable to a technical guardrail layer; designating, resourcing, and consulting a DPO are statutory organisational duties.
- **Proof It Leaves:** None.
- **Organisational & DPIA Dependency:** Controller/processor must appoint a DPO where required under Art. 37(1) and involve the DPO in all data protection matters (Art. 38).
- **Sources:** GDPR Arts. 37–39 (sources checked 2026-12-13).

---

## 4. Storage-Layer Breakdown for Erasure (Art. 17) and Retention (Art. 5(1)(e))

Because LLM agents read and write across multiple storage layers, Art. 17 erasure cannot be solved by a single gateway setting.

| Storage Layer | Personal Data Stored | Can Art. 17 Erasure Work Directly? | AgenTrust / Demo Coverage | Controller & Engineering Action Required |
|---|---|---|---|---|
| **1. Session Context & Prompt Caches** | Active prompt window, conversation history, inference KV caches. | **Yes** *(via TTL expiry or session purge)* | **Not demonstrated** in `demos/gdpr/`. | Configure short Time-to-Live (TTL) limits, avoid raw prompt logging, and purge active caches on erasure requests. |
| **2. Operational DBs, Agent Memory & Vector Stores (RAG)** | Customer records, long-term memory entries, text chunks, embeddings, metadata. | **Yes, in principle** *(mutable stores)* | **Not Supported** (application/storage layer outside AgenTrust; not implemented in `demos/gdpr/`). | Tag records and embeddings by subject/tenant ID; execute cascading deletes; trigger vector index compaction/rebuild so tombstoned vectors are physically removed. |
| **3. Model Weights (Pre-trained or Fine-tuned)** | Model parameters that may memorise or regurgitate training PII. | **No** *(no trivial row-level delete)* | **Not Supported** (model lifecycle outside AgenTrust). | Exclude personal data from fine-tuning datasets; test for memorisation/extraction risk (EDPB Opinion 28/2024); evaluate retraining, machine unlearning, or output-level suppression filters. |
| **4. Tamper-Evident Audit Logs (`TRACE` / `audit.jsonl`)** | Tool decisions, timestamps, field names, keyed HMAC subject/approver pseudonyms. | **Structural conflict** *(deleting entries breaks SHA-256 hash chain)* | **Not Supported** for erasure execution *(compatible with erasure-minimising design: zero raw PII logged in `demos/gdpr/`)*. | Store **no raw PII values** in logs; protect HMAC keys separately (Art. 4(5)); define log retention periods and document legal grounds for retention (confirming with counsel whether Art. 17(3)(e) or Art. 6(1)(f) applies); assess residual singling-out risk even after key destruction (Recital 26). |
| **5. Backups & Replicas** | Point-in-time snapshots of databases and logs. | **Delayed** *(until backup rotation/expiry)* | **Not Supported** (infrastructure governance). | Document backup retention cycles and ensure deleted subjects are suppressed if a backup is restored. |
| **6. Third-Party LLM Providers** | Prompts, completions, and abuse-monitoring logs held by external API vendors. | **Contract-dependent** | **Partially Supported** (gateway redaction shrinks what is sent; provider retention is outside AgenTrust). | Execute Art. 28 Data Processing Agreements (DPAs), enable zero-data-retention endpoints where available, and verify Chapter V transfer safeguards (Arts. 44–49). |

---

## 5. Non-Technical & DPIA Dependencies Checklist (Art. 35 & Controller Duties)

Before production deployment, the deploying controller must complete and document:

1. **Data Protection Impact Assessment (Art. 35):** Required whenever LLM agent processing is likely to result in a high risk to individuals—especially when combining new technologies with profiling/automated decisions (Art. 35(3)(a)), large-scale special-category data (Art. 35(3)(b)), or large-scale systematic monitoring (Art. 35(3)(c)). The DPIA must evaluate system-wide data flows beyond the `cMCP` gateway, model training provenance (EDPB Opinion 28/2024), and residual re-identification risks in pseudonymised logs.
2. **Lawful Basis & Legitimate Interest Balancing (Art. 6 & Art. 9):** Document the specific Art. 6(1) basis (and Art. 9(2) exception for special-category fields) for every stage: knowledge-base ingestion, tool execution, prompt/response handling, and audit logging.
3. **Human Oversight Design for Automated Decisions (Art. 22):** Identify any workflow whose output has legal or similarly significant effects (*SCHUFA*, Case C-634/21), and establish substantive human review procedures with authority to override the agent (WP251rev.01).
4. **Data Subject Rights Operations (Arts. 12–21):** Maintain identity verification, 1-month response tracking (Art. 12(3)), supplementary privacy notices for Art. 15 reports, rectification workflows (Art. 16), and cross-store erasure + recipient notification workflows (Arts. 17 and 19).
5. **Cryptographic Key & Log Retention Governance (Art. 4(5), Art. 5(1)(e), Art. 32):** Store HMAC/signing keys separately from `audit.jsonl`, enforce key-rotation and retention policies, and document legal grounds for retaining audit records after a subject erasure request.
6. **Processor Contracts & International Transfers (Art. 28, Arts. 44–49):** Put DPAs and transfer mechanisms (such as Standard Contractual Clauses and Transfer Impact Assessments) in place for hosted LLM inference providers and external vector/cloud infrastructure.