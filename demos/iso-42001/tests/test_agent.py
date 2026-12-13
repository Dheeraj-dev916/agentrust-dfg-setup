"""Unit tests for the ISO 42001 demonstration agent."""

import io
import json
import unittest
import urllib.error

from unittest.mock import MagicMock, patch

from agent import call_tool


class TestAgent(unittest.TestCase):

    def test_authorized_order_lookup(self):
        response = MagicMock()
        response.status = 200

        response.read.return_value = json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps({
                            "order_id": "ORD-1001",
                            "status": "Shipped",
                            "estimated_delivery": "2026-12-16",
                        }),
                    }
                ],
                "_cmcp": {
                    "session_id": "test-session",
                    "call_id": "test-call",
                    "audit_entry_hash": "test-hash",
                    "would_have_denied": False,
                },
            },
        }).encode("utf-8")

        with patch("agent.urllib.request.urlopen") as mocked:
            mocked.return_value.__enter__.return_value = response

            result = call_tool(
                "orders.get_status",
                {"order_id": "ORD-1001"},
                1,
                "test-session",
            )

        self.assertEqual(result["decision"], "ALLOWED")
        self.assertEqual(result["http_status"], 200)
        self.assertEqual(result["session_id"], "test-session")
        self.assertEqual(result["call_id"], "test-call")
        self.assertEqual(result["audit_entry_hash"], "test-hash")

        order = json.loads(
            result["response"]["result"]["content"][0]["text"]
        )

        self.assertEqual(order["order_id"], "ORD-1001")
        self.assertEqual(order["status"], "Shipped")

    def test_restricted_contact_lookup(self):
        body = json.dumps({
            "jsonrpc": "2.0",
            "id": 2,
            "error": {
                "code": -32000,
                "message": "Request denied by policy",
                "data": {
                    "error_code": "POLICY_DENY",
                    "call_id": "denied-call",
                },
            },
        }).encode("utf-8")

        error = urllib.error.HTTPError(
            url="http://127.0.0.1:8443/mcp",
            code=403,
            msg="Forbidden",
            hdrs=None,
            fp=io.BytesIO(body),
        )

        with patch(
            "agent.urllib.request.urlopen",
            side_effect=error,
        ):
            result = call_tool(
                "salesforce.contacts",
                {"query": "Example Company"},
                2,
                "test-session",
            )

        self.assertEqual(result["decision"], "DENIED")
        self.assertEqual(result["http_status"], 403)
        self.assertEqual(result["call_id"], "denied-call")

    def test_connection_failure(self):
        with patch(
            "agent.urllib.request.urlopen",
            side_effect=urllib.error.URLError(
                "Connection refused"
            ),
        ):
            with self.assertRaises(RuntimeError):
                call_tool(
                    "orders.get_status",
                    {"order_id": "ORD-1001"},
                    1,
                    "test-session",
                )

    def test_monitor_only_is_not_allowed(self):
        response = MagicMock()
        response.status = 200

        response.read.return_value = json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "_cmcp": {
                    "would_have_denied": True,
                },
            },
        }).encode("utf-8")

        with patch("agent.urllib.request.urlopen") as mocked:
            mocked.return_value.__enter__.return_value = response

            result = call_tool(
                "orders.get_status",
                {"order_id": "ORD-1001"},
                1,
                "test-session",
            )

        self.assertEqual(result["decision"], "UNEXPECTED")

    def test_invalid_json_response(self):
        response = MagicMock()
        response.status = 200
        response.read.return_value = b"invalid JSON"

        with patch("agent.urllib.request.urlopen") as mocked:
            mocked.return_value.__enter__.return_value = response

            with self.assertRaises(RuntimeError):
                call_tool(
                    "orders.get_status",
                    {"order_id": "ORD-1001"},
                    1,
                    "test-session",
                )


if __name__ == "__main__":
    unittest.main()
