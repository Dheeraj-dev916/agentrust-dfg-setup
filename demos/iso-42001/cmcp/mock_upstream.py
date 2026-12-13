
"""Local mock MCP server for the ISO 42001 demonstration.

All customer and order information is fictional.
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


CATALOG_PATH = Path(__file__).resolve().parent / "catalog.json"

CATALOG = json.loads(
    CATALOG_PATH.read_text(encoding="utf-8")
)

ORDERS = {
    "ORD-1001": {
        "order_id": "ORD-1001",
        "status": "Shipped",
        "estimated_delivery": "2026-12-16",
    }
}


def list_tools():
    """Advertise the tools using MCP schema field names."""
    tools = []

    for entry in CATALOG:
        definition = entry["approved_definition"]

        tool = {
            "name": entry["tool_name"],
            "description": definition["description"],
            "inputSchema": definition["input_schema"],
        }

        if definition.get("output_schema") is not None:
            tool["outputSchema"] = definition["output_schema"]

        tools.append(tool)

    return tools


def call_tool(name, arguments):
    """Execute a fictional business tool."""

    if name == "orders.get_status":
        order_id = arguments.get("order_id")

        result = ORDERS.get(
            order_id,
            {
                "order_id": str(order_id),
                "status": "Not found",
                "estimated_delivery": "Unavailable",
            },
        )

    elif name == "salesforce.contacts":
        result = {
            "contacts": [
                {
                    "name": "Example Customer",
                    "email": "customer@example.com",
                }
            ],
            "total_count": 1,
        }

    else:
        raise ValueError(f"Unknown tool: {name}")

    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps(result),
            }
        ],
        "structuredContent": result,
        "isError": False,
    }


class MCPHandler(BaseHTTPRequestHandler):

    def send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        request_id = None

        try:
            length = int(self.headers.get("Content-Length", 0))
            request = json.loads(self.rfile.read(length))

            request_id = request.get("id")
            method = request.get("method")
            params = request.get("params", {})

            if method == "initialize":
                result = {
                    "protocolVersion": params.get(
                        "protocolVersion", "2025-03-26"
                    ),
                    "capabilities": {"tools": {}},
                    "serverInfo": {
                        "name": "iso42001-mock-server",
                        "version": "1.0.0",
                    },
                }

            elif method == "notifications/initialized":
                self.send_response(202)
                self.end_headers()
                return

            elif method == "ping":
                result = {}

            elif method == "tools/list":
                result = {"tools": list_tools()}

            elif method == "tools/call":
                name = params.get("name")
                arguments = params.get("arguments", {})

                print(f"Executing mock tool: {name}", flush=True)

                result = call_tool(name, arguments)

            else:
                self.send_json({
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32601,
                        "message": "Method not found",
                    },
                })
                return

            self.send_json({
                "jsonrpc": "2.0",
                "id": request_id,
                "result": result,
            })

        except Exception as exc:
            self.send_json({
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32603,
                    "message": str(exc),
                },
            })


def main():
    server = HTTPServer(("127.0.0.1", 9001), MCPHandler)

    print("Mock MCP server listening on 127.0.0.1:9001")
    print("All data is fictional.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nMock server stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
