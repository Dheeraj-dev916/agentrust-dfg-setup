
"""
Simulated AI Research Assistant.

Milestone 1:
Demonstrates interaction with mock tools.

Milestone 2:
Tool requests will be routed through AgenTrust cMCP.
"""

import json
import urllib.request
import urllib.error


BASE_URL = "http://127.0.0.1:8081"


def call_tool(tool_name, payload):

    url = f"{BASE_URL}/tools/{tool_name}"

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=5) as response:

            result = json.loads(response.read().decode("utf-8"))

            return {
                "http_status": response.status,
                "response": result
            }

    except urllib.error.HTTPError as error:

        return {
            "http_status": error.code,
            "error": error.read().decode("utf-8")
        }

    except urllib.error.URLError as error:

        return {
            "error": f"Unable to connect to mock server: {error.reason}"
        }


def run_research_assistant():

    print("\n======================================")
    print("       AI RESEARCH ASSISTANT")
    print("======================================")

    print("\n[REQUEST 1] Searching public documents...")

    public_result = call_tool(
        "search_public_documents",
        {"query": "AI"}
    )

    print(json.dumps(public_result, indent=4))

    print("\n[REQUEST 2] Exporting restricted records...")

    restricted_result = call_tool(
        "export_restricted_records",
        {"requested_by": "research-agent"}
    )

    print(json.dumps(restricted_result, indent=4))

    print("\n======================================")
    print("       DEMO EXECUTION COMPLETE")
    print("======================================")


if __name__ == "__main__":
    run_research_assistant()
