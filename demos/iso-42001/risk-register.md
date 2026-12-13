# Sample AI Risk Register

## Purpose

This risk register illustrates how AgenTrust can support AI risk assessment and risk treatment in the context of ISO/IEC 42001:2023.

It uses a simulated customer-support agent that retrieves fictional order information through a cMCP gateway.

The register is illustrative and does not represent a complete organizational risk assessment.

## System scope

- **System:** Simulated customer-support agent.

- **Intended purpose:** Retrieve fictional customer order status.

- **Authorized tool:** `orders.get_status`.

- **Restricted tool:** `salesforce.contacts`.

- **Runtime control:** cMCP gateway with Cedar policies.

- **Evidence:** Signed TRACE Claims and hash-linked audit records.

- **Environment:** Local, software-only development mode.

## Risk register

| ID | Identified risk | Potential impact | Risk treatment | Evidence | Remaining risk |
|---|---|---|---|---|---|
| R-01 | Unauthorized access to customer contacts | Exposure of personal information | Explicit Cedar deny policy | HTTP 403 response and recorded deny decision | Requests outside the gateway are not controlled |
| R-02 | Excessive agent permissions | Unauthorized business operations | Least-privilege policy and default denial | Policy bundle and policy hash verification | Incorrectly configured policies may permit unintended actions |
| R-03 | Missing activity records | Reduced accountability and auditability | Automatic session logging and evidence export | Audit bundle and signed TRACE Claim | Activities outside the gateway are not recorded |
| R-04 | Modification of recorded evidence | Misleading or unreliable audit information | Digital signatures and hash-linked audit records | Original and tampered claim verification results | Independent trust in the signing key is not established |
| R-05 | Unexpected policy or catalog configuration | Operation under unintended controls | Verification against predefined reference hashes | Policy and catalog hash checks | Reference values require independent approval and protection |
| R-06 | Untrusted execution environment | Uncertain runtime provenance | Attestation verification | Hardware attestation result | Hardware-backed attestation is unavailable in this demo |
| R-07 | Gateway or evidence collection failure | Interrupted operations or incomplete evidence | Basic exception handling and explicit failure reporting | Connection failure unit test and program exit status | Recovery and evidence preservation after interruption are not fully implemented |

## Relationship to ISO/IEC 42001

This example supports discussion of the following clauses:

- **6.1.2 — AI risk assessment:** Identifying risks associated with agent activities.

- **6.1.3 — AI risk treatment:** Implementing technical controls to address selected risks.

- **7.5 — Documented information:** Generating and checking recorded evidence.

- **8.1 — Operational planning and control:** Enforcing defined operational restrictions.

- **9.1 — Monitoring, measurement, analysis and evaluation:** Reviewing recorded activities and test results.

AgenTrust provides technical mechanisms that may support these requirements. It does not independently establish conformity with them.

## Organizational responsibilities

An organization must still define risk assessment criteria, evaluate likelihood and impact, assign risk owners, approve controls, assess residual risks and review the effectiveness of risk treatments.

These activities are outside the scope of this demonstration.

## Source

ISO/IEC 42001:2023 — Artificial intelligence management system.

https://www.iso.org/standard/81230.html

The mapping is preliminary and based on publicly available information and clause headings. It should be reviewed against the full standard before use in a formal compliance assessment.
