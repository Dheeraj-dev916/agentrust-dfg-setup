
"""NIST chatbot: one real cMCP tool call followed by TRACE evidence retrieval."""

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

from .chatbot import NOTICE, format_reply

HERE = Path(__file__).resolve().parent.parent
OUT_DIR = HERE / "evidence" / "chatbot-cmcp"

DEFAULT_GATEWAY = "http://127.0.0.1:8445"
TOOL_NAME = "search_public_documents"
DEFAULT_QUESTION = "Find public information about NIST AI RMF risk management."


class GatewayError(Exception):
    pass


def http_json(method, url, payload=None, timeout=15):
    data = json.dumps(payload).encode() if payload is not None else None

    request = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode()
            return json.loads(body) if body else {}

    except (urllib.error.URLError, OSError, ValueError) as error:
        raise GatewayError(f"{method} {url} failed: {error}") from error


def call_tool(gateway, question):
    """Call the public NIST research tool through the cMCP gateway."""

    response = http_json(
        "POST",
        f"{gateway}/mcp",
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": TOOL_NAME,
                "arguments": {"query": question},
            },
        },
    )

    if "error" in response:
        raise GatewayError(f"MCP tool call failed: {response['error']}")

    result = response.get("result", {})
    if result.get("isError"):
        raise GatewayError(f"Tool returned an error: {result.get('content')}")

    content = result.get("content", [])
    text = "\n".join(
        item.get("text", "")
        for item in content
        if item.get("type") == "text"
    )

    session_id = result.get("_cmcp", {}).get("session_id")
    if not session_id:
        raise GatewayError("No session_id found in cMCP response metadata.")

    return text, session_id


def fetch_record(gateway, session_id):
    """Close the session and retrieve its signed claim and audit bundle."""

    claim = http_json(
        "POST",
        f"{gateway}/sessions/{session_id}/close",
    )

    bundle = http_json(
        "GET",
        f"{gateway}/audit/export?session_id={session_id}",
    )

    return claim, bundle


def save_record(claim, bundle):
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    claim_path = OUT_DIR / "trace-claim.json"
    bundle_path = OUT_DIR / "audit-bundle.json"

    claim_path.write_text(json.dumps(claim, indent=2) + "\n", encoding="utf-8")
    bundle_path.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")

    return claim_path, bundle_path


def describe_record(claim):
    """Show a concise summary of the TRACE claim."""

    trace = claim.get("trace", {})
    gateway = claim.get("gateway", {})
    runtime = trace.get("runtime", {})
    policy = trace.get("policy", {})
    summary = gateway.get("call_summary", {})
    entries = trace.get("tool_transcript", {}).get("entries", [])

    calls = ", ".join(
        f"{entry.get('tool_name')} -> {entry.get('decision')}"
        for entry in entries
    )

    return [
        f"Session: {gateway.get('session_id', 'not available')}",
        f"Platform: {runtime.get('platform', 'not available')}",
        f"Policy version: {policy.get('version', 'not available')}",
        f"Policy hash: {policy.get('bundle_hash', 'not available')}",
        f"Tool calls: {calls or 'not available'}",
        f"Total calls: {summary.get('tool_calls_total', 'not available')}",
        f"Allowed: {summary.get('tool_calls_allowed', 'not available')}",
        f"Denied: {summary.get('tool_calls_denied', 'not available')}",
        f"Ed25519 signature present: {'yes' if claim.get('signature') else 'no'}",
    ]


def check_disclosures(claim):
    """Check that chatbot presentation labels are not claimed as TRACE fields."""

    text = json.dumps(claim, ensure_ascii=False)

    items = {
        "AI notice": NOTICE.splitlines()[0],
        "[AI-generated] label": "[AI-generated]",
        "marker ai_generated key": '"ai_generated"',
        "marker generator name": '"nist-ai-rmf-demo-chatbot"',
    }

    return {
        name: needle in text
        for name, needle in items.items()
    }


def run(gateway=DEFAULT_GATEWAY, question=DEFAULT_QUESTION, output_fn=print):
    output_fn(NOTICE)
    output_fn("")
    output_fn(f"You: {question}")
    output_fn("")

    try:
        answer, session_id = call_tool(gateway, question)

        output_fn("=== cMCP TOOL RESPONSE ===")
        output_fn(format_reply(answer or "(The tool returned no text.)", source="tool"))
        output_fn("")

        claim, bundle = fetch_record(gateway, session_id)
        claim_path, bundle_path = save_record(claim, bundle)

    except GatewayError as error:
        output_fn(f"Could not complete the cMCP demonstration: {error}")
        output_fn("Check that the NIST cMCP gateway is running.")
        return 1

    output_fn("=== SIGNED TRACE RECORD ===")
    for line in describe_record(claim):
        output_fn(line)

    output_fn("")
    output_fn("=== TRACE DISCLOSURE CHECK ===")

    for name, found in check_disclosures(claim).items():
        output_fn(f"{name}: {'FOUND' if found else 'NOT FOUND'}")

    output_fn("")
    output_fn("=== SAVED EVIDENCE ===")
    output_fn(str(claim_path))
    output_fn(str(bundle_path))
    output_fn("")
    output_fn("Note: software-only mode; this does not prove hardware attestation or NIST compliance.")

    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Run one NIST research tool call through AgenTrust cMCP."
    )
    parser.add_argument(
        "--gateway",
        default=DEFAULT_GATEWAY,
        help=f"cMCP gateway URL (default: {DEFAULT_GATEWAY})",
    )
    parser.add_argument(
        "--question",
        default=DEFAULT_QUESTION,
        help="Question sent to the public research tool.",
    )

    args = parser.parse_args(argv)
    return run(args.gateway, args.question)


if __name__ == "__main__":
    sys.exit(main())
