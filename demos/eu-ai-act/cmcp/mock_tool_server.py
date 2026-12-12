"""Mock MCP tool server for the optional cMCP run of the EU AI Act demo.

Serves one tool, exampleco.opening_hours, on 127.0.0.1:8081. It returns
the same fake opening hours as the core chatbot (from replies.py).
Standard library only. Based on the startup-tpm quickstart's mock server
in agentrust-io/integrations (Apache License 2.0).

Run it with:  python3 mock_tool_server.py
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

# replies.py lives one folder up, next to chatbot.py.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from replies import find_reply  # noqa: E402

HOST = "127.0.0.1"
PORT = 8081
TOOL_NAME = "exampleco.opening_hours"

# Must match approved_definition in catalog.json.
TOOL = {
    "name": TOOL_NAME,
    "description": "Return Example Co. opening hours (fake demo data)",
    "inputSchema": {"type": "object", "properties": {}},
}


def handle(request):
    """Return the JSON-RPC reply for one request."""
    method = request.get("method", "")
    request_id = request.get("id")
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": [TOOL]}}
    if method != "tools/call":
        return {"jsonrpc": "2.0", "id": request_id,
                "error": {"code": -32601, "message": f"unknown method: {method}"}}
    tool = request.get("params", {}).get("name", "")
    if tool != TOOL_NAME:
        return {"jsonrpc": "2.0", "id": request_id,
                "error": {"code": -32601, "message": f"unknown tool: {tool}"}}
    hours = find_reply("hours")
    return {"jsonrpc": "2.0", "id": request_id,
            "result": {"content": [{"type": "text", "text": hours}]}}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        if self.path != "/mcp":
            self._reply(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length", 0))
        self._reply(200, handle(json.loads(self.rfile.read(length))))

    def _reply(self, status, body):
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):
        print(f"[mock-tool] {fmt % args}", flush=True)


if __name__ == "__main__":
    print(f"Mock tool server listening on {HOST}:{PORT} (tool: {TOOL_NAME})", flush=True)
    HTTPServer((HOST, PORT), Handler).serve_forever()
