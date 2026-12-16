
import json
from pathlib import Path

import agent_manifest as sdk

from cmcp_runtime.agent_manifest import (
    _trusted_keys_for_sdk,
    enforcement_mode_for_manifest,
    load_agent_manifest_document,
    load_agent_manifest_trust_anchor,
)
from cmcp_runtime.catalog.loader import load_catalog
from cmcp_runtime.config import EnforcementMode
from cmcp_runtime.policy.bundle import load_policy_bundle


ROOT = Path(__file__).resolve().parents[1]

MANIFEST_PATH = ROOT / "config" / "manifest" / "agent-manifest.signed.json"
TRUST_ANCHOR_PATH = ROOT / "config" / "manifest" / "trust-anchor.json"
POLICY_PATH = ROOT / "config" / "policies"
CATALOG_PATH = ROOT / "config" / "catalog.json"


def value_of(item):
    return getattr(item, "value", item)


def main():
    print("Loading runtime artifacts...")

    document = load_agent_manifest_document(str(MANIFEST_PATH))
    manifest = document.manifest

    trusted_keys = load_agent_manifest_trust_anchor(str(TRUST_ANCHOR_PATH))
    sdk_trusted_keys = _trusted_keys_for_sdk(trusted_keys)

    policy_bundle = load_policy_bundle(str(POLICY_PATH))
    catalog = load_catalog(str(CATALOG_PATH))

    # Use the same enforcement-mode conversion as the cMCP runtime.
    runtime_mode = EnforcementMode.ENFORCING
    manifest_mode = enforcement_mode_for_manifest(runtime_mode)

    print("Manifest ID:", manifest["manifest_id"])
    print("Policy bundle hash:", policy_bundle.bundle_hash)
    print("Catalog hash:", catalog.catalog_hash)
    print("Runtime enforcement mode:", manifest_mode)

    context = sdk.VerificationContext(
        policy_bundle_hash=policy_bundle.bundle_hash,
        tool_catalog_hash=catalog.catalog_hash,
        enforcement_mode=manifest_mode,
        trusted_keys=sdk_trusted_keys,
        strict_artifact_verification=False,
        container_image_digest=(
    "sha256:60170755acb509f73106526cb326a3c7e24815acc3489702837fd428b2480e32"
),
    )

    result = sdk.verify_manifest(
        manifest,
        context,
        sdk.RevocationStore(),
    )

    fields = result.fields_verified

    checks = {
        "Ed25519 signature": result.signature_verified is True,
        "Policy bundle binding": value_of(fields.policy_bundle) == "MATCH",
        "Tool catalog binding": value_of(fields.tool_manifest) == "MATCH",
        "Enforcement mode": not any(
            str(detail.field) == "policy_bundle.enforcement_mode"
            for detail in result.mismatch_details
        ),
    }

    print("\nINDIVIDUAL CHECKS")
    for name, passed in checks.items():
        print(f"{name}: {'PASS' if passed else 'FAIL'}")

    print("\nSDK FIELD RESULTS")
    print("Policy bundle:", value_of(fields.policy_bundle))
    print("Tool manifest:", value_of(fields.tool_manifest))

    print("\nOVERALL SDK RESULT:", value_of(result.result))
    print("Transparency verified:", result.transparency_verified)
    print("Attestation verified:", result.attestation_verified)

    if result.warnings:
        print("\nSDK WARNINGS")
        for warning in result.warnings:
            print("-", warning)

    if result.mismatch_details:
        print("\nMISMATCH DETAILS")
        for detail in result.mismatch_details:
            print("-", detail)

    print("\nINTERPRETATION")
    if all(checks.values()):
        print("Signature and runtime policy/catalog bindings passed.")
    else:
        print("One or more required checks failed.")

    print(
        "Overall profile status remains",
        value_of(result.result),
        "and must not be reported as fully verified.",
    )

    print(
    "Supply-chain binding:",
    result.fields_verified.supply_chain.value
    if hasattr(result.fields_verified.supply_chain, "value")
    else result.fields_verified.supply_chain
)

    # A composition-only result is expected to be INCOMPLETE.
    # The script exits unsuccessfully only if a required individual check fails.
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
