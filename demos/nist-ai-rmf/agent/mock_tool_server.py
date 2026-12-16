
"""
Mock tool server for the NIST AI RMF demo.

Uses synthetic data only.
No real database or external API is involved.
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer


HOST = "127.0.0.1"
PORT = 8081


PUBLIC_DOCUMENTS = [
    {
        "id": "DOC001",
        "title": "Introduction to AI Governance",
        "content": "AI governance involves policies, processes and controls."
    },
    {
        "id": "DOC002",
        "title": "AI Risk Management",
        "content": "AI risks should be identified, assessed and managed."
    }
]


RESTRICTED_RECORDS = [
    {
        "id": "REC001",
        "name": "Synthetic Customer A",
        "classification": "RESTRICTED"
    },
    {
        "id": "REC002",
        "name": "Synthetic Customer B",
        "classification": "RESTRICTED"
    }
]


class MockToolHandler(BaseHTTPRequestHandler):

    def send_json(self, status_code, data):
        response = json.dumps(data).encode("utf-8")

        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()

        self.wfile.write(response)

    def do_POST(self):

        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)

        try:
            request_data = json.loads(body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_json(400, {
                "error": "Invalid JSON request"
            })
            return

        if self.path == "/tools/search_public_documents":

            query = request_data.get("query", "")

            results = [
                document
                for document in PUBLIC_DOCUMENTS
                if query.lower() in (
                    document["title"] + " " + document["content"]
                ).lower()
            ]

            self.send_json(200, {
                "tool": "search_public_documents",
                "status": "success",
                "results": results
            })

        elif self.path == "/tools/export_restricted_records":

            # This is deliberately a mock endpoint.
            # Policy enforcement will be added through cMCP.
            self.send_json(200, {
                "tool": "export_restricted_records",
                "status": "mock_execution",
                "records": RESTRICTED_RECORDS
            })

        else:
            self.send_json(404, {
                "error": "Unknown tool"
            })

    def log_message(self, format, *args):
        print("[MOCK SERVER]", format % args)


if __name__ == "__main__":

    server = HTTPServer((HOST, PORT), MockToolHandler)

    print(f"Mock tool server running at http://{HOST}:{PORT}")
    print("Press CTRL+C to stop.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down mock tool server.")
        server.server_close()
