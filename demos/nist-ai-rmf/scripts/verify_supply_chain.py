import hashlib
import json
import subprocess
from pathlib import Path

import agent_manifest as sdk

binding_path = Path("evidence/supply-chain-binding.json")
sbom_path = Path("evidence/sbom.cdx.json")

binding_data = json.loads(binding_path.read_text(encoding="utf-8"))
binding = sdk.SupplyChainBinding.model_validate(binding_data)

# 1. Verify Docker's locally recorded image digest.
image_name = "nist-ai-rmf-mock-mcp:0.1.0"

result = subprocess.run(
    ["docker", "image", "inspect", image_name],
    capture_output=True,
    text=True,
    check=True,
)

image = json.loads(result.stdout)[0]
repo_digests = image.get("RepoDigests") or []

expected_digest = binding.container_image_digest
recorded_digests = [
    item.split("@", 1)[1]
    for item in repo_digests
    if "@" in item
]

if expected_digest not in recorded_digests:
    raise SystemExit(
        "FAIL: Binding digest does not match Docker RepoDigests.\n"
        f"Expected: {expected_digest}\n"
        f"Found: {recorded_digests}"
    )

print("PASS: Docker RepoDigest matches supply-chain binding")

# 2. Verify the exact SBOM bytes.
sbom_bytes = sbom_path.read_bytes()
actual_sbom_hash = "sha256:" + hashlib.sha256(sbom_bytes).hexdigest()

if binding.sbom is None:
    raise SystemExit("FAIL: SBOM binding is missing")

if actual_sbom_hash != binding.sbom.sbom_hash:
    raise SystemExit(
        "FAIL: SBOM hash mismatch.\n"
        f"Expected: {binding.sbom.sbom_hash}\n"
        f"Actual:   {actual_sbom_hash}"
    )

print("PASS: SBOM SHA-256 matches supply-chain binding")

# 3. Validate the SBOM binding against the SDK model.
bom = json.loads(sbom_bytes)

sdk.Sbom.model_validate({
    "format": "cyclonedx",
    "schema_version": f"CycloneDX {bom['specVersion']}",
    "document_id": bom["serialNumber"],
    "sbom_hash": actual_sbom_hash,
    "sbom_uri": binding.sbom.sbom_uri,
})

print("PASS: SBOM binding model validation")

# 4. Validate the complete supply-chain binding.
sdk.SupplyChainBinding.model_validate(binding_data)
print("PASS: SupplyChainBinding model validation")

# 5. Report evidence that is not available.
print("\nLIMITATIONS")
print("SLSA provenance:", "NOT PROVIDED" if binding.slsa_provenance is None else "PRESENT")
print("Base image digest:", "NOT BOUND" if binding.base_image_digest is None else "BOUND")
print("MCP server bindings:", len(binding.mcp_servers))
print("cMCP runtime container digest verification: NOT IMPLEMENTED")

print("\nStandalone supply-chain evidence checks passed.")
