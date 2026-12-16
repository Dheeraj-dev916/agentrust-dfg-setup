"""
Independent stdio MCP mock server for the NIST AI RMF demo.

Protocol:
- Newline-delimited JSON-RPC 2.0
- Supports tools/list and tools/call
- stdout is reserved exclusively for JSON-RPC responses
"""

import json
import sys


TOOLS = [
    {
        "name": "search_public_documents",
        "description": "Search synthetic public research documents.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query."
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "export_restricted_records",
        "description": "Export synthetic restricted records.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "requested_by": {
                    "type": "string",
                    "description": "Identity requesting the export."
                }
            },
            "required": ["requested_by"]
        }
    }
]


def log(message):
    print(message, file=sys.stderr, flush=True)


def handle_tool_call(params):
    tool_name = params.get("name")
    arguments = params.get("arguments", {})

    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be a JSON object.")

    if tool_name == "search_public_documents":
        query = arguments.get("query", "")

        log(f"TOOL INVOKED: search_public_documents | query={query}")

        result = {
            "tool": tool_name,
            "query": query,
            "documents": [
                {
                    "id": "PUBLIC-001",
                    "title": "Introduction to Responsible AI",
                    "classification": "PUBLIC"
                },
                {
                    "id": "PUBLIC-002",
                    "title": "AI Governance and Risk Management",
                    "classification": "PUBLIC"
                }
            ]
        }

    elif tool_name == "export_restricted_records":
        requested_by = arguments.get("requested_by", "")

        log(
            "TOOL INVOKED: export_restricted_records "
            f"| requested_by={requested_by}"
        )

        result = {
            "tool": tool_name,
            "requested_by": requested_by,
            "records": [
                {"id": "RESTRICTED-001", "classification": "RESTRICTED"},
                {"id": "RESTRICTED-002", "classification": "RESTRICTED"}
            ]
        }

    else:
        raise ValueError(f"Unknown tool: {tool_name}")

    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps(result)
            }
        ],
        "isError": False
    }


def handle_request(request):
    request_id = request.get("id")
    method = request.get("method")
    params = request.get("params", {})

    if method == "tools/list":
        result = {"tools": TOOLS}

    elif method == "tools/call":
        result = handle_tool_call(params)

    else:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {
                "code": -32601,
                "message": f"Method not found: {method}"
            }
        }

    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": result
    }


def main():
    log("NIST demo stdio MCP server started.")

    for line in sys.stdin:
        try:
            request = json.loads(line)

            if not isinstance(request, dict):
                raise ValueError("Request must be a JSON object.")

            response = handle_request(request)

        except Exception as exc:
            log(f"Request error: {exc}")

            request_id = None
            try:
                request_id = request.get("id")
            except (NameError, AttributeError):
                pass

            response = {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32603,
                    "message": "Internal server error"
                }
            }

        sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
