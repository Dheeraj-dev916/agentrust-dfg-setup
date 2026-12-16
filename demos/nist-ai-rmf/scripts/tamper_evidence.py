
import json
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

ORIGINAL_CLAIM = ROOT / "evidence/verification/trace-claim.json"
AUDIT_BUNDLE = ROOT / "evidence/verification/audit-bundle.json"
RESULT_FILE = ROOT / "evidence/tamper-test-results.txt"


def main():
    if not ORIGINAL_CLAIM.exists():
        raise FileNotFoundError(ORIGINAL_CLAIM)

    if not AUDIT_BUNDLE.exists():
        raise FileNotFoundError(AUDIT_BUNDLE)

    original = json.loads(ORIGINAL_CLAIM.read_text(encoding="utf-8"))

    policy_hash = original["trace"]["policy"]["bundle_hash"]
    catalog_hash = original["gateway"]["catalog"]["hash"]

    tampered = json.loads(json.dumps(original))

    # Modify a field covered by the original TRACE signature.
    original_firmware = tampered["trace"]["runtime"]["firmware_version"]
    tampered["trace"]["runtime"]["firmware_version"] = "tampered-firmware-version"
    
    print("Original firmware version:", original_firmware)
    print(
    "Tampered firmware version:",
    tampered["trace"]["runtime"]["firmware_version"],
)

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_claim = Path(temp_dir) / "tampered-trace-claim.json"

        temp_claim.write_text(
            json.dumps(tampered, indent=2) + "\n",
            encoding="utf-8",
        )

        command = [
            "cmcp",
            "verify",
            str(temp_claim),
            "--audit-bundle",
            str(AUDIT_BUNDLE),
            "--policy-hash",
            policy_hash,
            "--catalog-hash",
            catalog_hash,
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
        )

        output = result.stdout + "\n" + result.stderr

        print("\nVerifier output:")
        print(output)

        signature_failed = (
    "[cmcp verify] signature" in output.lower()
    and "fail" in output.lower()
)

        if result.returncode == 0:
            raise SystemExit(
                "FAIL: Tampered claim was accepted by the verifier."
            )

        if not signature_failed:
            raise SystemExit(
                "FAIL: Verification failed, but signature failure "
                "was not explicitly confirmed."
            )

        print("PASS: Tampered TRACE signature was rejected.")

        RESULT_FILE.write_text(
            "TRACE tamper detection test\n"
            "Result: PASS\n"
            "Modified field: trace.runtime.platform\n"
            "Original evidence: unchanged\n"
            "Verifier rejected tampered signature.\n",
            encoding="utf-8",
        )

        print("Saved:", RESULT_FILE.relative_to(ROOT))


if __name__ == "__main__":
    main()
