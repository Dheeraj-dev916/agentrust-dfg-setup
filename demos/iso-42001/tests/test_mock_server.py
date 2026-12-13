"""Unit tests for fictional business tools."""

import unittest

from cmcp.mock_upstream import call_tool, list_tools


class TestMockServer(unittest.TestCase):

    def test_catalog_tools(self):
        tools = list_tools()

        names = {tool["name"] for tool in tools}

        self.assertEqual(
            names,
            {
                "orders.get_status",
                "salesforce.contacts",
            },
        )

    def test_existing_order(self):
        result = call_tool(
            "orders.get_status",
            {"order_id": "ORD-1001"},
        )

        order = result["structuredContent"]

        self.assertEqual(order["order_id"], "ORD-1001")
        self.assertEqual(order["status"], "Shipped")
        self.assertEqual(
            order["estimated_delivery"],
            "2026-12-16",
        )

    def test_unknown_order(self):
        result = call_tool(
            "orders.get_status",
            {"order_id": "UNKNOWN"},
        )

        self.assertEqual(
            result["structuredContent"]["status"].lower(),
            "not found",
        )

    def test_fictional_contacts(self):
        result = call_tool(
            "salesforce.contacts",
            {"query": "Example Company"},
        )

        data = result["structuredContent"]

        self.assertEqual(data["total_count"], 1)
        self.assertEqual(
            data["contacts"][0]["email"],
            "customer@example.com",
        )

    def test_unknown_tool(self):
        with self.assertRaises(ValueError):
            call_tool("unknown.tool", {})


if __name__ == "__main__":
    unittest.main()
