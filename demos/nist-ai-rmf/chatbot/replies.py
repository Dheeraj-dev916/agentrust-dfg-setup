"""Scripted knowledge base for the NIST AI RMF terminal chatbot."""

import string


SCRIPTED_REPLIES = [

    # AI IDENTITY AND PROJECT SCOPE
    (
        ("who are you", "are you human", "are you an ai", "are you a bot"),
        "I am an AI-powered assistant for this NIST AI RMF demonstration. "
        "I am not human, am not affiliated with NIST, and do not represent "
        "an official NIST authority."
    ),
    (
        ("what is this demo", "about this project", "project purpose"),
        "This is an independent software-based demonstration of selected "
        "AI risk management capabilities. It uses a simulated research "
        "assistant, AgenTrust cMCP policy enforcement, Cedar decisions, "
        "signed TRACE evidence and supporting verification components. "
        "It does not establish NIST AI RMF compliance."
    ),

    # NIST AI RMF OVERVIEW
    (
        (
            "what is nist ai rmf",
            "what is the nist ai rmf",
            "explain ai rmf",
            "explain nist ai rmf",
            "nist framework",
            "ai risk management framework",
            "tell me about nist ai rmf",
            "tell me about the ai risk management framework",
            "describe nist ai rmf",
        ),
        "The NIST AI Risk Management Framework (AI RMF 1.0) is a voluntary "
        "framework intended to help organizations manage risks associated "
        "with AI systems. It organizes risk management activities into "
        "four functions: GOVERN, MAP, MEASURE and MANAGE. These functions "
        "work together throughout the AI lifecycle."
    ),
    (
        (
            "four functions",
            "four pillars",
            "functions of ai rmf",
            "functions of nist",
            "what are the four functions",
            "govern map measure manage",
        ),
        "The four NIST AI RMF functions are:\n"
        "1. GOVERN: Establish policies, accountability, roles and a "
        "risk-management culture.\n"
        "2. MAP: Identify and understand the context, intended purpose, "
        "risks and impacts of an AI system.\n"
        "3. MEASURE: Assess and monitor AI risks using appropriate methods "
        "and metrics.\n"
        "4. MANAGE: Prioritize and address identified risks through "
        "mitigation, response and ongoing management."
    ),

    # GOVERN
    (
        ("govern function", "what is govern", "govern in ai rmf"),
        "GOVERN is the cross-cutting function of the NIST AI RMF. It "
        "establishes organizational policies, accountability structures, "
        "roles, responsibilities, processes and a culture for managing "
        "AI risks."
    ),
    (
        ("govern categories", "govern subcategories"),
        "GOVERN has six categories:\n"
        "GOVERN 1: Policies, processes, procedures and practices.\n"
        "GOVERN 2: Accountability structures.\n"
        "GOVERN 3: Workforce diversity, equity, inclusion and competencies.\n"
        "GOVERN 4: Organizational teams and culture.\n"
        "GOVERN 5: Engagement with relevant AI actors.\n"
        "GOVERN 6: Third-party software, data and other AI resources."
    ),

    # MAP
    (
        ("map function", "what is map", "map in ai rmf"),
        "MAP establishes the context in which an AI system is intended "
        "to operate. It identifies purpose, users, affected groups, "
        "operating environment, assumptions, limitations and potential "
        "impacts."
    ),
    (
        ("map categories", "map subcategories"),
        "MAP has five categories:\n"
        "MAP 1: Context is established.\n"
        "MAP 2: Categorization of the AI system is performed.\n"
        "MAP 3: AI capabilities, usage, goals and benefits are understood.\n"
        "MAP 4: Risks and benefits are identified.\n"
        "MAP 5: Impacts are characterized."
    ),

    # MEASURE
    (
        ("measure function", "what is measure", "measure in ai rmf"),
        "MEASURE uses methods, metrics and evaluations to assess AI risks "
        "and trustworthiness. It includes testing, verification, validation "
        "and monitoring."
    ),
    (
        ("measure categories", "measure subcategories"),
        "MEASURE has four categories:\n"
        "MEASURE 1: Appropriate methods and metrics are identified and "
        "applied.\n"
        "MEASURE 2: AI systems are evaluated for trustworthy characteristics.\n"
        "MEASURE 3: Mechanisms for tracking identified AI risks over time "
        "are established.\n"
        "MEASURE 4: Feedback about measurement effectiveness is gathered "
        "and assessed."
    ),

    # MANAGE
    (
        ("manage function", "what is manage", "manage in ai rmf"),
        "MANAGE prioritizes and addresses AI risks based on the context "
        "identified in MAP and assessments performed in MEASURE. Activities "
        "include risk response, mitigation and ongoing management."
    ),
    (
        ("manage categories", "manage subcategories"),
        "MANAGE has four categories:\n"
        "MANAGE 1: AI risks are prioritized, responded to and managed.\n"
        "MANAGE 2: Strategies to maximize benefits and minimize negative "
        "impacts are planned and implemented.\n"
        "MANAGE 3: Risks and benefits from third-party resources are managed.\n"
        "MANAGE 4: Risk treatments, response, recovery and incident "
        "communication are documented."
    ),

    # TRUSTWORTHINESS
    (
        ("trustworthiness", "trustworthy characteristics"),
        "The NIST AI RMF identifies characteristics of trustworthy AI:\n"
        "1. Valid and reliable.\n"
        "2. Safe.\n"
        "3. Secure and resilient.\n"
        "4. Accountable and transparent.\n"
        "5. Explainable and interpretable.\n"
        "6. Privacy-enhanced.\n"
        "7. Fair, with harmful bias managed."
    ),

    # CMCP AND CEDAR
    (
        ("what is cmcp", "cmcp runtime", "explain cmcp"),
        "AgenTrust cMCP Runtime acts as a gateway for tool calls. It checks "
        "configured policies before forwarding requests. This demo permits "
        "search_public_documents and denies export_restricted_records. "
        "This is configured tool-call enforcement, not complete protection "
        "of every AI component."
    ),
    (
        ("cedar", "policy enforcement", "allow deny"),
        "Cedar is the policy language used in this demonstration. The "
        "configured policy permits SearchPublicDocuments on "
        "search_public_documents and forbids ExportRestrictedRecords on "
        "export_restricted_records. The end-to-end test confirmed one "
        "allowed public search and one denied restricted export."
    ),

    # TRACE AND AGENT MANIFEST
    (
        ("what is trace", "trace record", "trust record", "signed evidence"),
        "TRACE produces signed execution evidence for a session. This demo "
        "records session information, policy and catalog hashes, tool-call "
        "summaries, audit-chain information and a cryptographic signature. "
        "Software-only verification does not establish hardware provenance."
    ),
    (
        ("agent manifest", "what is manifest"),
        "The Agent Manifest is a signed record of agent identity and "
        "selected configuration or artifact bindings. This demo binds "
        "policy, tool catalog and supply-chain information. The SDK reports "
        "the composition-only manifest as INCOMPLETE."
    ),

    # TELEMETRY AND KILL SWITCH
    (
        ("telemetry", "opentelemetry", "jaeger", "monitoring"),
        "The demo exports selected audit-event metadata as OpenTelemetry "
        "spans to Jaeger. The tested session recorded session start, an "
        "allowed search, a denied export and session end. This is limited "
        "observability, not continuous monitoring of every AI component."
    ),
    (
        ("kill switch", "deactivate", "disable agent"),
        "The kill-switch component supports blocking and unblocking an "
        "agent identity. Component-level tests cover manual blocking, "
        "persistence, automatic threshold evaluation and disabled "
        "behaviour. Gateway-level integration is not demonstrated."
    ),
    (
        ("incident response", "incident review"),
        "The demo generates an incident-review report from audit evidence "
        "and includes a proposed response runbook. A denied tool call is "
        "classified for human review, not automatically treated as a "
        "confirmed security incident."
    ),

    # SUPPLY CHAIN
    (
        ("sbom", "software bill of materials", "supply chain"),
        "The demo generates a CycloneDX SBOM and scans the local Python "
        "environment with pip-audit. The latest scan reported no known "
        "vulnerabilities. This is a point-in-time result, not a security "
        "guarantee. SLSA provenance and a base-image digest are not provided."
    ),

    # VERIFICATION AND LIMITATIONS
    (
        ("tamper", "tampering", "integrity test"),
        "The tamper test modifies a schema-valid field in a signed TRACE "
        "claim. Verification rejects the modified signature. This "
        "demonstrates detection of that specific modification."
    ),
    (
        ("partially verified", "hardware attestation", "software only"),
        "The fresh TRACE verification passed schema, signature, policy "
        "hash, catalog hash, freshness, audit-chain and audit-bundle checks. "
        "Hardware attestation failed because the demo uses software-only "
        "mode. The overall result was partially_verified."
    ),
        (
        (
            "nist compliance",
            "are you compliant",
            "certified by nist",
            "is this demo nist compliant",
            "is the demo nist compliant",
            "does this demo comply with nist",
            "does this comply with nist",
            "is this nist compliant",
            "are you nist compliant",
            "are you nist certified",
            "are you certified by nist",
        ),
        "This demonstration supports selected aspects of the NIST AI RMF, "
        "but it does not establish NIST compliance or certification. "
        "It demonstrates specific controls and evidence with documented "
        "limitations. NIST AI RMF is a voluntary risk management framework, "
        "not a certification issued by this demo."
    ),
    (
        ("limitations", "what is not implemented"),
        "The demo does not establish complete NIST AI RMF compliance. "
        "It does not evaluate model accuracy, fairness or bias, prove "
        "complete privacy protection, validate model reasoning, or "
        "demonstrate hardware-backed assurance in software-only mode."
    ),

    # HELP
    (
        ("help", "what can i ask", "topics", "capabilities"),
        "You can ask about:\n"
        "- NIST AI RMF and its four functions.\n"
        "- GOVERN, MAP, MEASURE and MANAGE.\n"
        "- Trustworthiness characteristics.\n"
        "- cMCP, Cedar, TRACE and Agent Manifest.\n"
        "- Telemetry, kill switch and incident response.\n"
        "- SBOM, supply-chain evidence and verification.\n"
        "- Demonstration limitations.\n"
        "Type 'quit' to exit."
    ),
]


FALLBACK_REPLY = (
    "I could not find a reliable scripted answer for that question. "
    "Try rephrasing it or type 'help' to see the supported topics."
)


def normalize_text(text):
    """Normalize case, punctuation and whitespace."""
    text = text.casefold()
    text = text.translate(str.maketrans("", "", string.punctuation))
    return " ".join(text.split())


def find_reply(message):
    """Find the most specific matching scripted response."""
    normalized_message = normalize_text(message)
    matches = []

    for keywords, reply in SCRIPTED_REPLIES:
        for keyword in keywords:
            normalized_keyword = normalize_text(keyword)

            if normalized_keyword and normalized_keyword in normalized_message:
                matches.append((len(normalized_keyword), reply))

    if matches:
        matches.sort(key=lambda item: item[0], reverse=True)
        return matches[0][1]

    return FALLBACK_REPLY
