"""Collect audit evidence from the local cMCP gateway."""

import json
import urllib.request
import urllib.error
from pathlib import Path
from urllib.parse import quote
from uuid import UUID


GATEWAY_URL = "http://127.0.0.1:8443"
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"


def request_json(path, method="GET"):
    """Request JSON from the gateway."""

    request = urllib.request.Request(
        GATEWAY_URL + path,
        method=method,
        headers={"Accept": "application/json"},
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8")
        raise RuntimeError(
            f"Gateway returned HTTP {exc.code}: {details}"
        ) from exc

    except (urllib.error.URLError, TimeoutError) as exc:
        raise RuntimeError(
            f"Gateway connection failed: {exc}"
        ) from exc

    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "Gateway returned invalid JSON"
        ) from exc

    if isinstance(data, dict) and "error" in data:
        raise RuntimeError(f"Gateway error: {data['error']}")

    return data


def save_json(path, data):
    """Save evidence as UTF-8 JSON."""

    path.write_text(
        json.dumps(data, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Saved: {path}")


def collect_evidence(session_id):
    """Close a gateway session and export its evidence."""

    if not session_id:
        raise ValueError("Gateway session ID is required")

    session_id = str(UUID(session_id))

    session_output = OUTPUT_DIR / session_id
    session_output.mkdir(parents=True, exist_ok=True)

    encoded_id = quote(session_id, safe="")

    print("\n=== EVIDENCE COLLECTION ===")
    print(f"Gateway session: {session_id}")

    print("\nClosing gateway session...")

    claim = request_json(
        f"/sessions/{encoded_id}/close",
        method="POST",
    )

    claim_path = session_output / "agent-claim.json"
    save_json(claim_path, claim)

    print("\nExporting audit bundle...")

    audit = request_json(
        f"/audit/export?session_id={encoded_id}"
    )

    audit_path = session_output / "agent-audit.json"
    save_json(audit_path, audit)

    print("\nEvidence collection completed.")
    print("Cryptographic verification is still required.")

    return {
        "claim_path": claim_path,
        "audit_path": audit_path,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Collect cMCP session evidence"
    )

    parser.add_argument("session_id")
    args = parser.parse_args()

    try:
        collect_evidence(args.session_id)
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"Evidence collection failed: {exc}")
        raise SystemExit(1)
