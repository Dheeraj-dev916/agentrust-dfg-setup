# EU AI Act, Article 50: Guide

> **First draft, to be reviewed. Not legal advice.** Talk to legal and compliance teams before making any compliance claim.

## What this guide covers

Article 50 of the EU AI Act sets transparency duties for certain AI systems, such as chatbots and content generators. In short, people should know when they are dealing with an AI system or with AI-made content. This guide goes through Article 50 one paragraph at a time and shows where AgenTrust helps and where it does not.

**Short answer:** AgenTrust does not cover any Article 50 duty today. It can produce signed records of what an AI agent did, but those records do not show that a person was told about the AI, or that content was marked as AI-generated. AgenTrust's own mapping says: ["Do not present a manifest as Article 50 evidence."](https://github.com/agentrust-io/agent-manifest/blob/main/docs/compliance/eu-ai-act.md)

### Who must follow it

- A **provider** develops an AI system, or has one developed, and puts it on the market or into service under its own name.
- A **deployer** uses an AI system in its professional work, for example a shop that puts a chatbot on its website.

One company can be both. Article 50 applies whether or not the system is "high-risk" under the Act.

### When it applies

| Date | What happens | Source |
|---|---|---|
| 2 August 2026 | Article 50 starts to apply | Art. 113 |
| 2 December 2026 | Deadline to meet the marking duty in Art. 50(2) for generative systems placed on the market before 2 August 2026 | Art. 111(4), added in 2026 |

Both dates have passed. The later date was only for Art. 50(2), and only for those older systems.

## Source

- **The law:** [Regulation (EU) 2024/1689, consolidated text of 27 July 2026](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02024R1689-20260727) on EUR-Lex. Use this version, not the [2024 original](https://eur-lex.europa.eu/eli/reg/2024/1689/oj): it includes the changes made by [Regulation (EU) 2026/1744](https://eur-lex.europa.eu/eli/reg/2026/1744/oj) (the "Digital Omnibus on AI"). Within Article 50, only paragraph 7 is marked as changed.
- **The Commission's guidelines:** [Guidelines on Article 50, C/2026/6005](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=OJ:C_202606005), published 12 November 2026. They explain each paragraph with examples.
- **The code of practice:** [Code of Practice on Transparency of AI-generated Content](https://digital-strategy.ec.europa.eu/en/policies/code-practice-ai-generated-content). It is voluntary.

## The table

The rules are summarized in plain words. Check the official text before relying on them.

These AgenTrust parts appear in the table:

- **Agent Manifest:** a signed description of an agent and what it is approved to do.
- **TRACE:** the format for signed records of what an agent did, called Trust Records.
- **cMCP:** a runtime that checks an agent's tool calls against a policy and signs a TRACE record.

**AGT** (Agent Governance Toolkit) is a [separate open-source project](https://github.com/microsoft/agent-governance-toolkit) that AgenTrust builds on. Where AGT helps, the table says so, but it does not count towards "Covered?".

| Rule | How AgenTrust helps | Proof it leaves | Covered? |
|---|---|---|---|
| **Art. 50(1), provider.** Design AI systems that interact directly with people so that those people are told they are dealing with AI. **Exceptions:** it is already obvious to a reasonably well-informed, observant and careful person; or the system is authorised by law for fighting crime (unless the public uses it to report a crime). | It does not. Agent Manifest has no field for this, and cMCP does not address it. *Outside AgenTrust:* AGT can block tool calls until the app confirms that the notice was given. | None. A cMCP record shows tool calls, not the notice. AGT keeps the confirmation only in memory (see [below](#what-agt-does-and-does-not-do)). | No |
| **Art. 50(2), provider.** Mark AI-generated audio, images, video and text in a machine-readable way, so they can be detected as AI-made. The method must be effective, interoperable, robust and reliable, as far as technically feasible. **Exceptions:** assistive tools for standard editing; tools that do not substantially change the input; uses authorised by law for fighting crime. | It does not. Tying a mark to the verified agent that made the content is a planned design, but it is not built. TRACE is only related: media may carry a C2PA manifest (a content-origin label) that points to a Trust Record. TRACE does not create that label. | None for the marking | No |
| **Art. 50(3), deployer.** Tell people when an emotion recognition or biometric categorisation system is being used on them, and follow data protection law. **Exception:** uses permitted by law for fighting crime. | It does not. Agent Manifest has no field for this. If a manifest's approved scope includes biometric tools, that can help show the rule applies, but not that anyone was told. *Outside AgenTrust:* AGT can block tool calls until an emotion recognition notice is acknowledged. It has no separate notice for biometric categorisation. | None that people were told. AGT keeps the acknowledgement only in memory. | No |
| **Art. 50(4), deployer.** Disclose deepfakes, and AI-generated text published to inform the public on matters of public interest. **Lighter rule:** for clearly artistic, creative, satirical or fictional works, disclose in a way that does not spoil the work. **Exceptions:** uses authorised by law for fighting crime; for text only, when it had human review or editorial control and someone holds editorial responsibility. | It does not. Agent Manifest has no field for this. | None | No |
| **Art. 50(5), applies to 50(1) to 50(4).** Give the information clearly, at the latest at the first interaction or exposure, and meet accessibility requirements. | It does not. *Outside AgenTrust:* AGT acts before a tool call, which may come after the first interaction, or never. It does not check clarity or accessibility. | None | No |
| **Art. 50(6).** Article 50 does not replace the high-risk rules in Chapter III, or other transparency duties for deployers in EU or national law. | For context only. There is no separate duty to meet here. | Not applicable | Not rated |
| **Art. 50(7).** The Commission encourages codes of practice on detecting, marking and labelling AI content, and checks whether they are good enough. | For context only. This is addressed to the Commission, not to providers or deployers. | Not applicable | Not rated |

The AgenTrust entries come from its [EU AI Act mapping](https://github.com/agentrust-io/agent-manifest/blob/main/docs/compliance/eu-ai-act.md), the [standards table](https://github.com/agentrust-io) on its GitHub page and the [TRACE v0.2 spec](https://github.com/agentrust-io/trace-spec/blob/main/spec/trace-v0.2.md). The mapping does not discuss 50(5) to 50(7), so those ratings are our own reading.

### What AGT does and does not do

AgenTrust's pages point to AGT for notices at runtime. We read the [source code of its transparency module](https://github.com/microsoft/agent-governance-toolkit/blob/b455f4e/agent-governance-python/agent-os/src/agent_os/transparency.py) (version of 16 December 2026). We did not run it.

- **It blocks tool calls, not conversations.** By default, a tool call is refused until the app calls `confirm_disclosure`. A chatbot that answers without using a tool is never checked.
- **It trusts the app.** It provides notice text, but does not show it to anyone. It cannot tell whether a person really saw the notice.
- **It does not save proof.** Confirmations are held in memory and are lost when the program stops. It also writes a log message and returns a small `audit_entry` with the notice text and time. We found no code in AGT that saves this entry, so your app would have to.

## Setup steps

These steps run the [demo chatbot](../demos/eu-ai-act/). You need Python 3.11 or newer. The demo uses fake data and needs no API keys.

1. Clone this repo and open a terminal in its main folder.
2. Go to the demo folder and start the chatbot:

   ```bash
   cd demos/eu-ai-act
   python3 chatbot.py
   ```

3. Read the AI notice, which appears before you can type. Then ask `what are your opening hours?` and look for the `[AI-generated]` label and the `marker:` line. Type `quit` to leave.
4. Run the tests. The last line should say `OK`.

   ```bash
   python3 -m unittest -v
   ```

5. **Optional, to see AgenTrust in action:** follow [the cMCP steps in the demo README](../demos/eu-ai-act/README.md#optional-one-lookup-through-agentrusts-cmcp-runtime). You will make a signed TRACE record, verify it, then change it and see the signature check fail.

In step 5, `cmcp verify` ends with `RESULT: FAIL (partially_verified)` even before you change the record. This is expected: the demo runs in a software-only test mode, so the hardware check cannot pass. Look at the `signature` line instead. It says `PASS` for the original record and `FAIL` for the changed one.

## What AgenTrust does not cover

- **Telling people they are dealing with AI (50(1)).** No AgenTrust record shows that a notice was given.
- **Marking AI-generated content (50(2)).** Not built.
- **Emotion recognition and biometric categorisation notices (50(3)).** No field or record for either.
- **Deepfake and public-interest text disclosure (50(4)).** Nothing available.
- **Timing, clarity and accessibility of notices (50(5)).** Nothing checks these.

### What you need to do yourself

If Article 50 applies to you, plan to handle these outside AgenTrust:

- **Show the notice in your own app**, before or at the start of the first interaction. You can write your own notice; you do not have to use AGT's interceptor (its notice check). The demo does it this way. The Commission's guidelines say one prominent notice before the first interaction is likely to be enough in most cases, with reminders in riskier ones (paragraph 40).
- **Choose a marking method** for AI-generated content. The code of practice is a good place to start.
- **Keep your own record** of which notice was shown and when, if you want to be able to prove it.
- **Test your notices for accessibility**, including with people who have disabilities.

## Demo

The demo is in [`../demos/eu-ai-act/`](../demos/eu-ai-act/). The notice, label and marker are the demo's own code, **not AgenTrust features**.

| Rule | What the demo shows | Its limits |
|---|---|---|
| Art. 50(1) and the timing part of 50(5) | An AI notice before the first message | Nothing records that it was shown. Accessibility was not tested. |
| Art. 50(2) | A JSON marker that programs can read, plus a label that people can see, on every reply | Illustration only. Anyone can remove the marker, and it follows no standard. |
| Art. 50(3) and 50(4) | Nothing | These do not apply to this chatbot. |

The optional cMCP run shows the main point of this guide. AgenTrust signs a record of the tool call, and changing the record breaks the signature. But when the script searches that record for the notice, the label and the marker, it finds none of them.

## Review notes

- Author: Maria León Campos
- Review partner: (to be announced)
- Date reviewed: not yet reviewed

Confirmed by the client (15 December 2026):

- The interceptor belongs to AGT, not AgenTrust. A custom AI disclosure is acceptable instead of it.
- This guide can openly document the Article 50 coverage gap.

Question for the reviewer:

- Who is qualified to check the legal claims?
