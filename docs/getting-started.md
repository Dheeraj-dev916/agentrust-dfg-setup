# Getting started with AgenTrust: your first local cMCP workflow

**Author:** Lasya Venna  
**Status:** First draft for technical and usability review  
**Draft date:** December 22, 2026  
**Audience:** Developers familiar with basic Python, pip, and terminal commands  
**Target:** Complete the walkthrough within 30 minutes after prerequisites are installed. This timing assumption needs team confirmation and user testing.

## What you will do

Run the AgenTrust `startup-tpm` example locally, call its echo tool, save a signed TRACE record, and see how verification responds when the record changes.

AgenTrust contains several projects. This tutorial uses **cMCP**, the runtime between the example agent and its tool, and **TRACE**, the signed record describing the session. You do not need to install every AgenTrust component to follow this path.

The example has three processes:

| Terminal | Process | Purpose |
|---|---|---|
| 1 | Mock MCP server | Provides `test.echo`, which repeats a message. |
| 2 | cMCP runtime | Handles the agent's tool call and produces session evidence. |
| 3 | Example agent and verification commands | Calls the tool, retrieves the record, and checks it. |

This is a local, software-only development example. It does not call an LLM. The name includes TPM, meaning Trusted Platform Module, but this walkthrough does not require one. A software signature does not establish hardware-backed execution or regulatory compliance. The tested record used advisory mode, so this walkthrough also does not demonstrate blocking a prohibited action.

## Before you start

You need Python 3.11 or newer, Git, an internet connection, and a terminal with three tabs or windows. Ports 8080 and 8443 must be available.

The commands below target a Bash-compatible shell on Linux or macOS. Linux is the preferred target for this guide, but this draft's complete workflow has only been confirmed through the author's macOS run. Native Windows instructions are outside this draft's tested scope.

Check your tools:

```bash
python3 --version
git --version
```

**Checkpoint:** Both commands print a version. If either command is missing, install that prerequisite before continuing. Do not run the walkthrough with Python older than 3.11.

### Version baseline

The author successfully used Python **3.13.12**, **cmcp-runtime 0.7.1**, and **httpx 0.28.1** on macOS in November 2026. These package versions are pinned below to match that run. They are a historical tested baseline, not a claim about the latest or recommended production release.

The repository commit from that run was not recorded. Record the revision you download below; the guide needs a fresh clean-clone test and an approved repository revision before publication. The current source could not be rechecked during preparation of this draft.

## 1. Download the example and install its packages

In **Terminal 1**, choose a working directory, then run:

```bash
git clone https://github.com/agentrust-io/integrations.git
cd integrations/examples/startup-tpm
python3 -m venv .venv
source .venv/bin/activate
python -m pip install cmcp-runtime==0.7.1 httpx==0.28.1
cmcp --version
```

If a directory named `integrations` already exists, use a separate working directory for this clean test rather than overwriting it.

Expected version output:

```text
cmcp, version 0.7.1
```

The virtual environment keeps the tutorial's packages separate from other Python projects. Activate it in every new terminal used for this example. `httpx` is included explicitly because the example agent uses it.

Record your setup:

```bash
pwd
git rev-parse HEAD > quickstart-revision.txt
python --version
python -m pip freeze > quickstart-packages.txt
python -m pip check
```

Keep the path printed by `pwd`: it is your **quickstart directory**, ending in `integrations/examples/startup-tpm`. The revision and package files help a reviewer reproduce your setup. Pinning two top-level packages does not lock every dependency.

**Checkpoint:** cMCP prints the expected version, and `pip check` reports no broken requirements. If installation fails, keep the error and stop before starting the servers.

## 2. Start the mock tool server

In **Terminal 1**, from the quickstart directory with `.venv` active:

```bash
python server/mock_mcp_server.py
```

Leave this process running. This terminal will not return to its normal prompt until you stop the server. Its startup wording can vary; the next tool-call checkpoint confirms that the full connection works.

## 3. Start cMCP in development mode

Open **Terminal 2**. Replace `/absolute/path/to/startup-tpm` below with the full quickstart directory printed in Step 1:

```bash
cd /absolute/path/to/startup-tpm
source .venv/bin/activate
CMCP_DEV_MODE=1 cmcp start --config cmcp-config.yaml
```

Run this from inside the quickstart directory because the configuration uses relative paths to the policy and tool catalog.

Expected startup includes:

```text
cMCP Runtime starting: TEE: software-only, listen: 127.0.0.1:8443
```

It should then report that Uvicorn is running at `http://127.0.0.1:8443`. Leave it running.

### Understand the development warnings

These appeared in the author's successful local run:

| Warning | Meaning for this walkthrough |
|---|---|
| No hardware TEE detected | The record is software-only. There is no hardware-backed execution assurance. |
| SPIFFE SVID not available | The demo is not using an identity issued by a SPIRE agent. |
| `CMCP_NRAS_API_KEY` is not set | External hardware appraisal is skipped. No key is needed for this local path. |
| `TLS_PIN_UNENFORCED` for the upstream | The mock tool server uses local HTTP, so HTTPS certificate fingerprint pinning is unavailable. |

These messages describe the demo's limitations. A traceback or a process that exits before startup completes is a separate problem; use the troubleshooting table below.

## 4. Call the echo tool

Open **Terminal 3**, navigate to the same quickstart directory, and activate the environment:

```bash
cd /absolute/path/to/startup-tpm
source .venv/bin/activate
python agent/echo_agent.py
```

Look for:

```text
decision: allow
echoed:   hello from cMCP
```

The script then closes its session and prints a signed TRACE record. Session identifiers, timestamps, hashes, and signatures will differ on each run.

**Checkpoint:** You see the echo response and a JSON record containing `trace`, `gateway`, and `signature`. If you see `UPSTREAM_UNAVAILABLE`, check Terminal 1 before continuing.

## 5. Save a fresh record

Stay in **Terminal 3**. Run the example again, capturing its text output:

```bash
python agent/echo_agent.py > demo-output.txt
```

This creates a new session. Because the output contains explanatory text as well as JSON, extract the record rather than renaming the whole output file:

```bash
python - <<'PY'
import json
from pathlib import Path

text = Path("demo-output.txt").read_text()
start = text.index("\n{") + 1
record, _ = json.JSONDecoder().raw_decode(text[start:])
Path("claim.json").write_text(json.dumps(record, indent=2))
print("Saved claim.json")
PY
```

**Checkpoint:** The command prints `Saved claim.json`. This extraction matches the output format from the author's tested version. If it fails, inspect `demo-output.txt`; the agent may have failed or its output format may have changed.

Useful fields to inspect:

| Field | What to look for |
|---|---|
| `trace.runtime.platform` | `software-only` for this path. |
| `trace.policy.enforcement_mode` | `advisory` in the author's run. |
| `gateway.session_id` | Identifies this session. |
| `gateway.call_summary` | Summarizes calls and outcomes. |
| `signature` | Used by the verifier to detect changes to signed content. |

## 6. Verify the original record

In **Terminal 3**:

```bash
cmcp verify claim.json
```

In the author's run, schema, signature, freshness, and audit-chain checks passed. Hardware attestation failed because the runtime was software-only. The overall result was:

```text
[cmcp verify] RESULT: FAIL (partially_verified)
```

For this local tutorial, inspect the individual results rather than treating that summary as an installation failure:

| Check | Observed original result | Interpretation |
|---|---|---|
| Schema | PASS | The record has the structure expected by the verifier. |
| Signature | PASS | The signature check passed for the original record. This does not by itself establish an independently trusted issuer. |
| Policy and catalog hash | PASS, not pinned | No approved external hash was supplied for comparison. |
| Attestation freshness | PASS | The record met the verifier's configured freshness check at that time. |
| Audit chain | PASS | The built-in check passed; this run did not supply an exported audit bundle. |
| Hardware attestation | FAIL | Hardware-backed evidence is absent in this development run. |

Do not describe this as full verification or compliance. If another check fails unexpectedly, investigate it rather than changing verification settings to obtain a passing result. Generate a fresh record if the old one has expired.

## 7. Confirm that a change is detected

Create a modified copy while preserving the original:

```bash
python - <<'PY'
import json
from pathlib import Path

record = json.loads(Path("claim.json").read_text())
record["gateway"]["call_summary"]["tool_calls_total"] += 1
Path("claim-tampered.json").write_text(json.dumps(record, indent=2))
print("Saved claim-tampered.json")
PY

cmcp verify claim-tampered.json
```

**Checkpoint:** The modified record's signature check reports `FAIL`.

| Result | Original | Modified copy |
|---|---|---|
| Signature | PASS | FAIL |
| Hardware attestation | FAIL, software-only | FAIL, software-only |
| Overall result | Partially verified | Partially verified |

The signature result is the visible difference. You have confirmed that the verifier detects this modification to the signed record. This test does not establish that every recorded statement describes a real execution.

## 8. Stop the demo

Press **Control+C** in Terminal 2 and Terminal 1 to stop the runtime and mock server. In each terminal, run `deactivate` when finished with the virtual environment.

Keep `claim.json`, `claim-tampered.json`, `demo-output.txt`, `quickstart-revision.txt`, and `quickstart-packages.txt` for your local test notes. Review generated files before sharing them. Do not commit credentials or private signing keys.

## Troubleshooting

| Symptom | What to check |
|---|---|
| `cmcp: command not found` | Navigate to the quickstart directory, activate `.venv`, and rerun `cmcp --version`. |
| `ModuleNotFoundError`, including `httpx` | Activate the same environment in that terminal and rerun the pinned install command. |
| `UPSTREAM_UNAVAILABLE` / 502 | Confirm the mock server is still running in Terminal 1 on port 8080. Read its errors and confirm the catalog points to the intended local server. |
| Runtime exits immediately | Confirm the working directory is `startup-tpm` and read the error about config, policy, or catalog files. |
| Port already in use | Stop a previous instance you started. Avoid stopping unfamiliar processes. |
| `claim.json` cannot be found | Run Step 5 first, then verify from that same directory. |
| JSON extraction fails | Read `demo-output.txt` to check whether the agent completed and printed a record. |
| Original signature fails unexpectedly | Generate a fresh record and preserve its contents. Confirm you are using the tested setup before escalating the result to a maintainer. |
| Overall result is partially verified | Compare individual checks. Hardware failure is expected for this software-only path; a failed original signature is not. |

## Where to go next

- Browse the [official integration examples](https://github.com/agentrust-io/integrations/tree/main/examples) for a workflow relevant to your application.
- Read the [TRACE documentation](https://trace.agentrust-io.com/) for record terminology and verification requirements.
- Ask a maintainer which supported path to follow for policy enforcement, trusted issuer configuration, and hardware-backed deployment.

## Review and user-testing checklist

This section is for the DFG team and should be removed or relocated before publication.

- [ ] Confirm `startup-tpm` as the beginner example and confirm the publication location.
- [ ] Recheck the current official README, agent script, and configuration against this draft.
- [ ] Select and record an approved repository commit; test it with the pinned packages.
- [ ] Run the full guide on a clean Linux environment and record distribution, Python version, date, and results.
- [ ] Repeat macOS testing against that same baseline.
- [ ] Have the technical reviewer check the verification explanations and scope statements.
- [ ] Confirm whether the 30-minute target excludes prerequisite installation.
- [ ] Introduce 2–3 intended users and observe them following the guide while thinking aloud.
- [ ] Record completion time, help required, confusing steps, and whether users understand the original versus modified record results.
- [ ] Revise from observations and arrange partner review by Jan 12.
- [ ] Link the reviewed guide from the agreed README and website.

### Test record

| Tester | OS / Python | Repository revision / packages | Minutes | Help needed or blockers | Completed all checkpoints? |
|---|---|---|---|---|---|
| Pending | | | | | |
| Pending | | | | | |
| Pending | | | | | |

### Evidence and limitations of this draft

The workflow and observed output are grounded in Lasya's pasted macOS terminal results from November 2026. The official README was read earlier in this project. A fresh GitHub clone during this drafting session failed certificate validation; no certificate checks were disabled. The current source and clean Linux execution remain unverified. No user interview, timed usability test, hardware attestation, or exported audit-bundle verification is claimed.

Reference: [Official startup-tpm quickstart](https://github.com/agentrust-io/integrations/tree/main/examples/startup-tpm).
