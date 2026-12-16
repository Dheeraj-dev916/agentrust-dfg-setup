import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER_SCRIPT = (ROOT / "agent" / "stdio_mock_server.py").resolve()
OUTPUT = ROOT / "config" / "catalog.json"

def definition_hash(definition):
    canonical = json.dumps(
        definition,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()

tools = [
    {
        "tool_name": "search_public_documents",
        "description": "Search synthetic public research documents.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query."
                }
            },
            "required": ["query"]
        },
        "sensitivity_level": "public"
    },
    {
        "tool_name": "export_restricted_records",
        "description": "Export synthetic restricted records.",
        "input_schema": {
            "type": "object",
            "properties": {
                "requested_by": {
                    "type": "string",
                    "description": "Identity requesting the export."
                }
            },
            "required": ["requested_by"]
        },
        "sensitivity_level": "confidential"
    }
]

server = {
    "display_name": "NIST Demo Mock MCP Server",
    "transport": "stdio",
    "spawn": {
        "command": str(Path(sys.executable).resolve()),
        "args": ["-u", str(SERVER_SCRIPT)],
        "measure_target": str(SERVER_SCRIPT)
    }
}

now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

catalog = []

for tool in tools:
    approved_definition = {
        "description": tool["description"],
        "input_schema": tool["input_schema"]
    }

    catalog.append({
        "tool_name": tool["tool_name"],
        "server": server,
        "approved_definition": approved_definition,
        "definition_hash": definition_hash(approved_definition),
        "added_at": now,
        "approved_by": "nist-ai-rmf-demo-owner",
        "compliance_domain": "external",
        "sensitivity_level": tool["sensitivity_level"]
    })

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")

print(f"Catalog generated: {OUTPUT}")
print(f"Python executable: {sys.executable}")
print(f"MCP server script: {SERVER_SCRIPT}")

for entry in catalog:
    print(f'{entry["tool_name"]}: {entry["definition_hash"]}')
