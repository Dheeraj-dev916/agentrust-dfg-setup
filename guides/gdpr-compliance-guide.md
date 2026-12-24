# General Data Protection Regulation (GDPR): Guide

> **Metadata**
> - **Last reviewed:** `2026-12-24`
> - **Status:** `Draft 1`
> - **Aligned docs:** [`docs/research/gdpr-ai-scope.md`](../docs/research/gdpr-ai-scope.md), [`docs/compliance/gdpr-mapping.md`](../docs/compliance/gdpr-mapping.md), and [`demos/gdpr/`](../demos/gdpr/README.md)
> - **Spec version note:** Exact published version numbers and schema details for `agentrust-trace` / `TRACE`, `agent-manifest`, `cMCP` (`cmcp-runtime`), `cA2A`, and `agentrust-telemetry` are **pending maintainer confirmation**.

> [!IMPORTANT]
>
> **Not legal advice.** This guide is technical documentation written by student volunteers for the AgenTrust open-source project. It is not legal advice, and it does not certify, warrant, or guarantee compliance with the General Data Protection Regulation (GDPR) or any other law. Consult a qualified lawyer or Data Protection Officer (DPO) before relying on it.
>
> **Technical guardrails vs. data controller obligations.** AgenTrust provides technical guardrails at the agent-tool boundary (policy enforcement, access control, and tamper-evident audit logging). Selecting a lawful basis, verifying data subject identities, meeting access and erasure deadlines, running a Data Protection Impact Assessment (DPIA), notifying downstream recipients, and meeting all other controller and processor obligations under the GDPR remain the responsibility of the deploying organisation.

---

## What this guide covers

This guide is for developers, platform engineers, and privacy or security leads evaluating AgenTrust for AI agent systems that touch personal data. Draft 1 relies on the enacted text of **Regulation (EU) 2016/679 (GDPR)** and examines **Articles 5, 6, 9, 12–22, 25, 28, 30, 32–39, and 44–49** alongside the local Python standard-library simulation in [`demos/gdpr/`](../demos/gdpr/README.md). **EDPB Guidelines 01/2022** and the other external regulatory sources listed in [`docs/research/gdpr-ai-scope.md`](../docs/research/gdpr-ai-scope.md) are queued for Draft 2 verification before this guide cites specific holdings from them.

**Scope boundary — mutable memory/caches vs. model weights.** Erasure behaves differently depending on where personal data sits. Session context windows, prompt caches, operational databases, and Retrieval-Augmented Generation (RAG) vector stores are mutable and can be purged or expired at the application/storage layer. Pre-trained or fine-tuned **model weights** cannot trivially delete a single row after training, append-only audit logs break their cryptographic hash chain if edited, and backups or third-party Large Language Model (LLM) provider logs follow separate retention cycles. See Section 4 of [`docs/research/gdpr-ai-scope.md`](../docs/research/gdpr-ai-scope.md) for the full breakdown.

```mermaid
flowchart LR
    U["User Prompt / Subject Request"] --> C["1. Session Context & Prompt Cache (TTL / purge)"]
    C --> A["2. LLM Agent & Model Weights (no trivial row delete)"]
    A <-->|Tool Calls & Responses| G["AgenTrust Boundary / cMCP Gateway (policy, filtering, audit)"]
    G <--> D["3. Operational DB, Memory & Vector DB (demo: local JSON simulation)"]
    G --> L["4. TRACE / Audit Log (append-only; demo uses HMAC-SHA256 IDs)"]
    D -.-> B["5. Backups & Replicas (rotation cycle)"]
    A -.-> P["6. Third-Party LLM Provider Logs (Art. 28 / contract)"]
```

---

## Source

- **Primary binding law:** Regulation (EU) 2016/679 (GDPR), [EUR-Lex (ELI)](http://data.europa.eu/eli/reg/2016/679/oj). Reviewed `2026-12-13`.
- **External guidance & case law (queued for Draft 2):** Ten external sources—including **EDPB Guidelines 01/2022**—are catalogued in [`docs/research/gdpr-ai-scope.md`](../docs/research/gdpr-ai-scope.md) Section 2 and marked `Review pending`. Draft 1 does not rely on specific holdings or interpretations from them until they are re-verified online.
- **Legislative monitoring:** Proposed EU amendments (such as the Digital Omnibus proposal, COM(2025) 837, referenced in [`docs/research/gdpr-ai-scope.md`](../docs/research/gdpr-ai-scope.md)) are **not** enacted law and are not treated as law in this guide.

---

## The table

This summary splits **AgenTrust capability (spec)** from **what our demo simulates (`demos/gdpr/`)** so local Python simulation code is never mistaken for AgenTrust runtime behavior. For the full `Supported` / `Partially Supported` / `Not Supported` / `NA` rationale and DPIA dependencies, see [`docs/compliance/gdpr-mapping.md`](../docs/compliance/gdpr-mapping.md). All article citations refer to [Regulation (EU) 2016/679 (EUR-Lex)](http://data.europa.eu/eli/reg/2016/679/oj).

| Rule | AgenTrust capability (spec) | What our demo simulates (`demos/gdpr/`) | Proof it leaves | Covered? |
|---|---|---|---|---|
| **Art. 5(1)(a)** — Lawfulness, fairness, transparency | Logging tool calls helps explain runtime actions, but cannot establish lawfulness or fairness. | Scripted lookups and denials in `out/audit.jsonl`. | Runtime decision log only (no proof of fairness or transparency). | No |
| **Art. 5(1)(b)** — Purpose limitation | `cMCP` boundary policy can scope tools by role/purpose *(exact binding mechanism pending maintainer confirmation)*. | `policy.json` binds `role`/`purpose` to tools; **`purpose` is caller-declared in `demos/gdpr/`**, so it cannot stop an agent from claiming an allowed purpose without external enforcement. | `out/audit.jsonl` entries recording caller-declared `role`, `purpose`, `tool`, and decisions. | Partly — controller defines and enforces valid purposes. |
| **Art. 5(1)(c)** — Data minimisation | `cMCP` gateway applies policy filtering and Data Loss Prevention (DLP) egress controls *(exact `cmcp-runtime` redaction behavior pending maintainer confirmation)*. | `Gateway` filters fields, applies `mask()` (**masked / partially redacted** values such as `c***@example.com`, `***0103`), and `scrub_text()` inserts **redacted placeholders** (`[REDACTED_*]`). | Field decisions in `out/audit.jsonl` and scrubbed `out/memory_store.json` entries. | Partly — masked / partially redacted values remain personal data. |
| **Art. 5(1)(d)** — Accuracy | Not enforced at the gateway; hallucinated LLM outputs or stale memory are outside gateway control. | Not simulated. | None for factual accuracy. | No |
| **Art. 5(1)(e)** — Storage limitation | Audit logs are append-only; AgenTrust does not automate Time-to-Live (TTL) eviction, log rotation, or key expiry. | `retention_tag` strings on mock memory entries (`ephemeral_session`, `legal_hold`) illustrate tagging only. | None for automated retention enforcement. | No |
| **Art. 5(1)(f)** — Integrity and confidentiality | Signed, hash-chained `TRACE` records anchored to external transparency logs *(Ed25519 / asymmetric signing scheme pending maintainer confirmation)*. | Local **HMAC-SHA256** hash-chained signing (symmetric; no third-party non-repudiation) plus `expected_count` tail-truncation checks in `verify.py`. | `out/audit.jsonl` chain/signature and `verify.py` tamper-test output. | Partly — production needs asymmetric signing and external anchors. |
| **Art. 5(2)** — Accountability | Policy hashes, decision logs, and approval records provide runtime traceability. | `policy_bundle_hash`, decision records, and HMAC-SHA256 **pseudonymised** approver IDs in `out/audit.jsonl`. | `out/audit.jsonl` linking runtime calls to a policy hash. | Partly — records what controls ran, not legal compliance. |
| **Art. 6(1)** — Lawfulness of processing | Cannot establish or validate a lawful basis or legitimate-interest test. *Whether `Agent Manifest` supports declarative fields such as `data_scope` or legal-basis metadata is pending maintainer confirmation; declarations record claims, not legal truth.* | Not simulated. | None for legal validity. | No |
| **Art. 9(1)–(2)** — Special categories of data | Policy rules can restrict access to classified sensitive fields. | `policy.json` classifies `health_note` as `special_category` and denies it to `support_agent`. | `out/audit.jsonl` logging `health_note: "deny"` for `support_agent`. | Partly — cannot supply an Art. 9(2) legal exception. |
| **Arts. 12–14** — Transparency, notices & deadlines | Outside a runtime gateway; controllers must publish privacy notices and track statutory response deadlines (e.g., 1 month under Art. 12(3)). | Not simulated (reports print `TO BE COMPLETED BY THE CONTROLLER` placeholders). | None. | No |
| **Art. 15** — Right of access | Approval-gated reads and searchable audit logs can assist assembling a copy *(exact manifest/TRACE query APIs pending maintainer confirmation)*. | `access_request.py` compiles a synthetic `data_copy` and matching **pseudonymised** `audit_history` (chain internals and third-party IDs excluded) under `privacy_officer` gating. | `out/access_report_<pseudonym>.json`/`.md` and `human_approval` audit record. | Partly — controller handles ID checks, deadlines, and notices. |
| **Art. 16** — Right to rectification | No rectification workflow in AgenTrust's gateway/audit layer. | Not simulated. | None. | No |
| **Art. 17 & 17(3)** — Right to erasure & exceptions | End-to-end erasure across stores, vector DBs, backups, and model weights is not an AgenTrust capability. | `erasure_request.py` illustrates a mock purge (`C003`) vs. refusal (`C004`). **`legal_hold` is only a string label in `policy.json`, not a documented legal ground**—the controller must record which Art. 17(3) ground applies. | Demo erasure receipt and `verify.py` pre-deletion-snapshot check. | No — storage, vector DB, backup, and model-weight erasure are controller duties. |
| **Art. 18** — Right to restriction of processing | No processing-freeze / restriction state in the published guardrail scope. | Not simulated. | None. | No |
| **Art. 19** — Recipient notification | Not automated by AgenTrust. | Logs a mock placeholder (`art_19_notification.status = "placeholder_not_sent"`). | Placeholder field in demo erasure receipt only. | No — placeholder only in demo. |
| **Art. 20** — Right to data portability | No structured machine-readable export workflow for data portability. | Not simulated. | None. | No |
| **Art. 21** — Right to object | No objection-tracking or suppression workflow at the gateway. | Not simulated. | None. | No |
| **Art. 22** — Automated decision-making (ADM) | *Whether `Agent Manifest` supports declarative ADM fields or signed approval records is pending maintainer confirmation.* Even when recorded, logs cannot prove *meaningful* human authority, and declarations record claims, not legal truth. | Demo's `privacy_officer` gate protects Art. 15 access only, **not** Art. 22 decisions. | None for Art. 22 in the demo. | Partly — narrowly scoped to recording an approval step. |
| **Art. 25** — Data protection by design and default | Default-deny policy enforcement at the agent-tool boundary rather than prompt instructions. | `"default": "deny"`, unlisted field denial (`unknown_field_N`), and fail-closed `verify.py`. | `policy.json`, `policy_bundle_hash`, and `verify.py` exit status. | Partly — statutory duty binds the controller. |
| **Art. 28** — Processor obligations & DPAs | Contractual Data Processing Agreements (DPAs) with hosted LLM or infrastructure vendors are outside AgenTrust. | Not simulated. | None. | No |
| **Art. 30** — Records of processing activities (RoPA) | Policy bundles and audit logs supply technical inputs. *Whether `Agent Manifest` supports declarative `data_scope` or RoPA-linked fields is pending maintainer confirmation; declarations record claims, not legal truth.* | Versioned `policy.json` and structured `out/audit.jsonl` traces. | `policy.json` and tool/purpose audit trail. | Partly — does not replace a controller-maintained RoPA register. |
| **Art. 32** — Security of processing | Boundary isolation (`cMCP`), audit integrity (`TRACE`), and access control *(exact TEE/key-management details pending maintainer confirmation)*. | Default-deny `Gateway`, HMAC-SHA256 **pseudonymised** IDs, and fail-closed `verify.py`. | `out/audit.jsonl` verification output and policy denials. | Partly — key storage (HSM/KMS) and full-stack security are controller-owned. |
| **Arts. 33–34** — Personal data breach notification | Incident detection, 72-hour supervisory authority reporting, and individual breach notices are outside AgenTrust. | Not simulated. | None. | No |
| **Art. 35** — Data Protection Impact Assessment (DPIA) | Organisational risk-assessment duty outside a gateway. *Whether `Agent Manifest` supports declarative DPIA reference fields is pending maintainer confirmation; references do not substitute for a real DPIA.* | Not simulated. | None (configs/logs are technical inputs only). | No |
| **Arts. 37–39** — Data Protection Officer (DPO) | Statutory governance role outside a technical guardrail layer (`NA` in `gdpr-mapping.md`). | Not simulated. | None. | No |
| **Arts. 44–49** — International data transfers | Egress tracking (`agentrust-telemetry`, *spec version pending maintainer confirmation*) may help observe external endpoints, but cannot execute transfer mechanisms (e.g., SCCs/TIAs) for calls to external LLM APIs. | Not simulated. | None. | No |

**How to read `Covered?`:** Aligned with [`guides/TEMPLATE.md`](TEMPLATE.md) (`Yes`, `Partly`, or `No`). Zero GDPR rows are rated `Yes` (`Supported`) because legal accountability always remains with the deploying controller.

---

## Demo

The local Python standard-library simulation lives in [`demos/gdpr/`](../demos/gdpr/README.md) (architecture in [`demos/gdpr/architecture-plan.md`](../demos/gdpr/architecture-plan.md)). It uses **100% synthetic data** (`demos/gdpr/data/customers.json`: RFC 2606 `@example.com` addresses, reserved `555-01xx` numbers, and `FAKE-*` identifiers) and zero third-party packages.

Two short verbatim excerpts illustrate the local simulation's policy and masking logic:

- **Simulated Art. 17(3) hold-tag rule — [`demos/gdpr/policy.json`](../demos/gdpr/policy.json) (lines 44–49):**

```json
  "erasure_request": {
    "role": "privacy_officer",
    "purpose": "subject_erasure",
    "require_human_approval": true,
    "hold_retention_tags": ["legal_hold", "statutory_retention"]
  }
```

- **Local field masking — [`demos/gdpr/gateway.py`](../demos/gdpr/gateway.py) (lines 20–28):** Produces **masked / partially redacted** values (`c***@example.com`, `***0103`), which remain personal data:

```python
def mask(field, value):
    text = str(value)
    if field == "email":
        local, sep, domain = text.partition("@")
        if sep:
            return f"{local[:1]}***@{domain}"
    if len(text) <= 4:
        return "***"
    return f"***{text[-4:]}"
```

**Additional demo modules (linked directly to avoid snippet drift):**

- [`demos/gdpr/memory_store.py`](../demos/gdpr/memory_store.py) — JSON-backed mock memory store (`out/memory_store.json`) and in-memory `cache` dict; `scrub_text()` substitutes **redacted placeholders** (`[REDACTED_EMAIL]`, `[REDACTED_PHONE]`, `[REDACTED_NATIONAL_ID]`) on write.
- [`demos/gdpr/audit_log.py`](../demos/gdpr/audit_log.py) — `SessionKeys`, `load_keys()`, `pseudonym()` (HMAC-SHA256 **pseudonymised** subject/approver IDs), `signature()`, and `verify_chain()` (with `expected_count` tail-truncation check).
- [`demos/gdpr/access_request.py`](../demos/gdpr/access_request.py) — Art. 15 `data_copy` and matching **pseudonymised** `audit_history` (chain internals and third-party IDs excluded).
- [`demos/gdpr/erasure_request.py`](../demos/gdpr/erasure_request.py) — Simulated Art. 17 lifecycle (mock `identity_verified` flag, `hold_retention_tags` check, purge of memory/cache/reports, and Art. 19 `placeholder_not_sent`).
- [`demos/gdpr/verify.py`](../demos/gdpr/verify.py) — Fail-closed `verify_all()`, `UNIQUE_CUSTOMER_FIELDS` raw-value scan, `tamper_test()` (edited decision, deleted record, tail truncation), and snapshot-based `verify_erasure()`.
- [`demos/gdpr/agent.py`](../demos/gdpr/agent.py) & [`demos/gdpr/showcase.py`](../demos/gdpr/showcase.py) — 8 scripted `support_agent` calls and end-to-end runner (`12` audit records: `C003` erased vs. `C004` held under `legal_hold`, 11 `unittest` cases, `out/findings.md`, and `out/showcase.html`).

---

## Setup steps

These steps run the **local `demos/gdpr/` simulation** only (not production AgenTrust). Python 3.10+ is required; see [`demos/gdpr/README.md`](../demos/gdpr/README.md) for full details and sample output.

1. **Create and activate a virtual environment** (recommended):
   - POSIX: `python3 -m venv .venv && source .venv/bin/activate`
   - Windows (PowerShell): `python -m venv .venv; .venv\Scripts\Activate.ps1`
2. **Run the single-command demo:**
   - POSIX: `./demos/gdpr/run_demo.sh --no-browser`
   - Windows (PowerShell): `python demos/gdpr/showcase.py --no-browser`
3. **Run the unit tests:**
   - `python -m unittest discover -s demos/gdpr/tests -v`
4. **Demo-only multi-CLI environment variables:** When running `agent.py`, `access_request.py`, `erasure_request.py`, and `verify.py` separately against the same `out/audit.jsonl`, set both `GDPR_DEMO_PSEUDONYM_KEY` and `GDPR_DEMO_SIGNING_KEY` (16+ char hex string or UTF-8 string). **These are demo-only variables, not production AgenTrust configuration.**

---

## Data controller configuration steps

### A. AgenTrust-level technical configuration

*Exact field names, CLI flags, and package versions below are **pending maintainer confirmation** unless verified in this repository.*

1. **`Agent Manifest` governance metadata:** Declare agent identity, allowed roles/purposes, and approved tool scopes; confirm with maintainers whether fields such as `data_scope`, lawful-basis references, ADM flags, or DPIA references exist in your target spec version. Remember that manifest declarations record claims, not legal truth.
2. **`cMCP` / boundary policy allow-lists and schema filtering:** Enforce default-deny tool and field allow-lists at the gateway boundary (including separate policies for operational lookups vs. privileged subject-access workflows), and restrict special-category fields (Art. 9). Verify exact `cmcp-runtime` redaction/DLP options in the published spec before relying on them.
3. **`TRACE` audit verification and external anchoring:** Enable signed, hash-chained audit logging and anchor log heads or record counts to an independent immutable store (e.g., transparency logs such as SCITT) so clean tail truncation cannot go undetected. Verify whether your target `TRACE` version uses asymmetric signing (e.g., Ed25519) rather than symmetric HMAC.
4. **Processor, egress, and transfer controls:** Configure egress policies and runtime telemetry (`agentrust-telemetry`, *spec version pending maintainer confirmation*) to observe calls leaving your trust boundary toward third-party LLM APIs or external vector stores (Arts. 28, 44–49).

### B. Deploying-organisation legal & infrastructure controls

5. **Lawful basis, special-category grounds, and transparency (Arts. 6, 9, 12–14):** Document a valid Art. 6(1) basis (and Art. 9(2) exception where applicable), publish privacy notices, and track statutory response deadlines (1 month under Art. 12(3)).
6. **Authenticated identity verification & Art. 17(3) grounds:** Verify requester identity/authority via real authentication (not caller-supplied strings) and document the exact Art. 17(3) statutory ground behind any retention tag or hold (a string label like `legal_hold` is not a legal basis).
7. **Rights workflows, Art. 19 notifications, RoPA & DPIA:** Implement rectification (Art. 16), restriction (Art. 18), portability (Art. 20), objection (Art. 21), automated Art. 19 downstream recipient notifications, breach response (Arts. 33–34), an authoritative Art. 30 RoPA, and an Art. 35 DPIA (consulting supervisory authorities under Art. 36 where required).
8. **Production key management, rotation & destruction trade-offs:** Store pseudonymisation and signing keys separately from audit logs (Art. 4(5)) in a Hardware Security Module (HSM) or Key Management Service (KMS). Destroying a pseudonymisation key severs Art. 15 `audit_history` correlation and historical accountability (Art. 5(2)), while retaining the key keeps **pseudonymised** log records as personal data to key holders.
9. **OS, network & service-account isolation:** Isolate the agent runtime so it cannot bypass the gateway and read underlying databases, JSON stores, or object storage directly.
10. **Non-runtime storage layers:** Govern vector-DB compaction/rebuilds, backup expiry cycles, third-party LLM zero-retention DPAs (Art. 28), and exclusion of personal data from fine-tuning sets.

---

## What AgenTrust does not cover

- **Local Python stdlib simulation only:** `demos/gdpr/` runs **no** live `agentrust-trace`, `agent-manifest`, `cMCP` (`cmcp-runtime`), Trusted Execution Environment (TEE), or Cedar runtime.
- **No live LLM or vector database:** `memory_store.py` uses a JSON file (`out/memory_store.json`) and a Python `dict` cache—no embeddings, RAG chunks, or vector-index compaction semantics.
- **Caller-declared role/purpose and no OS-level isolation:** In `demos/gdpr/`, `role` and `purpose` are passed in-process, and Python code can still read `data/customers.json` directly without calling `Gateway`.
- **Pseudonymised / masked data is not anonymised:** HMAC-SHA256 IDs remain **personal data** to anyone holding the key (Art. 4(5), Recital 26), and **masked / partially redacted** outputs (`c***@example.com`, `***0103`) remain linkable personal data. Destroying a key does not automatically render logs anonymised if timestamps, field names, or access patterns still single someone out.
- **No Art. 22 meaningful-oversight guarantee:** Logging a `human_approval` event cannot prove the reviewer had real authority, competence, or time to override a decision.
- **Hallucinated or stale memory accuracy (Art. 5(1)(d)):** Gateway filtering does not verify factual accuracy of probabilistic LLM outputs or outdated memory entries.
- **Mock lifecycle placeholders and static fixture retention:** Identity checks (`identity_verified`) and Art. 19 notifications (`placeholder_not_sent`) are simulated stubs. `data/customers.json` remains intact on disk for repeatable runs; backups, replicas, and frozen model weights are outside runtime erasure.
- **External regulatory sources pending verification:** The 10 external sources in [`docs/research/gdpr-ai-scope.md`](../docs/research/gdpr-ai-scope.md) Section 2 (including EDPB Guidelines 01/2022) require online verification before Draft 2 cites specific holdings.

---

## Review notes

- **Author:** Francis Maddumba (Guide Lead)
- **Demo Lead / Joint Validation:** Alvin
- **Review partner:** Open (PM to assign by Jan 2, 2027; EU AI Act peer track per [`CONTRIBUTING.md`](../CONTRIBUTING.md) if confirmed)
- **Date reviewed:** `2026-12-24` (Draft 1)
