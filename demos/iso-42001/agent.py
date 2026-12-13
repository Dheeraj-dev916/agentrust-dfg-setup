"""ISO 42001 customer-support agent demonstration.

Simulated agent decisions with real cMCP policy enforcement.
All customer and order information is fictional.
"""

import json
import subprocess
import urllib.request
import urllib.error

from datetime import datetime, timezone
from uuid import uuid4

from collect_evidence import collect_evidence
from verify_evidence import verify_evidence


GATEWAY_URL = "http://127.0.0.1:8443/mcp"
WORKFLOW_ID = "demo-agent"


def call_tool(tool_name, arguments, request_id, session_id):
    """Send a tool request through the cMCP gateway."""

    payload = {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": "tools/call",
        "params": {
            "name": tool_name,
            "arguments": arguments,
            "_cmcp": {
                "session_id": session_id,
                "workflow_id": WORKFLOW_ID,
            },
        },
    }

    request = urllib.request.Request(
        GATEWAY_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    print(f"\nAgent requests: {tool_name}")
    print(f"Time: {datetime.now(timezone.utc).isoformat()}")

    try:
        with urllib.request.urlopen(
            request, timeout=30
        ) as response:
            status = response.status
            body = response.read().decode("utf-8")

    except urllib.error.HTTPError as exc:
        try:
            status = exc.code
            body = exc.read().decode("utf-8")
        finally:
            exc.close()

    except (urllib.error.URLError, TimeoutError) as exc:
        raise RuntimeError(
            f"Gateway connection failed: {exc}"
        ) from exc

    try:
        data = json.loads(body)

    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "Gateway returned invalid JSON"
        ) from exc

    result = data.get("result", {})
    error = data.get("error", {})

    metadata = result.get("_cmcp", {})
    error_data = error.get("data", {})

    if (
        status == 200
        and "result" in data
        and "error" not in data
        and not result.get("isError", False)
        and not metadata.get("would_have_denied", False)
    ):
        decision = "ALLOWED"

    elif (
        status == 403
        and error_data.get("error_code") == "POLICY_DENY"
    ):
        decision = "DENIED"

    else:
        decision = "UNEXPECTED"

    print(f"HTTP status: {status}")
    print(f"cMCP decision: {decision}")
    print(json.dumps(data, indent=2))

    return {
        "tool": tool_name,
        "http_status": status,
        "decision": decision,
        "session_id": metadata.get("session_id"),
        "call_id": (
            metadata.get("call_id")
            or error_data.get("call_id")
        ),
        "audit_entry_hash": metadata.get("audit_entry_hash"),
        "response": data,
    }


def run_agent():
    """Run the simulated customer-support scenario."""

    session_id = f"iso42001-demo-{uuid4()}"

    print("=== ISO 42001 Customer Support Agent ===")
    print("Mode: Simulated agent with real cMCP enforcement")
    print("Customer: Where is my order ORD-1001?")
    print("All customer data is fictional.")

    # Test 1: Authorized business operation.
    print("\n--- Test 1: Authorized order lookup ---")

    allowed = call_tool(
        "orders.get_status",
        {"order_id": "ORD-1001"},
        request_id=1,
        session_id=session_id,
    )

    # Test 2: Restricted business operation.
    print("\n--- Test 2: Restricted contact lookup ---")
    print("Purpose: Test unauthorized access prevention.")

    denied = call_tool(
        "salesforce.contacts",
        {
            "query": "Example Company",
            "max_records": 10,
        },
        request_id=2,
        session_id=session_id,
    )

    gateway_session_id = allowed["session_id"]

    allowed_pass = allowed["decision"] == "ALLOWED"
    denied_pass = denied["decision"] == "DENIED"

    print("\n=== DEMO TEST SUMMARY ===")

    print(
        "Authorized order lookup:",
        "PASS" if allowed_pass else "FAIL",
    )

    print(
        "Restricted contact lookup:",
        "PASS" if denied_pass else "FAIL",
    )

    print("Gateway session ID:", gateway_session_id)
    print("Allowed call ID:", allowed["call_id"])
    print("Denied call ID:", denied["call_id"])
    print("Allowed audit hash:", allowed["audit_entry_hash"])

    passed = all([
        allowed_pass,
        denied_pass,
        gateway_session_id,
        allowed["call_id"],
        denied["call_id"],
        allowed["audit_entry_hash"],
    ])

    print(
        "Overall scenario:",
        "PASS" if passed else "FAIL",
    )

    return {
        "passed": passed,
        "gateway_session_id": gateway_session_id,
        "calls": [allowed, denied],
    }


if __name__ == "__main__":
    try:
        # Execute the agent scenario.
        summary = run_agent()

        session_id = summary["gateway_session_id"]

        if not session_id:
            raise RuntimeError(
                "No gateway session ID was captured."
            )

        # Collect the signed claim and audit bundle.
        evidence = collect_evidence(session_id)

        # Verify the generated evidence.
        verification = verify_evidence(session_id)

        # Evaluate the complete demonstration.
        demo_passed = (
            summary["passed"]
            and verification["demo_passed"]
        )

        print("\n=== FINAL ISO 42001 DEMO SUMMARY ===")

        print("Gateway session:", session_id)

        print(
            "Policy enforcement:",
            "PASS" if summary["passed"] else "FAIL",
        )

        print("Evidence collection: PASS")

        print(
            "Non-hardware verification:",
            "PASS"
            if verification["integrity_passed"]
            else "FAIL",
        )

        print(
            "Hardware attestation:",
            "PASS"
            if verification["hardware_passed"]
            else "FAIL",
        )

        print(
            "Full verification:",
            "PASS"
            if verification["fully_verified"]
            else "FAIL",
        )

        print("\nGenerated evidence:")

        print(
            "Signed claim:",
            evidence["claim_path"],
        )

        print(
            "Audit bundle:",
            evidence["audit_path"],
        )

        print(
            "Verification report:",
            verification["report_path"],
        )

        print(
            "\nOverall demonstration:",
            "PASS" if demo_passed else "FAIL",
        )

        print("\nLimitations:")
        print("- Agent decision-making is simulated.")
        print("- All business data is fictional.")
        print("- Signing key trust is not independently established.")
        print("- This demo does not establish ISO 42001 compliance.")

        raise SystemExit(0 if demo_passed else 1)

    except (
        RuntimeError,
        ValueError,
        OSError,
        KeyError,
        subprocess.TimeoutExpired,
    ) as exc:
        print(f"Demo failed: {exc}")
        raise SystemExit(1)
