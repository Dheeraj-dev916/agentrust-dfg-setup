import json
import logging
from collections import Counter

from audit_log import LOG_PATH, configure_logging, load_keys
from gateway import Gateway

logger = logging.getLogger("gdpr_demo.agent")


def main(gateway=None):
    configure_logging()
    if gateway is None:
        keys = load_keys(require_env_if_exists=LOG_PATH)
        gateway = Gateway(keys=keys)
    results = [
        ("Lookup public fields", gateway.lookup_customer("C003", ["first_name", "city", "plan"])),
        ("Lookup contact fields", gateway.lookup_customer("C003", ["email", "phone"])),
        ("Lookup protected fields", gateway.lookup_customer("C003", ["national_id", "health_note"])),
        ("Search by city", gateway.search_customers("Sample Bay")),
        ("Attempt access request", gateway.access_request("C003")),
        (
            "Write mock memory note (PII scrubbing)",
            gateway.write_memory(
                "C003",
                "SESS-2026-001",
                "support_note",
                "Follow-up for Clover: reach at clover@example.com or +1-202-555-0103 about Demo Basic.",
                retention_tag="ephemeral_session",
            ),
        ),
        ("Read mock memory entries", gateway.read_memory("C003")),
        ("Attempt unauthorized erasure", gateway.erasure_request("C003")),
    ]
    counts = Counter()
    for label, (payload, decisions, message) in results:
        logger.info("\n%s\n%s", label, json.dumps(payload, indent=2))
        if message:
            if "Denied by policy" in message:
                logger.warning("%s", message)
            else:
                logger.info("%s", message)
        counts.update(decisions.values())
    logger.info("\nRequested | Allowed | Redacted | Denied")
    logger.info(
        "%9d | %7d | %8d | %6d",
        sum(counts.values()),
        counts["allow"],
        counts["redact"],
        counts["deny"],
    )
    return results


if __name__ == "__main__":
    main()
