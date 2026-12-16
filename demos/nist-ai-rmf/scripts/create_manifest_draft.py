
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from agent_manifest._canonicalize import canonical_hash
from cmcp_runtime.catalog.loader import load_catalog
from cmcp_runtime.policy.bundle import load_policy_bundle


ROOT = Path(__file__).resolve().parents[1]

CATALOG_PATH = ROOT / "config" / "catalog.json"
POLICY_PATH = ROOT / "config" / "policies"
OUTPUT_PATH = ROOT / "config" / "manifest" / "manifest-draft-config.json"

# Load the exact artifacts used by the cMCP runtime.
catalog = load_catalog(str(CATALOG_PATH))
policy_bundle = load_policy_bundle(str(POLICY_PATH))

catalog_data = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))

now = datetime.now(timezone.utc)
issued_at = now.isoformat(timespec="seconds").replace("+00:00", "Z")
expires_at = (now + timedelta(days=30)).isoformat(
    timespec="seconds"
).replace("+00:00", "Z")
bound_at = issued_at

tools = []

for item in catalog_data:
    tool_name = item["tool_name"]
    definition = item["approved_definition"]

    tools.append({
        "tool_id": f"com.agentrust.nistdemo.{tool_name}",
        "tool_name": tool_name,
        # Synthetic demo identity; this is not an issued SPIFFE SVID.
        "endpoint_id": "spiffe://agentrust-demo.local/mcp/nist-demo",
        "schema_hash": canonical_hash(definition["input_schema"]),
        "description_hash": canonical_hash(definition["description"]),
        "version": "0.1.0",
        "permission_scope": tool_name,
        "egress_destinations": [],
    })

draft_config = {
    "agent_id": "spiffe://agentrust-demo.local/agent/research-agent",
    "issuer": "spiffe://agentrust-demo.local/issuer/nist-demo",
    "issued_at": issued_at,
    "expires_at": expires_at,
    "profile": "composition-only",
    "unbound_artifacts": [
        "system_prompt",
        "model_identity",
        "rag_corpus",
        "memory_baseline",
        "decision_trace",
        "delegation_chain",
        "supply_chain",
        "hitl_record",
    ],
    "artifacts": {
        "policy_bundle": {
            "hash": policy_bundle.bundle_hash,
            "policy_language": "cedar",
            "version": "0.1.0",
            "enforcement_mode": "enforce",
            "scope": [
                "search_public_documents",
                "export_restricted_records",
            ],
            "bound_at": bound_at,
        },
        "tool_manifest": {
            "catalog_hash": catalog.catalog_hash,
            "tools": tools,
            "allow_dynamic_registration": False,
            "rug_pull_policy": "deny-and-alert",
            "bound_at": bound_at,
        },
    },
}

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH.write_text(
    json.dumps(draft_config, indent=2) + "\n",
    encoding="utf-8",
)

print("Manifest draft configuration created:", OUTPUT_PATH)
print("Policy bundle hash:", policy_bundle.bundle_hash)
print("Tool catalog hash:", catalog.catalog_hash)
print("Tools included:", len(tools))
for tool in tools:
    print(" -", tool["tool_name"])
print("Unbound artifact categories:", len(draft_config["unbound_artifacts"]))
