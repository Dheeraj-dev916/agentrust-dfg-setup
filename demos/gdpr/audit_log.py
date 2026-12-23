from dataclasses import dataclass
import hashlib
import hmac
import json
import logging
import os
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG_PATH = ROOT / "out" / "audit.jsonl"
GENESIS = "0" * 64

ENV_PSEUDONYM_KEY = "GDPR_DEMO_PSEUDONYM_KEY"
ENV_SIGNING_KEY = "GDPR_DEMO_SIGNING_KEY"
HEX_CHARS = frozenset("0123456789abcdefABCDEF")

PSEUDONYM_NOTICE = (
    "Retained HMAC-pseudonymised audit records remain personal data to anyone "
    "holding the key (not anonymised)."
)


def configure_logging(level=logging.INFO):
    root = logging.getLogger("gdpr_demo")
    if not root.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter("%(levelname)s [%(name)s] %(message)s"))
        root.addHandler(handler)
    root.setLevel(level)
    return root


def _decode_key(raw):
    text = raw.strip()
    if not text:
        raise ValueError("Key environment variable must not be empty.")
    if len(text) >= 16 and len(text) % 2 == 0 and all(ch in HEX_CHARS for ch in text):
        return bytes.fromhex(text)
    return raw.encode("utf-8")


@dataclass(frozen=True)
class SessionKeys:
    pseudonym_key: bytes
    signing_key: bytes

    @classmethod
    def generate(cls):
        return cls(
            pseudonym_key=secrets.token_bytes(32),
            signing_key=secrets.token_bytes(32),
        )


def load_keys(*, require_env_if_exists=None, env=None):
    source = os.environ if env is None else env
    pseudo_raw = source.get(ENV_PSEUDONYM_KEY)
    sign_raw = source.get(ENV_SIGNING_KEY)
    if pseudo_raw and sign_raw:
        return SessionKeys(
            pseudonym_key=_decode_key(pseudo_raw),
            signing_key=_decode_key(sign_raw),
        )
    if pseudo_raw or sign_raw:
        raise ValueError(
            f"Both {ENV_PSEUDONYM_KEY} and {ENV_SIGNING_KEY} must be set together "
            "(accepting hex strings of 16+ chars or raw UTF-8 strings)."
        )
    if require_env_if_exists is not None and Path(require_env_if_exists).exists():
        raise ValueError(
            f"Existing audit log found at {require_env_if_exists}, but "
            f"{ENV_PSEUDONYM_KEY} and {ENV_SIGNING_KEY} are not set. "
            "Set both environment variables to reuse/verify that log, remove it to start fresh, "
            "or run showcase.py for a single-session in-memory keypair."
        )
    return SessionKeys.generate()


def canonical(record):
    return json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")


def pseudonym(value, domain="subject", *, key):
    return hmac.digest(key, f"{domain}:{value}".encode("utf-8"), "sha256").hex()


def signature(record_hash, *, key):
    return hmac.digest(key, record_hash.encode("utf-8"), "sha256").hex()


def verify_chain(path, *, signing_key, expected_count=None):
    """Verify hash chaining and HMAC signatures.

    Returns ``None`` when valid, or the 1-based index of the first invalid or
    missing record. Note: clean tail truncation is only detectable when
    ``expected_count`` (an external anchor in production) is supplied.
    """
    previous_hash = GENESIS
    index = 0
    try:
        with Path(path).open("rb") as log:
            for index, line in enumerate(log, 1):
                if not line.endswith(b"\n"):
                    return index
                record = json.loads(line.decode("utf-8"))
                signed_hash = record.pop("hash")
                signed_signature = record.pop("signature")
                expected_hash = hashlib.sha256(canonical(record)).hexdigest()
                if (type(record["index"]) is not int or record["index"] != index
                        or record["previous_hash"] != previous_hash
                        or not hmac.compare_digest(signed_hash, expected_hash)
                        or not hmac.compare_digest(signed_signature, signature(expected_hash, key=signing_key))):
                    return index
                previous_hash = expected_hash
    except (OSError, ValueError, TypeError, KeyError, AttributeError, UnicodeDecodeError):
        return index or 1
    if not index:
        return 1
    if expected_count is not None and index != expected_count:
        return min(index, expected_count) + 1
    return None


def append_record(path, metadata, *, signing_key):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    if lines and verify_chain(path, signing_key=signing_key) is not None:
        raise ValueError("Existing audit chain is broken")
    record = {
        **metadata,
        "index": len(lines) + 1,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "previous_hash": json.loads(lines[-1])["hash"] if lines else GENESIS,
    }
    record["hash"] = hashlib.sha256(canonical(record)).hexdigest()
    record["signature"] = signature(record["hash"], key=signing_key)
    with path.open("ab") as log:
        log.write(canonical(record) + b"\n")
    return record


class AuditLog:
    def __init__(self, path=LOG_PATH, *, keys=None):
        self.path = Path(path)
        self.keys = keys if keys is not None else load_keys(require_env_if_exists=self.path)

    def pseudonym(self, value, domain="subject"):
        return pseudonym(value, domain=domain, key=self.keys.pseudonym_key)

    def signature(self, record_hash):
        return signature(record_hash, key=self.keys.signing_key)

    def verify_chain(self, expected_count=None):
        return verify_chain(self.path, signing_key=self.keys.signing_key, expected_count=expected_count)

    def append_record(self, metadata):
        return append_record(self.path, metadata, signing_key=self.keys.signing_key)

    def read_records(self):
        if not self.path.exists():
            return []
        return [
            json.loads(line)
            for line in self.path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
