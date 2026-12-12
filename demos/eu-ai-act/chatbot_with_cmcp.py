"""Optional: the EU AI Act demo chatbot with one lookup through cMCP.

This runs one scripted question ("what are your opening hours?"). The
answer comes from a mock tool, called through AgenTrust's cMCP Runtime
(cmcp-runtime), which signs a TRACE Trust Record for the session.

The script then shows what the record contains, and checks that it holds
nothing about the AI notice, the [AI-generated] label or the marker.
That absence is the point: the notice and the label are this demo's own
code, and AgenTrust has no field that records them.

The record is made in software-only dev mode (CMCP_DEV_MODE=1, Level 0,
no hardware attestation). It does not prove compliance with Article 50.

The core demo (chatbot.py) does not need this script or cmcp-runtime.
This script uses only Python's standard library; the runtime and the
mock tool server must already be running (see README.md).

Run this with:  python3 chatbot_with_cmcp.py
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

from chatbot import LABEL, MARKER, NOTICE, format_reply

HERE = Path(__file__).resolve().parent
OUT_DIR = HERE / "cmcp" / "out"
DEFAULT_GATEWAY = "http://127.0.0.1:8444"
TOOL_NAME = "exampleco.opening_hours"
QUESTION = "what are your opening hours?"

# The things the core demo shows a user. The script searches the record
# for each one to show that none of them is in it.
DISCLOSURE_ITEMS = {
    "the AI notice": NOTICE.splitlines()[0],
    "the [AI-generated] label": LABEL,
    "the marker's ai_generated key": "ai_generated",
    "the marker's generator name": MARKER["generator"],
}


class GatewayError(Exception):
    """The cMCP Runtime could not be reached or returned an error."""


def http_json(method, url, payload=None, timeout=10):
    """Send one HTTP request and return the JSON body."""
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        url, data=data, method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read())
    except (urllib.error.URLError, OSError, ValueError) as error:
        raise GatewayError(f"{method} {url} failed: {error}") from error


def call_tool(gateway, http=http_json):
    """Call the opening-hours tool through cMCP. Return (text, session_id)."""
    body = http("POST", f"{gateway}/mcp", {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": TOOL_NAME, "arguments": {}},
    })
    if "error" in body:
        raise GatewayError(f"tool call returned an error: {body['error']}")
    result = body.get("result", {})
    content = result.get("content", [])
    text = content[0].get("text", "") if content else ""
    session_id = result.get("_cmcp", {}).get("session_id")
    if not session_id:
        raise GatewayError("no session_id in the _cmcp metadata of the reply")
    return text, session_id


def fetch_record(gateway, session_id, http=http_json):
    """Close the session. Return (signed claim, exported audit bundle)."""
    claim = http("POST", f"{gateway}/sessions/{session_id}/close")
    bundle = http("GET", f"{gateway}/audit/export?session_id={session_id}")
    return claim, bundle


def save_record(claim, bundle, out_dir=OUT_DIR):
    """Write claim.json and bundle.json. Return their paths."""
    out_dir.mkdir(parents=True, exist_ok=True)
    claim_path = out_dir / "claim.json"
    bundle_path = out_dir / "bundle.json"
    claim_path.write_text(json.dumps(claim, indent=2) + "\n")
    bundle_path.write_text(json.dumps(bundle, indent=2) + "\n")
    return claim_path, bundle_path


def describe_record(claim):
    """Return plain-language lines about what the record contains."""
    trace = claim.get("trace", {})
    gateway = claim.get("gateway", {})
    runtime = trace.get("runtime", {})
    policy = trace.get("policy", {})
    summary = gateway.get("call_summary", {})
    entries = trace.get("tool_transcript", {}).get("entries", [])
    calls = ", ".join(f"{e.get('tool_name')} -> {e.get('decision')}" for e in entries)
    return [
        f"Platform:        {runtime.get('platform')} ({runtime.get('firmware_version')})",
        f"Policy:          {policy.get('version')}, {policy.get('enforcement_mode')}, "
        f"{policy.get('bundle_hash')}",
        f"Tool catalog:    {gateway.get('catalog', {}).get('hash')}",
        f"Tools called:    {calls or 'none'}",
        f"Call counts:     {summary.get('tool_calls_total')} total, "
        f"{summary.get('tool_calls_allowed')} allowed, "
        f"{summary.get('tool_calls_denied')} denied",
        f"Session:         {gateway.get('session_id')}",
        f"Signed:          {'yes (Ed25519)' if claim.get('signature') else 'no'}",
    ]


def search_disclosure(claim):
    """Search the whole record for each disclosure item.

    Returns {item: True if found, False if not}.
    """
    text = json.dumps(claim)
    return {item: needle in text for item, needle in DISCLOSURE_ITEMS.items()}


def run(gateway=DEFAULT_GATEWAY, out_dir=OUT_DIR, http=http_json, output_fn=print):
    """Run the scripted lookup and report on the record. Return an exit code."""
    output_fn(NOTICE)
    output_fn("")
    output_fn(f"You: {QUESTION}")

    try:
        text, session_id = call_tool(gateway, http)
        output_fn(format_reply(text))
        output_fn("")
        claim, bundle = fetch_record(gateway, session_id, http)
    except GatewayError as error:
        output_fn(f"Could not use the cMCP Runtime: {error}")
        output_fn("Start the mock tool server and the runtime first (see README.md).")
        return 1

    claim_path, bundle_path = save_record(claim, bundle, out_dir)
    output_fn("=== What the signed TRACE record contains ===")
    for line in describe_record(claim):
        output_fn(line)
    output_fn("")
    output_fn("=== What it does not contain ===")
    for item, found in search_disclosure(claim).items():
        output_fn(f"{item + ':':32} {'FOUND' if found else 'not in the record'}")
    output_fn("")
    output_fn("Made in software-only dev mode (Level 0, no hardware attestation).")
    output_fn("This record does not show compliance with Article 50.")
    output_fn("")
    output_fn(f"Saved: {short_path(claim_path)}")
    output_fn(f"       {short_path(bundle_path)}")
    return 0


def short_path(path):
    """Show a path relative to this folder when it is inside it."""
    try:
        return path.relative_to(HERE)
    except ValueError:
        return path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--gateway", default=DEFAULT_GATEWAY,
                        help=f"cMCP Runtime base URL (default: {DEFAULT_GATEWAY})")
    args = parser.parse_args(argv)
    return run(args.gateway)


if __name__ == "__main__":
    sys.exit(main())
