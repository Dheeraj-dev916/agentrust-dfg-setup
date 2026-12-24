# GDPR AI Governance Scope and Legal Basis Research

> **Metadata**
> - **Last reviewed:** `2026-12-23`
> - **Scope:** GDPR Articles 5, 6, 15, 17, 22, 25, and 30 + EDPB Guidelines 01/2022 (with context on Articles 9 and 28)
> - **Status:** Active / draft aligned to the XRSI Project Resource Roadmap
> - **Spec version note:** Exact version numbers for AgenTrust specifications (`agentrust-trace` / `TRACE`, `agent-manifest`, `cMCP`, `cA2A`, `agentrust-telemetry`) are **pending maintainer confirmation**.

> [!IMPORTANT]
>
> **Not legal advice.** This document is technical research written by student volunteers for the AgenTrust open-source project. It is not legal advice, and it does not certify or guarantee compliance with the GDPR or any other law. Consult a qualified lawyer or Data Protection Officer before relying on it.
>
> **Technical guardrails vs. controller obligations.** AgenTrust provides technical guardrails at the agent-tool boundary (policy enforcement, field redaction, tamper-evident audit logs). Choosing a lawful basis, verifying data subject identities, meeting access and erasure deadlines, running a Data Protection Impact Assessment (DPIA), and meeting all other controller and processor obligations under the GDPR remain the responsibility of the deploying organisation.

## 1. Purpose and Scope

This document is the research basis for the GDPR demonstration in [`demos/gdpr/`](../../demos/gdpr/README.md), the compliance mapping table (`docs/compliance/gdpr-mapping.md`) and the GDPR compliance guide (`guides/gdpr-compliance-guide.md`).

It examines how **Articles 5, 6, 15, 17, 22, 25 and 30** of the GDPR apply to Large Language Model (LLM) agents, agent memory stores and automated decision-making. It also touches on Articles 9 and 28 where they change the analysis. It draws on two reference layers:

1. **AgenTrust's published architecture** ([agentrust-io.com](https://agentrust-io.com)) — exact spec versions for `agentrust-trace` / `TRACE`, `agent-manifest`, `cMCP`, `cA2A` and `agentrust-telemetry` are **pending maintainer confirmation**.
2. **The GDPR demonstration** in `demos/gdpr/`, as described in Section 5.

**Out of scope:** legal analysis beyond the GDPR, new AgenTrust features, and any claim that using AgenTrust makes an organisation compliant.

---

## 2. Primary Legal and Regulatory Sources

| Source | Reference / date | Relevance to LLM agents |
|---|---|---|
| **GDPR**, Regulation (EU) 2016/679 | [EUR-Lex (ELI)](http://data.europa.eu/eli/reg/2016/679/oj). Reviewed 2026-12-13. | Binding law: principles (Art. 5), lawful bases (Art. 6), special categories (Art. 9), data subject rights (Arts. 12–22), design/default (Art. 25), processors (Art. 28), records of processing (Art. 30), transfers (Arts. 44–49). Recital 26 (anonymous vs. identifiable) and Art. 4(5) (pseudonymisation) are central to Sections 3 and 4. |
| **EDPB Opinion 28/2024** on data protection aspects of processing personal data in AI models | Adopted 17 Dec 2024. Review pending (no external check performed 2026-12-23). [PDF (EN)](https://edpb.europa.eu/system/files/2024-12/edpb_opinion_202428_ai-models_en.pdf). | Covers (1) when an AI model can be considered anonymous: models trained on personal data cannot in all cases be considered anonymous (para. 34), with assessment criteria in paras. 35–58 and a summary in para. 43; (2) legitimate interest (Art. 6(1)(f)) in development and deployment: three-step test (para. 66), reasonable expectations (paras. 91–95), mitigating measures (paras. 96–107); (3) consequences of unlawful development for later deployment (Section 3.4, paras. 109 onward). Para. 17 states that the Opinion does **not** analyse Art. 9, Art. 22, Art. 25(1) or DPIAs, so it is not authority on those. It is **not** a source for technical claims about deleting individual records from model weights (see Section 4). |
| **EDPB Report of the work undertaken by the ChatGPT Taskforce** | Adopted 23 May 2024. Review pending (no external check performed 2026-12-23). [PDF (EN)](https://edpb.europa.eu/system/files/2024-05/edpb_20240523_report_chatgpt_taskforce_en.pdf). | "Preliminary views" arising from investigations into ChatGPT, not general EDPB guidance. Relevant points: technical impossibility cannot justify non-compliance, with reference to Art. 25(1) (para. 7); fairness and no transfer of risk to data subjects (paras. 23–25); accuracy of outputs, and that informing users about probabilistic output is not sufficient for the accuracy principle (paras. 29–31). |
| **EDPB Guidelines 4/2019 on Article 25** (data protection by design and by default) | Version 2.0, adopted 20 Oct 2020. Review pending (no external check performed 2026-12-23). [EDPB](https://edpb.europa.eu/our-work-tools/our-documents/guidelines/guidelines-42019-article-25-data-protection-design-and_en). | Interprets Art. 25(1) (design) and 25(2) (default; Section 2.2). Addressed to controllers; Recital 78 encourages producers of tools to take Art. 25 into account. |
| **WP29 / EDPB Guidelines on Automated individual decision-making and Profiling (WP251rev.01)** | Adopted 3 Oct 2017, last revised and adopted 6 Feb 2018, endorsed by the EDPB on 25 May 2018 (Endorsement 1/2018). Review pending (no external check performed 2026-12-23). [EDPB](https://edpb.europa.eu/our-work-tools/our-documents/guidelines/automated-decision-making-and-profiling_en). | Defines "solely automated" decisions and requires that human oversight be meaningful, not a token gesture (Part IV.A). |
| **CJEU, *SCHUFA Holding (Scoring)*, Case C-634/21** | Judgment of 7 Dec 2023, ECLI:EU:C:2023:957. Review pending (no external check performed 2026-12-23). [EUR-Lex notice](https://eur-lex.europa.eu/eli/C/2024/913/oj/eng). | Art. 22(1) has three cumulative conditions (para. 43). The Court read "decision" broadly (paras. 44–46) and held that where a score plays a determining role in a third party's decision, establishing the score is itself a decision (paras. 50, 73). It treats Art. 22(1) as a prohibition in principle (para. 52). |
| **EDPB Guidelines 01/2025 on Pseudonymisation** | Adopted 16 Jan 2025 (published 17 Jan 2025); public consultation closed in March 2025. Review pending (no external check performed 2026-12-23). [EDPB consultation page](https://www.edpb.europa.eu/our-work-tools/documents/public-consultations/2025/guidelines-012025-pseudonymisation_en). Check the EDPB site for any later final version. | Relevant to HMAC subject identifiers in audit logs (Section 4, layer 4). |
| **EDPB Guidelines 01/2022 on data subject rights: Right of access** | Version 2.0, adopted 28 Mar 2023 (cited in the ChatGPT Taskforce report, footnote 33). Review pending (no external check performed 2026-12-23). | The EDPB's interpretation of the scope of Art. 15. Consult it when deciding whether audit-log entries fall within an access response (Section 3, Art. 15). |
| **EDPB Support Pool of Experts: "AI Privacy Risks & Mitigations – Large Language Models (LLMs)"** | Published 10 Apr 2025. Review pending (no external check performed 2026-12-23). [EDPB](https://www.edpb.europa.eu/our-work-tools/our-documents/support-pool-experts-projects/ai-privacy-risks-mitigations-large_en). | Risk-management methodology and mitigations for LLM systems, with use cases that include a customer-query chatbot and an AI assistant for travel and schedule management. **Prepared by an external expert; the EDPB states it does not reflect the official EDPB position.** |
| **Hamburg Commissioner for Data Protection (HmbBfDI), Discussion Paper: Large Language Models and Personal Data** | 15 Jul 2024. Review pending (no external check performed 2026-12-23). | Argues that merely storing an LLM is not processing because no personal data is stored in it, and that access, erasure and rectification claims relate to the input and output of the AI system. Opinion 28/2024 later took a different approach for models trained on personal data (para. 34). Useful as a contrasting view; its focus on the system's inputs and outputs is consistent with AgenTrust's boundary-level controls. |
| **German Federal Data Protection Commissioner (BfDI), public consultation on personal data in AI models** | Review pending (no external check performed 2026-12-23). [BfDI](https://www.bfdi.bund.de/EN/BfDI/Konsultationsverfahren/KI-Modelle-pbD/KI-Modelle-pbD_node.html). Published after Opinion 28/2024; see the page for dates. | Treats the exercise of access, rectification and erasure (Arts. 15–17) against model-embedded data as an open problem. |

**Legislative monitoring.** The European Commission's Digital Omnibus package (19 Nov 2025) contains a proposal to amend the GDPR (COM(2025) 837, procedure 2025/0360(COD)), including on AI and legitimate interest. As of late November 2026, per secondary reports, it was still a proposal: the Council agreed its negotiating mandate on 21 Oct 2026 (Council document ST 14756/26) and the European Parliament had not adopted a position. Secondary sources describe the Council's AI text differently, so consult the primary document. Do not describe any proposed amendment as law. The separate Digital Omnibus on AI, Regulation (EU) 2026/1744, is reported to be in force since 27 Jul 2026 and to amend the AI Act, not the GDPR.

---

## 3. Core GDPR Articles for LLM Agents

### Article 5: Principles Relating to Processing of Personal Data

Article 5(1) sets six principles; Art. 5(2) adds controller accountability.

- **Art. 5(1)(a), lawfulness, fairness, transparency.** Logging what an agent did helps an organisation explain its processing afterwards, but logs cannot show that processing was lawful or fair. Fairness means data is not processed in a way that is unjustifiably detrimental, unlawfully discriminatory, unexpected or misleading (ChatGPT Taskforce report, para. 23; Opinion 28/2024, para. 63). Controllers may not transfer risk to data subjects, for example through terms and conditions (Taskforce report, paras. 23–24), and meeting transparency requirements is not in itself enough to show that data subjects reasonably expect a processing (Opinion 28/2024, para. 92).
- **Art. 5(1)(b), purpose limitation.** Data collected for one purpose may not be freely reused for unrelated agent tasks. Policies can bind an agent's role and declared purpose to an allow-listed tool set (for example `support_agent` / `customer_support` vs. `privacy_officer` / `subject_access`). The organisation, not AgenTrust, decides which purposes are valid.
- **Art. 5(1)(c), data minimisation.** Data must be adequate, relevant and limited to what is necessary. Filtering or redacting fields at the gateway reduces what enters the LLM context window. **Limit:** a masked value (for example `c***@example.com` or `***0103`) remains personal data under Recital 26 whenever it can still be linked to an individual. Masking is minimisation or pseudonymisation, not anonymisation. Art. 4(5) defines pseudonymisation as processing that prevents attribution to a person without additional information, which must be kept separately and protected.
- **Art. 5(1)(d), accuracy.** LLMs can generate plausible but false statements about real people. The ChatGPT Taskforce notes that outputs are likely to be taken as factually accurate, that the accuracy principle applies to output data (paras. 29–30), and that informing users about the probabilistic nature of outputs is not sufficient to comply with the accuracy principle (para. 31). Grounding responses in verified source records can reduce the risk, but governance of output accuracy is an application-level and organisational duty.
- **Art. 5(1)(e), storage limitation.** Personal data must not be kept longer than necessary. This is in tension with append-only audit logs (Section 4, layer 4).
- **Art. 5(1)(f) and Art. 5(2), integrity/confidentiality and accountability.** Appropriate technical measures must protect data against unauthorised access and tampering, and the controller must be able to demonstrate compliance. Signed, hash-chained logs with policy bundle hashes are verifiable runtime evidence, but accountability stays with the controller.

### Article 6 (and Article 9): Lawfulness of Processing

Every processing stage of an AI agent (ingesting knowledge bases, calling tools on user prompts, logging traces, fine-tuning) needs a lawful basis under **Art. 6(1)**: consent, contract, legal obligation, vital interests, public task or legitimate interests.

- **No technical substitute.** Neither a gateway nor a policy file can establish or validate a lawful basis.
- **Legitimate interests (Art. 6(1)(f)).** Per EDPB Opinion 28/2024, there is no hierarchy between lawful bases (para. 60), and legitimate interest is not an automatic choice. The controller must carefully assess and document three cumulative conditions (para. 66): a legitimate interest, necessity of the processing, and a balance against data subjects' interests, rights and reasonable expectations (paras. 67–95).
- **Safeguards are not automatically "mitigating measures".** Measures a controller must adopt anyway to comply with the GDPR, such as data minimisation, are not mitigating measures in the balancing test (Opinion 28/2024, paras. 97–98). Deployment-phase measures such as output filters, or measures that make it easier to exercise rights beyond what the law requires, may count as additional safeguards (para. 107). A gateway that only implements Art. 5(1)(c) should therefore not be presented as tipping the legitimate-interest balance.
- **Upstream unlawfulness.** Opinion 28/2024 (Section 3.4) distinguishes three scenarios: (1) the same controller deploys a model that retains unlawfully processed personal data, where the impact on lawfulness of deployment is assessed case by case (paras. 119–123); (2) another controller deploys such a model, where the deployer's accountability includes assessing whether the model was developed lawfully; and (3) the model was anonymised before deployment, where the GDPR would not apply to its subsequent operation if that can be demonstrated. Supervisory authorities may order corrective measures, including erasure of the dataset and, where necessary and proportionate, the model itself, taking retraining into account (para. 114).
- **Special category data (Art. 9).** Data revealing racial or ethnic origin, political opinions, religious or philosophical beliefs or trade union membership, genetic data, biometric data for uniquely identifying a person, data concerning health, and data concerning sex life or sexual orientation may not be processed (Art. 9(1)) unless an Art. 9(2) condition applies in addition to an Art. 6 basis. The demo models this with a `"health_note": "special_category"` field in `policy.json`. Blocking or redacting such a field supports technical protection but does not create an Art. 9(2) condition.
- **Third-party model providers.** If the agent sends prompts to a hosted model, the provider is typically a processor (Art. 28), and non-EU hosting can trigger Chapter V (Arts. 44–49). Redacting before the context window reduces what the provider receives; it does not remove these obligations for whatever data is still sent.

### Article 15: Right of Access (context for the demo)

Art. 15 entitles a data subject to confirmation of processing, a **copy** of their personal data, and supplementary information (purposes, recipients, retention, source and so on). A tool that compiles one person's data supports assembly of the copy only. Two points follow:

- Supplementary information, identity verification and the one-month deadline (Art. 12) are organisational.
- Audit-log entries that contain a subject's pseudonymous identifier may themselves be personal data about that subject (Recital 26). The controller must decide whether they fall within the access response; the EDPB's Guidelines 01/2022 on the right of access (Section 2) set out its interpretation of Art. 15's scope. Designing logs so they can be searched by pseudonym makes that decision possible.

### Article 17: Right to Erasure

Data subjects can request erasure without undue delay where an Art. 17(1) ground applies (for example, consent withdrawn, data no longer necessary, processing unlawful). Three further provisions shape how this works in agent systems:

- **Art. 17(2):** where the controller has made the personal data public and must erase it under Art. 17(1), it must take reasonable steps, taking account of available technology and cost, to inform controllers processing the data of the erasure request.
- **Art. 17(3):** paragraphs 1 and 2 do not apply to the extent processing is necessary for listed purposes, including compliance with a legal obligation or a task in the public interest (point (b)) and the establishment, exercise or defence of legal claims (point (e)). This may justify retaining some records, but the justification must be documented and cannot be assumed for audit logs in general.
- **Art. 19:** the controller must communicate erasure to each recipient to whom the data was disclosed, unless this is impossible or involves disproportionate effort, and must inform the data subject about those recipients on request.

Erasure behaves differently across the storage layers an agent touches. See **Section 4**.

### Article 22: Automated Individual Decision-Making, Including Profiling

Art. 22(1) gives individuals the right not to be subject to a decision based **solely** on automated processing, including profiling, that produces legal effects or similarly significantly affects them (for example loan denial, hiring screening, benefit eligibility).

- **Exceptions (Art. 22(2)):** necessary for a contract; authorised by Union or Member State law (which must itself lay down suitable safeguards); or based on explicit consent. For the contract and consent exceptions, Art. 22(3) requires safeguards including the right to obtain human intervention, to express a point of view and to contest the decision.
- **Special category data (Art. 22(4)):** decisions under Art. 22(2) may not be based on special categories of data (Art. 9(1)) unless Art. 9(2)(a) (explicit consent) or (g) (substantial public interest) applies and suitable safeguards are in place.
- **Scope after SCHUFA (C-634/21):** Art. 22(1) requires (1) a "decision", (2) based solely on automated processing, including profiling, (3) with legal or similarly significant effects (para. 43). The Court read "decision" broadly (paras. 44–46) and held that where a score plays a determining role in a third party's decision, establishing the score is itself the decision (paras. 50, 73). It also treats Art. 22(1) as a prohibition in principle (para. 52). For agents, an automated output that others rely on heavily may therefore itself be a "decision", even when another party takes the final action.
- **Meaningful human involvement (WP251rev.01, Part IV.A):** the reviewer must have the authority and competence to change the decision. A token sign-off does not count.
- **Whether a workflow crosses the "legal or similarly significant effect" threshold is a legal determination for the controller.**

**What AgenTrust evidence does and does not show.** Approval records (for example a `privacy_officer` role plus a non-empty `approved_by` identity) are evidence that a sensitive tool call was gated on a named human. In the GDPR demo this gate protects the **Art. 15 access report**. Releasing a subject's own data to them is not an automated decision about that subject, so **this gate is not Art. 22 evidence.** It is access control and accountability evidence (Arts. 5(1)(f), 5(2), 25, 32).

AgenTrust approval records would be relevant to Art. 22 only in a workflow where an agent produces or contributes to a decision about a person (for example a credit or screening recommendation) and a human reviewer must approve it. The demo does not model such a workflow, so Art. 22 coverage is not demonstrated by it.

### Article 25: Data Protection by Design and by Default

- **Art. 25(1) (by design):** the controller must implement appropriate technical and organisational measures, such as pseudonymisation, designed to implement data protection principles effectively, **taking into account the state of the art, the cost of implementation, the nature, scope, context and purposes of processing, and the risks to individuals**.
- **Art. 25(2) (by default):** only personal data necessary for each specific purpose is processed, covering the amount collected, the extent of processing, the period of storage and accessibility.
- **Who is bound:** Art. 25 binds controllers, and the EDPB's Guidelines 4/2019 are addressed to them. Recital 78 only encourages producers of tools to take it into account. AgenTrust can help a controller implement Art. 25 but cannot discharge it.

Per EDPB Guidelines 4/2019 (Section 2.2), defaults must be set so that only data necessary for each specific purpose is processed, without the data subject having to act. Enforcing this at the gateway, rather than through prompt instructions, is an AgenTrust design practice. Relevant measures:

- **Default-deny field and tool access:** deny unlisted and unknown fields unless a policy rule permits them (`"default": "deny"`).
- **Least-privilege role and purpose scoping:** separate operational lookups from privileged workflows such as access requests.
- **Fail-closed audit verification:** reject tampered or incomplete audit chains rather than continue silently. This is an AgenTrust design practice supporting integrity (Art. 5(1)(f), Art. 32). It is **not** a requirement stated in Art. 25.

### Article 30: Records of Processing Activities (RoPA)

Article 30 requires controllers (Art. 30(1)) and, where applicable, processors (Art. 30(2)) to maintain written Records of Processing Activities (RoPA), including controller/DPO contact details, purposes of processing, categories of data subjects and personal data, recipients, international transfer safeguards, envisaged erasure time limits, and a general description of technical and organisational security measures.

- **How AgenTrust logging and policy artifacts help:** Declarative policy bundles (such as `policy.json` in `demos/gdpr/`, which binds roles, declared purposes, tool allow-lists and field classifications) and structured, hash-chained audit logs (`TRACE` / `out/audit.jsonl`) can supply **supporting technical evidence inputs** for parts of a RoPA—specifically documenting which agent purposes, tools, field categories and boundary security measures were configured and exercised at runtime.
- **No substitute for a controller-maintained Art. 30 register:** Technical runtime logs do **not** replace a controller's Art. 30 register. Audit traces cannot capture legal controller/DPO identities, third-country transfer mechanisms (Arts. 44–49), retention schedules, or processing occurring outside the monitored gateway (such as model training, backups or third-party vendor logs). Maintaining and updating the authoritative RoPA remains a controller obligation (and processor obligation under Art. 30(2)).

---

## 4. Erasure Boundary: Context/Caches, Stores and Vector DBs, Model Weights, Audit Logs, Backups, Providers

Distinguish **mutable external memory** from **frozen model weights**, **append-only audit logs** and **copies held elsewhere**.

```mermaid
flowchart LR
    U["User Prompt / Subject Request"] --> C["1. Session Context & Prompt Cache\n(Ephemeral; TTL / session purge)"]
    C --> A["2. LLM Agent & Model Weights\n(Parameters can absorb training PII;\nno trivial Art. 17 row delete)"]
    A <-->|Tool Calls & Responses| G["AgenTrust Boundary / cMCP Gateway\n(Default-Deny, Cedar/Policy, Redact/Mask)"]
    G <--> D["3. Operational DB, Agent Memory & Vector DB (RAG)\n(Mutable; Art. 17 delete & re-index)"]
    G --> L["4. TRACE / Hash-Chained Audit Log\n(Append-only; keyed pseudonyms &\nfield names only, zero raw PII)"]
    D -.-> B["5. Backups & Replicas"]
    A -.-> P["6. Third-party LLM provider logs/retention"]
```

| Storage layer | Where personal data lives | Can Art. 17 erasure work directly? | Technical and organisational approach |
|---|---|---|---|
| **1. Session context, KV caches, prompt logs** | In-context history, KV inference caches, short-lived gateway buffers. | **Yes, via expiry or purge.** | Short TTLs; avoid persistent prompt logging of raw PII; purge session caches on a deletion request. |
| **2. Operational databases, agent long-term memory, vector stores (RAG)** | Customer tables, memory entries, RAG chunks, embeddings, metadata. | **Yes, in principle (mutable store).** | Tag records, memory entries and embeddings with subject identifiers or tenant namespaces so a deletion workflow can remove records and associated chunks. **Caveats:** (a) many vector indexes "tombstone" deleted entries and only physically remove them on compaction or rebuild, so confirm deletion semantics for the chosen store; (b) embeddings derived from personal data should be treated as personal data, because embedding inversion can sometimes recover content. Application or storage-layer capability, not an AgenTrust feature and not implemented in `demos/gdpr/`. |
| **3. Pre-trained or fine-tuned model weights** | Parameters that encode patterns and, in some cases, memorised personal data. | **No trivial row deletion.** | The technical point that removing a record from a training set does not remove its influence from already-trained weights is **technical analysis, not an EDPB holding.** Opinion 28/2024 holds that models trained on personal data cannot in all cases be considered anonymous (para. 34), so a claim of anonymity needs case-by-case evidence. Controllers should keep personal data out of fine-tuning sets in the first place, assess extraction/regurgitation risk (Recital 26), and consider retraining, unlearning or output-level suppression when claims arise. The Opinion lists as possible mitigating measures allowing erasure even where Art. 17(1) grounds do not apply, accepting claims of regurgitation or memorisation, and post-training techniques to remove or suppress personal data (paras. 102(c)–(d), 107(b)), and it notes that supervisory authorities may order erasure of a dataset and, where necessary and proportionate, the model itself (para. 114). The ChatGPT Taskforce adds that technical impossibility cannot justify non-compliance (para. 7). Supervisory authorities are still consulting on how data subject rights apply to model-embedded data (BfDI consultation), and the Hamburg DPA has argued that LLMs do not store personal data, with rights relating to the AI system's input and output (Section 2). |
| **4. Tamper-evident audit logs (`TRACE`, `audit.jsonl`)** | Records proving which tools, policies and approvals ran. | **Structural conflict if raw PII is logged.** | Deleting or editing a record breaks the SHA-256 hash chain and the integrity evidence (Art. 5(1)(f)). Logs should therefore hold **no raw PII values**: only keyed pseudonyms (for example HMAC subject IDs) and field names. **Pseudonyms are still personal data while the key exists** (Art. 4(5), Recital 26; see EDPB Guidelines 01/2025), and Art. 4(5) expects the additional information, here the HMAC key, to be kept separately and protected. **Destroying the key does not automatically make logs anonymous:** field names, timestamps and access patterns may still single someone out, so anonymity must be assessed rather than assumed (Recital 26). Controllers need retention limits and key-management policies (Art. 5(1)(e)), and where they retain records despite an erasure request they need a documented basis such as Art. 17(3)(b) or (e). Access responses may need to consider log entries about the subject (Section 3, Art. 15). |
| **5. Backups and replicas** | Copies of layer 2 data and sometimes logs. | **Only on the backup cycle.** | Organisational: document how long backups persist, how deleted data is prevented from being restored into live systems, and how it is re-deleted if restored. Outside AgenTrust. |
| **6. Third-party LLM provider** | Prompts and outputs retained or logged by a hosted model provider. | **Depends on provider terms.** | Processor arrangements (Art. 28), retention and zero-retention options, and transfer mechanisms (Arts. 44–49) are contractual and organisational. Gateway redaction reduces, but does not eliminate, what the provider receives. |

---

## 5. AgenTrust Architecture vs. `demos/gdpr/` Scope

*Note: Exact published version numbers for `agentrust-trace` / `TRACE`, `agent-manifest`, `cMCP`, `cA2A` and `agentrust-telemetry` are **pending maintainer confirmation**.*

| Component | Published AgenTrust specification (`agentrust-io.com`; versions pending maintainer confirmation) | `demos/gdpr/` implementation (verified in repo) | Scope boundary |
|---|---|---|---|
| **Boundary gateway (`cMCP`)** | Confidential MCP proxy running in Trusted Execution Environments (TEEs) with Cedar policies and DLP egress controls. | Local Python `Gateway` reading `policy.json` with `"default": "deny"`, role/purpose checks, field `allow`/`redact`/`deny` and `unknown_field_N` handling. | A local Python simulation of cMCP and Cedar-style controls, not a live TEE or full Cedar engine. |
| **Verifiable audit (`TRACE`)** | Signed records anchored to transparency logs (for example SCITT). | `audit_log.py` writes SHA-256 hash-chained `out/audit.jsonl`, signed with a demo HMAC key, storing keyed subject/approver pseudonyms and field names. | `verify.py` demonstrates tamper detection (edited decision, deleted record) and checks that no raw customer values appear in the log. |
| **Agent Manifest and delegation (`cA2A`)** | Hardware-anchored manifest and attenuated delegation chains. | Fixed `agent_id` and `policy_bundle_hash` (SHA-256 of `policy.json`). | `cA2A` multi-agent delegation is outside the single-agent demo. |
| **Human approval and Art. 15 access** | Approval-lifecycle records in manifests/TRACE. | `access_request.py` requires the `privacy_officer` role and a non-empty `--approved-by`, logs a `human_approval` record, and outputs `out/access_report_<pseudonym>.json`/`.md` with `TO BE COMPLETED BY THE CONTROLLER` placeholders. | Supports **assembly of the data copy** only. Supplementary information and identity verification are organisational. **This approval gate is not Art. 22 evidence** (Section 3, Art. 22). |
| **Erasure (Art. 17)** | Not a specified AgenTrust capability. | Not implemented in `demos/gdpr/`. The demo focuses on gateway PII masking/denial, tamper-evident pseudonymized logs, and Art. 15 access-request assembly. | `demos/gdpr/README.md` and `verify.py` document Art. 17 erasure vs. immutable logs as an open limitation; any erasure workflow is application-level outside AgenTrust. |
| **Telemetry and data-flow egress** | Backend-neutral `agentrust-telemetry` for runtime signals and egress tracking. | Not implemented. | Cross-border routing and egress tracking (Arts. 44–49) are outside the demo. |

---

## 6. Technical vs. Organisational Responsibility Boundary

**Technical guardrails (AgenTrust, as shown in the demo):**
- Default-deny policy enforcement and field redaction/minimisation at the agent-tool boundary (Arts. 5(1)(b), 5(1)(c), 9, 25).
- Tamper-evident, pseudonymised, hash-chained audit logging (Arts. 5(1)(f), 5(2)).
- Human-approval gating of the access-report workflow, as accountability and access-control evidence (Arts. 5(2), 25, 32), **not** as Art. 22 evidence.
- Structured assembly of a data copy for access requests (Art. 15, copy only).

**Organisational and storage-layer obligations (deploying controller):**
- Lawful basis and legitimate-interest assessments (Art. 6); Art. 9(2) conditions.
- Identity verification, statutory deadlines and supplementary information (Arts. 12–15).
- Rectification and end-to-end erasure across databases, vector indexes, backups and providers (Arts. 16–19), including the Art. 17(3) analysis.
- Whether any workflow is an Art. 22 decision, and the safeguards that follow.
- Processor contracts and international transfers (Art. 28, Arts. 44–49).
- Audit-log retention limits and pseudonym key management (Art. 5(1)(e)).
- Controller- and processor-maintained Records of Processing Activities (Art. 30).
- DPIAs (Art. 35) and Data Protection Officer governance (Arts. 37–39).