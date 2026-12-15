import hashlib
import hmac
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG_PATH = ROOT / "out" / "audit.jsonl"
GENESIS = "0" * 64


def canonical(record):
    return json.dumps(record, sort_keys=True, separators=(",", ":")).encode()


def pseudonym(value, domain="subject"):
    return hmac.digest(b"dev3-demo-pseudonym-key", f"{domain}:{value}".encode(), "sha256").hex()


def signature(record_hash):
    return hmac.digest(b"dev3-demo-signing-key", record_hash.encode(), "sha256").hex()


def verify_chain(path):
    previous_hash = GENESIS
    index = 0
    try:
        with Path(path).open("rb") as log:
            for index, line in enumerate(log, 1):
                if not line.endswith(b"\n"):
                    return index
                record = json.loads(line)
                signed_hash = record.pop("hash")
                signed_signature = record.pop("signature")
                expected_hash = hashlib.sha256(canonical(record)).hexdigest()
                if (type(record["index"]) is not int or record["index"] != index
                        or record["previous_hash"] != previous_hash
                        or not hmac.compare_digest(signed_hash, expected_hash)
                        or not hmac.compare_digest(signed_signature, signature(expected_hash))):
                    return index
                previous_hash = expected_hash
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return index or 1
    return None if index else 1


def append_record(path, metadata):
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = path.read_text().splitlines() if path.exists() else []
    if lines and verify_chain(path) is not None:
        raise ValueError("Existing audit chain is broken")
    record = {
        **metadata,
        "index": len(lines) + 1,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "previous_hash": json.loads(lines[-1])["hash"] if lines else GENESIS,
    }
    record["hash"] = hashlib.sha256(canonical(record)).hexdigest()
    record["signature"] = signature(record["hash"])
    with path.open("ab") as log:
        log.write(canonical(record) + b"\n")
