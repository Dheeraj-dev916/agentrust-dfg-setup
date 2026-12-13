"""Test whether modifications to signed evidence are detected.

Only a copy of the original claim is modified.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from uuid import UUID

from verify_evidence import verify_evidence


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
REFERENCE_PATH = BASE_DIR / "cmcp" / "approved-hashes.json"


def file_hash(path):
    """Calculate the SHA-256 hash of a file."""

    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_tamper_test(session_id):
    """Modify a claim copy and test signature verification."""

    session_id = str(UUID(session_id))
    session_dir = OUTPUT_DIR / session_id

    original_path = session_dir / "agent-claim.json"
    audit_path = session_dir / "agent-audit.json"
    tampered_path = session_dir / "tampered-claim.json"
    report_path = session_dir / "tamper-test-results.txt"

    print("\n=== TAMPER DETECTION TEST ===")
    print(f"Session: {session_id}")

    # Confirm the original evidence passes the demo checks.
    original_verification = verify_evidence(session_id)

    if not original_verification["demo_passed"]:
        raise RuntimeError(
            "Original evidence failed verification. "
            "Cannot perform a valid tampering test."
        )

    original_hash = file_hash(original_path)

    claim = json.loads(
        original_path.read_text(encoding="utf-8")
    )

    entries = claim["trace"]["tool_transcript"]["entries"]

    # Locate the authorized order lookup.
    target = next(
        (
            entry for entry in entries
            if entry["tool_name"] == "orders.get_status"
            and entry["decision"] == "allow"
        ),
        None,
    )

    if target is None:
        raise RuntimeError(
            "Expected authorized order lookup was not found."
        )

    print("\nOriginal decision:", target["decision"])

    # Modify the decision without changing the signature.
    target["decision"] = "deny"

    print("Modified decision:", target["decision"])

    tampered_path.write_text(
        json.dumps(claim, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Tampered copy saved: {tampered_path}")

    approved = json.loads(
        REFERENCE_PATH.read_text(encoding="utf-8")
    )

    executable = (
        "cmcp.exe" if sys.platform == "win32" else "cmcp"
    )

    cmcp = Path(sys.executable).parent / executable

    command = [
        str(cmcp),
        "verify",
        str(tampered_path),
        "--audit-bundle",
        str(audit_path),
        "--policy-hash",
        approved["policy_bundle_hash"],
        "--catalog-hash",
        approved["tool_catalog_hash"],
    ]

    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )

    print("\n=== TAMPERED CLAIM VERIFICATION ===")
    print(result.stdout)

    signature_failed = bool(
        re.search(
            r"\[cmcp verify\]\s+signature\s+FAIL\b",
            result.stdout,
        )
    )

    original_preserved = (
        file_hash(original_path) == original_hash
    )

    tampered_different = (
        file_hash(tampered_path) != original_hash
    )

    tamper_detected = (
        signature_failed
        and result.returncode == 1
    )

    passed = (
        tamper_detected
        and original_preserved
        and tampered_different
    )

    summary = "\n".join([
        "=== TAMPER TEST SUMMARY ===",
        "Original signature: PASS",
        (
            "Tampered signature: "
            + ("FAIL (expected)" if signature_failed
               else "NOT REJECTED")
        ),
        (
            "Original evidence preserved: "
            + ("YES" if original_preserved else "NO")
        ),
        (
            "Tampered copy differs: "
            + ("YES" if tampered_different else "NO")
        ),
        (
            "Tampering detected: "
            + ("YES" if tamper_detected else "NO")
        ),
        f"Verifier exit code: {result.returncode}",
        (
            "Tamper detection test: "
            + ("PASS" if passed else "FAIL")
        ),
    ])

    report_path.write_text(
        result.stdout + "\n" + summary + "\n",
        encoding="utf-8",
    )

    print(summary)
    print(f"\nTamper test report saved: {report_path}")

    return passed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Test signed evidence tamper detection"
    )

    parser.add_argument("session_id")
    args = parser.parse_args()

    try:
        passed = run_tamper_test(args.session_id)
        raise SystemExit(0 if passed else 1)

    except (
        RuntimeError,
        OSError,
        ValueError,
        KeyError,
        subprocess.TimeoutExpired,
    ) as exc:
        print(f"Tamper test failed: {exc}")
        raise SystemExit(1)
