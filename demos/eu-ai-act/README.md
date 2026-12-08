# EU AI Act Article 50: Chatbot Demo

A small command-line chatbot that shows two transparency rules from Article 50 of the EU AI Act:

1. It tells you that you are talking to an AI before your first message.
2. It labels every reply as AI-generated, both for people and for machines.

All replies are scripted. This demo needs no API keys, makes no network calls and uses fake data only (a made-up company called "Example Co.").

> **This is a demo, not proof of compliance.** It shows the *idea* behind some Article 50 rules. It does not make any real system compliant. It has no AgenTrust integration yet.

## What you need

- Python 3.10 or newer. Check with `python3 --version`.
- Nothing else. The demo and tests use only Python's standard library.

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

## Which Article 50 rows this demo shows

Article 50 is part of Regulation (EU) 2024/1689, the EU AI Act. It sets transparency rules for some AI systems. The rules below are summarized in plain words. Check them against the [official text on EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/1689/oj).

Article 50 puts duties on two kinds of people:

- A **provider** builds the AI system. In this demo, that is whoever makes the chatbot.
- A **deployer** uses an AI system in their own work, for example a company that puts the chatbot on its website.

| Rule | Who must do it | What the demo does | Shown? |
|---|---|---|---|
| Art. 50(1): an AI system that talks directly with people must tell them they are talking to an AI, unless a reasonably well-informed, observant and careful person would find that obvious. Some AI systems used by law to fight crime are exempt. | Provider | Shows a notice before the first message. Also answers "are you human?" honestly. | Yes |
| Art. 50(2): AI systems that create synthetic audio, images, video or text must mark their output in a machine-readable format, so it can be detected as AI-generated. The marking must be effective, interoperable, robust and reliable, as far as technically possible. Tools that only help with standard editing, or barely change the input, are exempt. | Provider | Adds a JSON marker to every reply | Partly. The marker is machine-readable, but a plain JSON line is easy to remove or lose. It is not robust, and it is not an agreed standard that other tools would recognise. Real systems need sturdier methods, such as metadata or watermarks. |
| Art. 50(3): people exposed to an emotion recognition or biometric categorisation system must be told it is running. Their personal data must be handled under the GDPR (General Data Protection Regulation) and related EU law. | Deployer | Nothing. The chatbot does neither. | No |
| Art. 50(4), first part: deep fakes (AI-generated or altered images, audio or video) must be disclosed as AI-generated. For clearly artistic, creative, satirical or fictional work, a lighter disclosure is enough. | Deployer | Nothing. The chatbot makes text only. | No |
| Art. 50(4), second part: AI-generated text published to inform the public on matters of public interest must be disclosed, unless a human has reviewed it and a person or organisation holds editorial responsibility for it. | Deployer | Nothing. The chatbot answers one user and publishes nothing. | No |
| Art. 50(5): the information in 50(1) to 50(4) must be clear and easy to tell apart, given at the first interaction or exposure at the latest, and accessible. | Provider and deployer | The notice is the first thing shown, and each reply carries a separate `[AI-generated]` label. | Partly. Accessibility (for example screen readers) is not tested. |
| Art. 50(6): Article 50 does not replace the rules for high-risk AI systems (Chapter III) or other EU and national transparency rules. | Provider and deployer | Nothing | No (not something a demo can show) |
| Art. 50(7): the EU AI Office will encourage codes of practice for detecting and labelling AI-generated content. The European Commission can approve them or set common rules. | EU AI Office and European Commission | Nothing. The demo marker does not follow any code of practice. | No (not something a demo can show) |

## What this demo does not do

- It does not use a real AI model. Replies come from a fixed list.
- It does not prove that any system follows the EU AI Act.
- It does not use AgenTrust, AGT or TRACE yet.
- It does not keep any record or log of the conversation.
- It does not cover Article 50(3), 50(4), 50(6) or 50(7).
- Its marker does not follow any technical standard or EU code of practice for labelling AI content.

## Files

| File | What it is |
|---|---|
| `chatbot.py` | The chatbot you run |
| `replies.py` | The scripted replies (fake data) |
| `test_chatbot.py` | Tests for the notice, the label and the marker |
| `README.md` | This page |