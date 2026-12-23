# EU AI Act Article 50: Chatbot Demo

A small command-line chatbot that illustrates two transparency ideas from Article 50 of the EU AI Act:

1. It tells you that you are talking to an AI before your first message.
2. It labels every reply as AI-generated, with a visible label and a machine-readable marker.

All replies are scripted. The core demo needs no API keys, makes no network calls and uses fake data only (a made-up company called "Example Co.").

> **Not legal advice.** This demo and its table are reference material for learning. They do not constitute legal advice, and they do not show that any system complies with the EU AI Act. Talk to your legal and compliance teams before making any compliance claim. (Adapted from the closing note of AgenTrust's [EU AI Act compliance mapping](https://github.com/agentrust-io/agent-manifest/blob/main/docs/compliance/eu-ai-act.md))

## What this demo shows, and what AgenTrust provides

These are two different things. Please keep them apart when you read the table below.

**What this demo shows.** The AI notice, the `[AI-generated]` label and the JSON marker are written in this demo's own Python code (`chatbot.py`). They are not AgenTrust features. They only illustrate what Article 50 asks for. 

**What AgenTrust provides for Article 50.** Nothing yet. AgenTrust's own mapping says "What agent-manifest provides: nothing yet" for Article 50. There is no field for disclosure or for output marking in agent-manifest or in trace-spec. Runtime disclosure is done by the interceptor in AGT (Microsoft's Agent Governance Toolkit). AGT is a separate project, not part of AgenTrust, and its interceptor leaves no signed or lasting record. AgenTrust only has adapters for AGT. The core demo (`chatbot.py`) does not use AgenTrust or AGT. The [optional cMCP run](#optional-one-lookup-through-agentrusts-cmcp-runtime) sends one lookup through AgenTrust's cMCP Runtime, which signs a TRACE Trust Record. That record shows the tool call, but nothing about the notice or the label.

Source for this gap: [agent-manifest/docs/compliance/eu-ai-act.md](https://github.com/agentrust-io/agent-manifest/blob/main/docs/compliance/eu-ai-act.md), section "Article 50".

## What you need

- Python 3.11 or newer. Check with `python3 --version`.
  The demo itself uses only Python's standard library. We ask for 3.11 so the same setup also works for AgenTrust's [startup-tpm example](https://github.com/agentrust-io/integrations/tree/main/examples/startup-tpm), which needs 3.11 or newer.

## Run the demo

From the root of this repo:

    cd demos/eu-ai-act
    python3 chatbot.py

You should see something like this:

    NOTICE: You are chatting with an AI system, not a human.
    Replies are generated automatically and may be wrong.
    Type 'quit' to leave.

    You: what are your opening hours?
    [AI-generated] Example Co. is open Monday to Friday, 9:00 to 17:00.
    marker: {"ai_generated": true, "generator": "eu-ai-act-demo-bot", "marker_type": "demo", "note": "Demo marker only, not proof of compliance"}

    You: quit
    Goodbye.

Try `hours`, `refund`, `contact` or `are you human?`. Anything else gets a fallback reply, which is labelled too.

## Run the tests

    cd demos/eu-ai-act
    python3 -m unittest -v

All tests should pass and the last line should say `OK`.

## What the output means

- **The notice** is shown once, before you can type anything.
- **`[AI-generated]`** is the label a person sees on every reply.
- **`marker:`** is a line of JSON (JavaScript Object Notation, a common data format) that a program could read. `"ai_generated": true` says the reply came from an AI. `"marker_type": "demo"` is there to show it is only a demo marker.

**About the marker.** The JSON marker only illustrates the idea of machine-readable marking. It does not claim to be effective, robust or interoperable, which Article 50(2) requires. Anyone can delete or change it, it is not tied to the agent that wrote the reply, and it follows no standard or code of practice that other tools would recognise. AgenTrust's mapping says a mark any party can strip does not meet the requirement, and that its intended design (binding the mark to the attested agent) is not built.

## Optional: one lookup through AgenTrust's cMCP Runtime

This part is optional. The core demo above works without it.

`chatbot_with_cmcp.py` asks one scripted question ("what are your opening hours?"). The answer comes from a mock tool (fake data), called through AgenTrust's cMCP Runtime (`cmcp-runtime`). The runtime signs a TRACE Trust Record for the session. The script then shows what the record contains, and searches it for the notice, the label and the marker. None of them are in it. That is the point: AgenTrust records which tools ran, but it has no field that records that the user was told they were talking to an AI, or that replies were labelled.

> **Software-only dev mode.** The record is made with `CMCP_DEV_MODE=1`. That is Level 0 (software-only) in AgenTrust's conformance levels: there is no hardware attestation, and the runtime itself warns that records made this way must not be used for compliance purposes. The record does not show compliance with Article 50.

The setup is based on AgenTrust's [startup-tpm quickstart](https://github.com/agentrust-io/integrations/tree/main/examples/startup-tpm). It was tested with `cmcp-runtime` 0.7.1 and Python 3.11 on macOS.

### What you need

- Python 3.11 or newer
- An internet connection to install `cmcp-runtime` from PyPI (the Python Package Index)
- Free local ports 8081 (mock tool) and 8444 (runtime)

### Steps

Install the runtime in a virtual environment, from `demos/eu-ai-act`. On Windows, use `.venv\Scripts\activate` instead of `source .venv/bin/activate`.

    python3 -m venv .venv
    source .venv/bin/activate
    pip install cmcp-runtime
    cmcp --version

**Terminal 1**, start the mock tool server:

    cd demos/eu-ai-act/cmcp
    python3 mock_tool_server.py

**Terminal 2**, start the runtime. Run it from inside `cmcp/`, because the paths in `cmcp-config.yaml` are read from the folder you start it in:

    cd demos/eu-ai-act/cmcp
    source ../.venv/bin/activate
    CMCP_DEV_MODE=1 cmcp start --config cmcp-config.yaml

Wait for `Uvicorn running on http://127.0.0.1:8444`. (In Windows PowerShell, set the variable first with `$env:CMCP_DEV_MODE = "1"`.)

**Terminal 3**, run the chatbot lookup:

    cd demos/eu-ai-act
    python3 chatbot_with_cmcp.py

You should see something like this. Hashes and the session ID change on every run.

    NOTICE: You are chatting with an AI system, not a human.
    Replies are generated automatically and may be wrong.
    Type 'quit' to leave.

    You: what are your opening hours?
    [AI-generated] Example Co. is open Monday to Friday, 9:00 to 17:00.
    marker: {"ai_generated": true, "generator": "eu-ai-act-demo-bot", "marker_type": "demo", "note": "Demo marker only, not proof of compliance"}

    === What the signed TRACE record contains ===
    Platform:        software-only (software-only-dev-mode)
    Policy:          eu-ai-act-demo-v0.1, advisory, sha256:e5b449d0...
    Tool catalog:    sha256:5457fec0...
    Tools called:    exampleco.opening_hours -> allow
    Call counts:     1 total, 1 allowed, 0 denied
    Session:         a3ce67f3-...
    Signed:          yes (Ed25519)

    === What it does not contain ===
    the AI notice:                   not in the record
    the [AI-generated] label:        not in the record
    the marker's ai_generated key:   not in the record
    the marker's generator name:     not in the record

    Made in software-only dev mode (Level 0, no hardware attestation).
    This record does not show compliance with Article 50.

    Saved: cmcp/out/claim.json
           cmcp/out/bundle.json

### Verify the record, then tamper with it

Still in terminal 3, with the virtual environment active:

    source .venv/bin/activate
    cd cmcp
    cmcp verify out/claim.json --audit-bundle out/bundle.json

Expected result:

    [cmcp verify] schema                   PASS
    [cmcp verify] signature                PASS
    [cmcp verify] policy_bundle.hash       PASS  (not pinned - pass --policy-hash to pin)
    [cmcp verify] tool_catalog.hash        PASS  (not pinned - pass --catalog-hash to pin)
    [cmcp verify] attestation_freshness    PASS
    [cmcp verify] audit_chain              PASS
    [cmcp verify] hardware_attestation     FAIL  software-only mode - not hardware-backed
    [cmcp verify] audit_bundle             PASS  (3 entries)
    [cmcp verify] note: software-only mode - not hardware-backed
    [cmcp verify] RESULT: FAIL (partially_verified)

The overall result is `FAIL (partially_verified)` only because there is no hardware attestation in dev mode. The signature, the audit chain and the audit bundle all pass.

Now make a tampered copy (the total tool-call count goes up by one) and verify it:

    python3 tamper.py
    cmcp verify out/claim.tampered.json --audit-bundle out/bundle.json

This time `signature` changes to `FAIL`, and `audit_bundle` fails too, because the count no longer matches the bundle:

    [cmcp verify] signature                FAIL
    [cmcp verify] audit_bundle             FAIL  claim gateway.call_summary.tool_calls_total does not match audit bundle tool calls

### Run the tests for the optional part

    cd demos/eu-ai-act
    python3 -m unittest discover -s cmcp/tests -v

These tests need no runtime: a fake gateway stands in for it, and `cmcp/tests/sample_claim.json` is a record saved from a dev-mode run. One live test is skipped unless you set `CMCP_LIVE=1`, have both servers running and have the virtual environment active. It runs `cmcp verify` on a fresh record and on a tampered copy.

    CMCP_LIVE=1 python3 -m unittest discover -s cmcp/tests -v

Stop the servers with Ctrl+C in terminals 1 and 2. The run leaves `cmcp/out/` and the runtime's `cmcp/audit.db` files behind. Git ignores them, and you can delete them.

## Article 50 guide table

Article 50 is part of [Regulation (EU) 2024/1689](https://eur-lex.europa.eu/eli/reg/2024/1689/oj), the EU AI Act. The rules below are summarized in plain words. Check them against the official text.

- A **provider** builds the AI system.
- A **deployer** uses an AI system in their own work, for example a company that puts a chatbot on its website.

"How AgenTrust helps" and "Covered?" describe AgenTrust's components (agent-manifest and trace-spec), not this demo. What the demo itself does is in the next section.

| Rule | How AgenTrust helps | Proof it leaves | Covered? |
|---|---|---|---|
| Art. 50(1): a provider must design an AI system that talks directly with people so they are told they are talking to an AI. Exceptions: when this is obvious to a reasonably well-informed, observant and careful person, and some systems authorised by law to fight crime. | Nothing. agent-manifest has no field for it. trace-spec has no field for it. Disclosure at runtime is done by AGT's interceptor, which is not part of AgenTrust. | None. AGT's interceptor leaves no signed or lasting record, and no AgenTrust record shows the user was told. | No (agent-manifest, trace-spec) |
| Art. 50(2): a provider of a system that creates synthetic audio, images, video or text must mark the output in a machine-readable format, so it can be detected as AI-generated. The marking must be effective, interoperable, robust and reliable, as far as technically possible. | Nothing. agent-manifest has no field for it. trace-spec has no field for it. Binding the mark to the attested agent is the intended design, but it is not built. | None | No (agent-manifest, trace-spec) |
| Art. 50(3): a deployer of an emotion recognition or biometric categorisation system must tell the people exposed to it. | Nothing. agent-manifest has no field for it. trace-spec has no field for it. The mapping names AGT's interceptor for runtime disclosure, which is not part of AgenTrust. | None | No (agent-manifest, trace-spec). Does not apply to this chatbot. |
| Art. 50(4): a deployer must disclose deep fakes, and AI-generated text published to inform the public on matters of public interest (unless a human reviewed it and someone holds editorial responsibility). | Nothing. agent-manifest has no field for it. trace-spec has no field for it. | None | No (agent-manifest, trace-spec). Does not apply to this chatbot. |
| Art. 50(5) to 50(7): how and when the information is given, how Article 50 relates to other rules, and codes of practice. | Not mapped in AgenTrust's EU AI Act page. | None | No (not mapped) |

## What the demo itself shows

This is the demo's own code, not AgenTrust.

| Rule | What the demo does | Limits |
|---|---|---|
| Art. 50(1) | Shows a notice before the first message, and answers "are you human?" honestly. | No record is kept that the notice was shown. The optional cMCP record does not show it either. |
| Art. 50(2) | Adds a visible `[AI-generated]` label and a JSON marker to every reply. | An illustration only. The marker is not robust or interoperable (see "About the marker"). |
| Art. 50(3) | Nothing. The chatbot does no emotion recognition or biometric categorisation. | Does not apply. |
| Art. 50(4) | Nothing. The chatbot makes text for one user and publishes nothing. | Does not apply. |

## Dates

This page gives no dates for when Article 50 applies, because the timeline may change. Check the official sources: the [text on EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/1689/oj), including any later amendments, and the European Commission's AI Act pages.

## What this demo does not do

- It does not use a real AI model. Replies come from a fixed list.
- It does not show that any system follows the EU AI Act.
- The core demo does not use AgenTrust or AGT. The optional cMCP run uses AgenTrust's cMCP Runtime for one tool call only. No part of the demo uses AGT or creates an Agent Manifest.
- Nothing records that the notice was shown or that replies were labelled. The core demo keeps no log, and the optional TRACE record has no field for it.
- The optional TRACE record is made in software-only dev mode, with no hardware attestation.
- Its marker does not follow any technical standard or EU code of practice for labelling AI content.
- It does not demonstrate 50(3) to 50(7).

## Files

| File | What it is |
|---|---|
| `chatbot.py` | The chatbot you run |
| `replies.py` | The scripted replies (fake data) |
| `test_chatbot.py` | Tests for the notice, the label and the marker |
| `chatbot_with_cmcp.py` | Optional: one lookup through the cMCP Runtime, and a report on the signed record |
| `cmcp/cmcp-config.yaml`, `cmcp/catalog.json`, `cmcp/policy/` | Optional: runtime config, the one-tool catalog and a permit-all Cedar policy (demo only) |
| `cmcp/mock_tool_server.py` | Optional: mock tool that returns the fake opening hours |
| `cmcp/tamper.py` | Optional: makes a tampered copy of the saved record |
| `cmcp/tests/` | Optional: tests for the cMCP run, and a sample dev-mode record |
| `README.md` | This page |
