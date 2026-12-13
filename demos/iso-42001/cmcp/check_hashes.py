import json
from pathlib import Path
from cmcp_runtime.policy.bundle import load_policy_bundle
from cmcp_runtime.catalog.loader import load_catalog

approved = {
    "policy_bundle_hash": load_policy_bundle("policies").bundle_hash,
    "tool_catalog_hash": load_catalog("catalog.json").catalog_hash,
}

Path("approved-hashes.json").write_text(
    json.dumps(approved, indent=2)
)

print(json.dumps(approved, indent=2))
