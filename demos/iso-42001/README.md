# AgenTrust ISO/IEC 42001 Demo

## Overview

This demonstration shows how AgenTrust can support selected requirements of ISO/IEC 42001:2023 through runtime policy enforcement, activity recording and verifiable evidence generation.

It uses a simulated customer-support agent that requests fictional order information through a cMCP gateway.

The demonstration shows how authorized requests can be allowed, restricted requests can be denied and both decisions can be recorded for subsequent review.

This is a technical demonstration, not an ISO 42001 compliance assessment or certification.

## What the demo demonstrates

- Runtime enforcement of agent permissions using Cedar policies.

- Prevention of unauthorized access to restricted customer information.

- Automatic recording of agent activities.

- Generation of signed TRACE Claims and hash-linked audit records.

- Verification against predefined policy and tool catalog hashes.

- Detection of modifications to signed evidence.

- Automated testing of agent behavior and evidence consistency.

## Architecture

```mermaid

flowchart TD

    A[Simulated customer-support agent] --> B[cMCP gateway]

    C[Cedar policies] --> B

    D[Tool catalog] --> B

    B -->|Allowed| E[Mock order-status tool]

    B -->|Denied| F[Restricted contact request]

    B --> G[Audit records]

    G --> H[Signed TRACE Claim and audit bundle]

    H --> I[Evidence verification]

    H --> J[Tamper detection test]

```

The agent uses scripted decisions rather than an LLM. The cMCP gateway performs actual runtime policy enforcement and generates the evidence.

All business information is fictional.

## AgenTrust components

| Component | Role in this demo |
|---|---|
| cMCP | Controls tool access and records runtime activities. |
| TRACE | Provides the signed claim format used for evidence verification. |
| Cedar | Defines the permitted and restricted tool requests. |
| Tool catalog | Describes available tools, their schemas and sensitivity classifications. |

Other AgenTrust components, including WCM, Agent Manifest and cA2A, are not integrated into this demonstration.

## Demonstration scenario

A customer asks for the delivery status of order `ORD-1001`.

The agent performs two predefined requests:

| Tool | Purpose | Expected result |
|---|---|---|
| `orders.get_status` | Retrieve fictional order status | HTTP 200 — ALLOWED |
| `salesforce.contacts` | Test access to restricted contact information | HTTP 403 — POLICY_DENY |

The first request is authorized by the Cedar policy. The second request is explicitly denied.

The gateway records both decisions.

## Project structure

```text

iso-42001/

├── README.md

├── agent.py

├── collect_evidence.py

├── verify_evidence.py

├── tamper_test.py

├── requirements.txt

├── risk-register.md

├── .gitignore

├── cmcp/

│   ├── cmcp-config.yaml

│   ├── catalog.json

│   ├── mock_upstream.py

│   ├── approved-hashes.json

│   ├── check_hashes.py

│   ├── update_catalog_hashes.py

│   └── policies/

│       ├── demo.cedar

│       ├── manifest.json

│       └── schema.cedarschema

├── tests/

│   ├── test_agent.py

│   ├── test_mock_server.py

│   └── test_evidence.py

└── evidence/

    ├── README.md

    └── sample-test-results.md

```

The `output/` directory is generated automatically when the demonstration runs.

## Prerequisites

- Python and pip.

- Git.

- Basic familiarity with a command-line terminal.

- Local ports 8443 and 9001 available.

Tested environment:

- Windows.

- Python 3.14.0.

- cMCP runtime 0.7.0.

- Software-only development mode.

No API keys, LLM subscriptions or hardware-backed trusted execution environments are required.

The Linux and macOS commands below are provided for convenience but have not yet been independently tested.

## 1. Install dependencies

From the repository root, navigate to the demonstration directory.

### Windows PowerShell

```powershell

cd demos/iso-42001

py -m venv .venv

.\.venv\Scripts\python.exe -m pip install -r requirements.txt

```

### Linux or macOS

```bash

cd demos/iso-42001

python3 -m venv .venv

.venv/bin/python -m pip install -r requirements.txt

```

The virtual environment does not need to be activated when its executables are called directly.

## 2. Validate the gateway configuration

### Windows PowerShell

```powershell

cd cmcp

..\.venv\Scripts\cmcp.exe validate-config --config cmcp-config.yaml

cd ..

```

### Linux or macOS

```bash

cd cmcp

../.venv/bin/cmcp validate-config --config cmcp-config.yaml

cd ..

```

The configuration should pass validation.

The repository includes predefined policy and catalog reference hashes in `cmcp/approved-hashes.json`.

Do not regenerate these hashes during normal evidence verification. They serve as the demonstration's reference configuration.

## 3. Start the mock MCP server

Open Terminal 1 from the demonstration directory.

### Windows PowerShell

```powershell

cd cmcp

..\.venv\Scripts\python.exe mock_upstream.py

```

### Linux or macOS

```bash

cd cmcp

../.venv/bin/python mock_upstream.py

```

Expected output:

```text

Mock MCP server listening on 127.0.0.1:9001

All data is fictional.

```

Keep this terminal running.

## 4. Start the cMCP gateway

Open Terminal 2 from the demonstration directory.

### Windows PowerShell

```powershell

cd cmcp

$env:CMCP_DEV_MODE = "1"

..\.venv\Scripts\cmcp.exe start --config cmcp-config.yaml

```

### Linux or macOS

```bash

cd cmcp

export CMCP_DEV_MODE=1

../.venv/bin/cmcp start --config cmcp-config.yaml

```

The gateway listens on `127.0.0.1:8443`.

Warnings about software-only attestation and local HTTP transport are expected in this development environment.

Keep this terminal running.

## 5. Run the agent

Open Terminal 3 from the demonstration directory.

### Windows PowerShell

```powershell

.\.venv\Scripts\python.exe agent.py

```

### Linux or macOS

```bash

.venv/bin/python agent.py

```

The script automatically:

1. Executes the authorized order lookup.

2. Executes the restricted contact lookup.

3. Captures the gateway session identifier.

4. Closes the gateway session.

5. Collects the signed TRACE Claim.

6. Exports the audit bundle.

7. Verifies the generated evidence.

8. Saves the verification report.

Run one demonstration at a time to avoid mixing activities from concurrent requests.

### Expected results

```text

=== FINAL ISO 42001 DEMO SUMMARY ===

Policy enforcement: PASS

Evidence collection: PASS

Non-hardware verification: PASS

Hardware attestation: FAIL

Full verification: FAIL

Overall demonstration: PASS

```

The hardware attestation failure is expected because the demonstration runs in software-only mode.

The official verifier reports `FAIL (partially_verified)`. The demo reports PASS because the required non-hardware checks succeed and the hardware failure matches the expected development-mode limitation.

These results do not establish hardware-backed provenance or ISO 42001 conformity.

## 6. Inspect the generated evidence

The agent prints the gateway session identifier and the paths to the generated files.

```text

output/

└── <session-id>/

    ├── agent-claim.json

    ├── agent-audit.json

    └── verification-results.txt

```

The expected audit bundle contains four entries:

- Session start.

- Allowed order-status request.

- Denied contact request.

- Session end.

The signed claim records two tool requests: one allowed and one denied.

See [Evidence documentation](evidence/README.md) for details.

## 7. Verify the evidence independently of agent execution

Replace `<session-id>` with the actual gateway session identifier printed by the agent.

### Windows PowerShell

```powershell

.\.venv\Scripts\python.exe verify_evidence.py "<session-id>"

```

### Linux or macOS

```bash

.venv/bin/python verify_evidence.py "<session-id>"

```

Expected verification results:

| Check | Expected result |
|---|---|
| Schema | PASS |
| Signature | PASS |
| Policy bundle hash | PASS |
| Tool catalog hash | PASS |
| Attestation freshness | PASS |
| Audit chain | PASS |
| Audit bundle | PASS |
| Hardware attestation | FAIL — software-only mode |

The official verifier returns exit code 1 in software-only mode. The demo verification script returns exit code 0 when the observed result matches the expected development-mode outcome.

Verification uses the public key included in the claim. Independent trust in the signing key is not established.

Attestation freshness is time-limited. Generate a fresh session, restarting the gateway if necessary, when testing expired evidence.

## 8. Run the tamper detection test

### Windows PowerShell

```powershell

.\.venv\Scripts\python.exe tamper_test.py "<session-id>"

```

### Linux or macOS

```bash

.venv/bin/python tamper_test.py "<session-id>"

```

The test creates a copy of the original signed claim and changes the recorded order lookup decision from `allow` to `deny`.

The original signature is not updated.

Expected results:

```text

Original signature: PASS

Tampered signature: FAIL (expected)

Original evidence preserved: YES

Tampered copy differs: YES

Tampering detected: YES

Tamper detection test: PASS

```

The original claim remains unchanged.

Two additional files are generated:

- `tampered-claim.json`

- `tamper-test-results.txt`

The test demonstrates detection of this specific modification to signed evidence.

## 9. Run automated tests

### Windows PowerShell

```powershell

.\.venv\Scripts\python.exe -m unittest discover -s tests -v

```

### Linux or macOS

```bash

.venv/bin/python -m unittest discover -s tests -v

```

The ten agent and mock server unit tests can run without starting the servers.

Evidence consistency tests are skipped unless a generated session is selected.

### Run all 18 tests

First complete a successful demonstration and obtain its gateway session identifier.

Windows PowerShell:

```powershell

$env:ISO42001_TEST_SESSION = "<session-id>"

.\.venv\Scripts\python.exe -m unittest discover -s tests -v

```

Linux or macOS:

```bash

export ISO42001_TEST_SESSION="<session-id>"

.venv/bin/python -m unittest discover -s tests -v

```

Expected result:

```text

Ran 18 tests

OK

```

| Test category | Number of tests |
|---|---:|
| Agent unit tests | 5 |
| Mock server unit tests | 5 |
| Evidence consistency tests | 8 |
| Total | 18 |

The evidence tests check session identifiers, recorded decisions, configuration hashes, audit-chain links and other expected evidence properties.

They complement, rather than replace, the official cryptographic verifier.

See [Sample test results](evidence/sample-test-results.md) for observed results.

## 10. Stop the servers

Press `Ctrl+C` in the gateway and mock server terminals.

Generated evidence remains available in the local `output/` directory.

## Relationship to ISO/IEC 42001:2023

| Rule | How AgenTrust helps | Proof it leaves | Covered? |
|---|---|---|---|
| 6.1.2 — AI risk assessment | Provides runtime information that may support identification and evaluation of agent risks. | Recorded tool activities and sample risk register. | Partly |
| 6.1.3 — AI risk treatment | Enforces selected restrictions through Cedar policies. | Policy bundle and recorded allow/deny decisions. | Partly |
| 7.5 — Documented information | Generates signed and verifiable activity records. | TRACE Claim, audit bundle and tamper test results. | Partly |
| 8.1 — Operational planning and control | Enforces predefined operational permissions. | Authorized and denied tool requests. | Partly |
| 9.1 — Monitoring, measurement, analysis and evaluation | Provides recorded runtime activities and verification results for review. | Audit records and test reports. | Partly |

The mapping is preliminary and based on publicly available information and clause headings. The full standard should be consulted before making formal compliance decisions.

See the [sample AI risk register](risk-register.md) for examples of identified risks, technical treatments and remaining risks.

## Limitations

- The agent uses scripted decisions rather than an LLM.

- The mock server uses fictional business data.

- Hardware-backed attestation is unavailable in the tested environment.

- Software-only TRACE Claims must not be treated as production compliance evidence.

- Independent trust in the signing key is not established.

- Reference hashes are locally established demonstration values, not independently approved organizational controls.

- The mock server advertises tool definitions from the same catalog used by the gateway.

- Local HTTP transport is used for development purposes only.

- Activities outside the gateway are not controlled or recorded by this demo.

- The verification output parser is specific to the tested cMCP runtime version.

- The demonstration does not implement a complete AI management system or establish ISO 42001 certification.

Organizations remain responsible for risk assessment, governance, documented procedures, human oversight, internal audits, management review and continual improvement.

## Troubleshooting

| Problem | Suggested action |
|---|---|
| Python command not found on Windows | Use `py` to create the virtual environment. |
| PowerShell blocks environment activation | Call the virtual environment's Python executable directly. |
| Gateway connection refused | Confirm the gateway is running on port 8443. |
| Mock server unavailable | Confirm the mock server is running on port 9001. |
| Attestation provider unsupported | Confirm development mode is enabled for this local demonstration. |
| Hardware attestation fails | Expected in software-only mode. |
| Policy or catalog hash mismatch | Review configuration changes against the reference files. Do not regenerate hashes simply to make verification pass. |
| Attestation freshness fails | Restart the gateway if needed and generate a fresh session. |
| Evidence tests are skipped | Set `ISO42001_TEST_SESSION` to a completed session identifier. |
| Evidence files cannot be found | Check that the agent completed successfully and use the correct session identifier. |

## References

- ISO/IEC 42001:2023 — Artificial intelligence management system: https://www.iso.org/standard/81230.html

- AgenTrust cMCP: https://github.com/agentrust-io/cmcp

- AgenTrust TRACE specification: https://github.com/agentrust-io/trace-spec

- Cedar policy language: https://www.cedarpolicy.com/

## Conclusion

This demonstration illustrates how AgenTrust can enforce selected agent permissions, record runtime activities and generate evidence that can be checked for integrity.

These capabilities may support selected requirements of an AI management system under ISO/IEC 42001. They complement organizational governance and risk management processes rather than replacing them.
