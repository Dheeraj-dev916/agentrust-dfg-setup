"""Simulated Art. 17 erasure lifecycle CLI and helper.

Note: Identity verification and Art. 19 recipient notification are explicitly
labeled mock placeholders. Retained HMAC-pseudonymised audit records remain
personal data to anyone holding the key (not anonymised).
"""

import argparse
import json
import logging
from pathlib import Path

from audit_log import LOG_PATH, ROOT, configure_logging, load_keys
from gateway import Gateway
from memory_store import MemoryStore

logger = logging.getLogger("gdpr_demo.erasure_request")


def execute_erasure(
    gateway,
    customer_id,
    approved_by,
    output=None,
    *,
    identity_verified=True,
    eligible=True,
):
    report_dir = Path(output) if output is not None else gateway.log_path.parent
    receipt, decisions, message = gateway.erasure_request(
        customer_id,
        approved_by,
        report_dir=report_dir,
        identity_verified=identity_verified,
        eligible=eligible,
    )
    if receipt is None:
        raise ValueError(message or "Erasure request denied")
    return receipt, decisions, message


def main():
    configure_logging()
    parser = argparse.ArgumentParser(description="Execute a simulated Art. 17 erasure request.")
    parser.add_argument("--customer", required=True)
    parser.add_argument("--approved-by", required=True)
    parser.add_argument(
        "--unverified-identity",
        action="store_true",
        help="Simulate a failed mock identity/authority verification check.",
    )
    args = parser.parse_args()
    if not args.approved_by.strip():
        parser.error("--approved-by must identify the approver")
    output = ROOT / "out"
    try:
        keys = load_keys(require_env_if_exists=LOG_PATH)
        gateway = Gateway(
            officer=True,
            purpose="subject_erasure",
            keys=keys,
            memory_store=MemoryStore(output / "memory_store.json"),
        )
        receipt, _, message = execute_erasure(
            gateway,
            args.customer,
            args.approved_by,
            output=output,
            identity_verified=not args.unverified_identity,
        )
    except ValueError as error:
        logger.error("%s", error)
        parser.error(str(error))

    summary = {key: value for key, value in receipt.items() if key != "snapshot"}
    if receipt["status"] == "erased":
        logger.info("Erasure receipt:\n%s", json.dumps(summary, indent=2))
        return 0
    logger.warning("%s\n%s", message, json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
