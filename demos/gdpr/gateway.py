"""Simulated policy-enforcing gateway for tool calls, memory, access, and erasure.

Note: This module uses pure Python stdlib to simulate AgenTrust boundary controls
locally. Caller role/purpose are declared in-process, and nothing in Python
prevents direct OS-level reads of ``data/customers.json``.
"""

import hashlib
import json
import logging
from pathlib import Path

from audit_log import AuditLog, LOG_PATH, PSEUDONYM_NOTICE, ROOT
from memory_store import MEMORY_PATH, MemoryStore

CUSTOMERS_PATH = ROOT / "data" / "customers.json"
logger = logging.getLogger("gdpr_demo.gateway")


def mask(field, value):
    text = str(value)
    if field == "email":
        local, sep, domain = text.partition("@")
        if sep:
            return f"{local[:1]}***@{domain}"
    if len(text) <= 4:
        return "***"
    return f"***{text[-4:]}"


def _role_matches(rule_list, role, purpose):
    return any(entry["role"] == role and entry["purpose"] == purpose for entry in rule_list)


def _purge_subject_reports(report_dir, customer_id, subject_pseudo):
    report_dir = Path(report_dir)
    if not report_dir.exists():
        return []
    targets = set()
    for path in report_dir.glob(f"access_report_{subject_pseudo}.*"):
        targets.add(path)
    for json_path in report_dir.glob("access_report_*.json"):
        try:
            payload = json.loads(json_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if payload.get("data_copy", {}).get("customer_id") == customer_id:
            targets.add(json_path)
            md_path = json_path.with_suffix(".md")
            if md_path.exists():
                targets.add(md_path)
    deleted = []
    for path in sorted(targets):
        path.unlink(missing_ok=True)
        deleted.append(path.name)
    return deleted


class Gateway:
    def __init__(
        self,
        *,
        log_path=LOG_PATH,
        officer=False,
        role=None,
        purpose=None,
        agent_id=None,
        keys=None,
        audit_log=None,
        memory_store=None,
    ):
        policy_bytes = (ROOT / "policy.json").read_bytes()
        self.policy = json.loads(policy_bytes.decode("utf-8"))
        self.policy_hash = hashlib.sha256(policy_bytes).hexdigest()
        self.customers = json.loads(CUSTOMERS_PATH.read_text(encoding="utf-8"))

        if audit_log is not None:
            self.audit_log = audit_log
        else:
            self.audit_log = AuditLog(path=log_path, keys=keys)
        self.log_path = self.audit_log.path

        if memory_store is not None:
            self.memory_store = memory_store
        elif self.log_path == LOG_PATH:
            self.memory_store = MemoryStore(path=MEMORY_PATH)
        else:
            self.memory_store = MemoryStore(path=self.log_path.parent / "memory_store.json")

        default_role, default_purpose, default_agent = (
            ("privacy_officer", "subject_access", "demo-officer")
            if officer else ("support_agent", "customer_support", "demo-agent")
        )
        self.role = role or default_role
        self.purpose = purpose or default_purpose
        self.agent_id = agent_id or default_agent

    def pseudonym(self, value, domain="subject"):
        return self.audit_log.pseudonym(value, domain=domain)

    def _find_customer(self, customer_id):
        return [row for row in self.customers if row["customer_id"] == customer_id]

    def _append_audit(self, record):
        record.setdefault("agent_id", self.agent_id)
        record.setdefault("role", self.role)
        record.setdefault("purpose", self.purpose)
        record.setdefault("policy_bundle_hash", self.policy_hash)
        return self.audit_log.append_record(record)

    def lookup_customer(self, customer_id, fields):
        matches = self._find_customer(customer_id)
        return self._evaluate("lookup_customer", fields, matches, [customer_id])

    def search_customers(self, city):
        matches = [row for row in self.customers if row["city"] == city]
        fields = [field for field, category in self.policy["fields"].items() if category == "public"]
        return self._evaluate("search_customers", fields, matches, [row["customer_id"] for row in matches])

    def access_request(self, customer_id, approved_by=""):
        matches = self._find_customer(customer_id)
        access = self.policy["access_request"]
        access_allowed = (
            self.role == access["role"]
            and self.purpose == access["purpose"]
            and access["require_human_approval"]
            and bool(approved_by.strip())
        )
        if access_allowed and not matches:
            logger.warning("Authorized access_request skipped: customer_id not found (%s); no allow audit record written.", customer_id)
            return [], {}, f"Customer not found: {customer_id}"
        return self._evaluate("access_request", self.policy["fields"], matches, [customer_id], approved_by)

    def write_memory(
        self,
        subject_id,
        session_id,
        source,
        content,
        retention_tag="ephemeral_session",
        memory_id=None,
    ):
        memory_policy = self.policy["memory"]
        allowed = (
            "write_memory" in memory_policy["tools"]
            and _role_matches(memory_policy["write_roles"], self.role, self.purpose)
        )
        if not allowed:
            logger.warning("Policy denied write_memory for role=%s purpose=%s.", self.role, self.purpose)
            self._append_audit({
                "tool": "write_memory",
                "subject_ids": [self.pseudonym(subject_id)],
                "requested_fields": ["content"],
                "decisions": {"content": self.policy["default"]},
            })
            return None, {"content": self.policy["default"]}, (
                "Denied by policy: write_memory is not authorized for this role/purpose."
            )

        entry, redacted_kinds = self.memory_store.write_entry(
            subject_id=subject_id,
            session_id=session_id,
            source=source,
            content=content,
            retention_tag=retention_tag,
            memory_id=memory_id,
        )
        decision = "redact" if redacted_kinds else "allow"
        record = {
            "tool": "write_memory",
            "subject_ids": [self.pseudonym(subject_id)],
            "requested_fields": ["content"],
            "decisions": {"content": decision},
            "memory_ids": [entry["memory_id"]],
            "retention_tag": retention_tag,
        }
        if redacted_kinds:
            record["scrubbed_categories"] = redacted_kinds
        self._append_audit(record)
        message = (
            f"Scrubbed synthetic PII before storing memory: {', '.join(redacted_kinds)}"
            if redacted_kinds else ""
        )
        return entry, {"content": decision}, message

    def read_memory(self, subject_id=None):
        memory_policy = self.policy["memory"]
        allowed = (
            "read_memory" in memory_policy["tools"]
            and _role_matches(memory_policy["read_roles"], self.role, self.purpose)
        )
        subject_ids = [self.pseudonym(subject_id)] if subject_id is not None else []
        if not allowed:
            logger.warning("Policy denied read_memory for role=%s purpose=%s.", self.role, self.purpose)
            self._append_audit({
                "tool": "read_memory",
                "subject_ids": subject_ids,
                "requested_fields": ["content"],
                "decisions": {"content": self.policy["default"]},
            })
            return [], {"content": self.policy["default"]}, (
                "Denied by policy: read_memory is not authorized for this role/purpose."
            )

        entries = self.memory_store.read_entries(subject_id=subject_id)
        if subject_id is None:
            subject_ids = [self.pseudonym(sid) for sid in sorted({e["subject_id"] for e in entries})]
        self._append_audit({
            "tool": "read_memory",
            "subject_ids": subject_ids,
            "requested_fields": ["content"],
            "decisions": {"content": "allow"},
            "memory_ids": [entry["memory_id"] for entry in entries],
        })
        return entries, {"content": "allow"}, ""

    def erasure_request(
        self,
        customer_id,
        approved_by="",
        *,
        report_dir=None,
        identity_verified=True,
        eligible=True,
    ):
        erasure_policy = self.policy["erasure_request"]
        authorized = (
            self.role == erasure_policy["role"]
            and self.purpose == erasure_policy["purpose"]
            and erasure_policy["require_human_approval"]
            and bool(approved_by.strip())
        )
        subject_pseudo = self.pseudonym(customer_id)
        if not authorized:
            message = (
                "Denied by policy: erasure requests require the privacy_officer role, "
                "subject_erasure purpose, and recorded human approval."
            )
            logger.warning("Policy denied erasure_request for role=%s purpose=%s.", self.role, self.purpose)
            self._append_audit({
                "tool": "erasure_request",
                "subject_ids": [subject_pseudo],
                "requested_fields": ["erasure"],
                "decisions": {"erasure": self.policy["default"]},
                "status": "denied",
            })
            return None, {"erasure": self.policy["default"]}, message

        matches = self._find_customer(customer_id)
        if not matches:
            logger.warning("Authorized erasure_request skipped: customer_id not found (%s); no allow audit record written.", customer_id)
            return None, {}, f"Customer not found: {customer_id}"

        approver_pseudo = self.pseudonym(approved_by.strip(), "approver")
        if not identity_verified:
            message = "Mock identity/authority verification failed; erasure halted."
            logger.warning(message)
            self._append_audit({
                "tool": "erasure_request",
                "subject_ids": [subject_pseudo],
                "requested_fields": ["erasure"],
                "decisions": {"erasure": "deny"},
                "human_approval": {"approver_id": approver_pseudo},
                "status": "rejected_identity",
            })
            return {
                "subject_pseudonym": subject_pseudo,
                "status": "rejected_identity",
                "identity_check": "mock_placeholder_failed",
                "purged_memory_ids": [],
                "purged_report_files": [],
                "art_19_notification": {
                    "status": "not_applicable",
                    "note": "No erasure executed because mock identity check failed.",
                },
                "pseudonym_notice": PSEUDONYM_NOTICE,
            }, {"erasure": "deny"}, message

        hold_tags = set(erasure_policy.get("hold_retention_tags", ()))
        subject_entries = self.memory_store.snapshot_subject(customer_id)
        active_hold_tags = sorted({
            entry.get("retention_tag", "")
            for entry in subject_entries
            if not entry.get("erased", False) and entry.get("retention_tag", "") in hold_tags
        })
        if not eligible or active_hold_tags:
            reason = (
                f"Art. 17(3) retention exception active ({', '.join(active_hold_tags)})"
                if active_hold_tags else "Art. 17(1) erasure eligibility check did not pass"
            )
            status = "retained_legal_hold" if active_hold_tags else "ineligible"
            message = f"Erasure blocked: {reason}. Records retained."
            logger.warning("%s (subject_pseudonym=%s)", message, subject_pseudo[:12])
            self._append_audit({
                "tool": "erasure_request",
                "subject_ids": [subject_pseudo],
                "requested_fields": ["erasure"],
                "decisions": {"erasure": "deny"},
                "human_approval": {"approver_id": approver_pseudo},
                "status": status,
                "held_retention_tags": active_hold_tags,
                "memory_ids": [entry["memory_id"] for entry in subject_entries],
                "pseudonym_notice": PSEUDONYM_NOTICE,
            })
            return {
                "subject_pseudonym": subject_pseudo,
                "status": status,
                "identity_check": "mock_placeholder_passed",
                "eligibility_check": reason,
                "held_retention_tags": active_hold_tags,
                "retained_memory_ids": [entry["memory_id"] for entry in subject_entries],
                "purged_memory_ids": [],
                "purged_report_files": [],
                "art_19_notification": {
                    "status": "not_applicable",
                    "note": "No erasure executed; downstream notification not triggered.",
                },
                "pseudonym_notice": PSEUDONYM_NOTICE,
            }, {"erasure": "deny"}, message

        snapshot = {
            "customer_id": customer_id,
            "subject_pseudonym": subject_pseudo,
            "customer": dict(matches[0]),
            "memory_entries": subject_entries,
        }
        purged_memory_ids = self.memory_store.erase_subject(customer_id)
        target_report_dir = Path(report_dir) if report_dir is not None else self.log_path.parent
        purged_report_files = _purge_subject_reports(target_report_dir, customer_id, subject_pseudo)

        art_19_event = {
            "status": "placeholder_not_sent",
            "note": (
                "Mock Art. 19 recipient-notification placeholder: controller must notify "
                "downstream recipients of erasure (not automated in this demo)."
            ),
        }
        logger.info(
            "Art. 19 recipient-notification placeholder logged for subject_pseudonym=%s.",
            subject_pseudo[:12],
        )

        self._append_audit({
            "tool": "erasure_request",
            "subject_ids": [subject_pseudo],
            "requested_fields": ["erasure"],
            "decisions": {"erasure": "allow"},
            "human_approval": {"approver_id": approver_pseudo},
            "status": "erased",
            "identity_check": "mock_placeholder_passed",
            "purged_memory_ids": purged_memory_ids,
            "purged_report_count": len(purged_report_files),
            "art_19_notification": art_19_event["status"],
            "pseudonym_notice": PSEUDONYM_NOTICE,
        })
        receipt = {
            "subject_pseudonym": subject_pseudo,
            "status": "erased",
            "identity_check": "mock_placeholder_passed",
            "eligibility_check": "Art. 17(1) eligible; no Art. 17(3) retention tags found",
            "purged_memory_ids": purged_memory_ids,
            "purged_report_files": purged_report_files,
            "cache_evicted": True,
            "fixture_note": (
                "Static fixture data/customers.json is left intact for demo repeatability; "
                "out/memory_store.json, the simulated cache, and matching out/access_report_* files were purged."
            ),
            "art_19_notification": art_19_event,
            "residual_layers_note": "Backups, immutable audit chains, and trained model weights are outside runtime erasure.",
            "pseudonym_notice": PSEUDONYM_NOTICE,
            "snapshot": snapshot,
        }
        return receipt, {"erasure": "allow"}, ""

    def _evaluate(self, tool, fields, matches, subject_ids, approved_by=""):
        support = self.policy["support"]
        access = self.policy["access_request"]
        support_allowed = (
            tool in support["tools"]
            and self.role == support["role"]
            and self.purpose == support["purpose"]
        )
        access_allowed = (
            tool == "access_request"
            and self.role == access["role"]
            and self.purpose == access["purpose"]
            and access["require_human_approval"]
            and bool(approved_by.strip())
        )
        decisions = {}
        for field in fields:
            category = self.policy["fields"].get(field)
            decision = self.policy["default"]
            if category and (access_allowed or (support_allowed and category == support["allow_classification"])):
                decision = "allow"
            elif support_allowed and category == "personal" and field in support["redact_fields"]:
                decision = "redact"
            decisions[field] = decision

        safe_decisions = {
            field if field in self.policy["fields"] else f"unknown_field_{position}": decision
            for position, (field, decision) in enumerate(decisions.items(), 1)
        }
        record = {
            "subject_ids": [self.pseudonym(value) for value in subject_ids],
            "requested_fields": list(safe_decisions),
            "decisions": safe_decisions,
            "tool": tool,
        }
        if access_allowed:
            record["human_approval"] = {"approver_id": self.pseudonym(approved_by.strip(), "approver")}
        self._append_audit(record)

        rows = [
            {field: row[field] if decision == "allow" else mask(field, row[field])
             for field, decision in decisions.items() if decision != "deny"}
            for row in matches
        ] if any(decision != "deny" for decision in decisions.values()) else []
        denied = [field for field, decision in decisions.items() if decision == "deny"]
        message = f"Denied by policy: {', '.join(denied)}" if denied else ""
        if tool == "access_request" and not access_allowed:
            message = "Denied by policy: access requests require the privacy_officer role and recorded human approval."
        if message:
            logger.warning("%s (tool=%s)", message, tool)
        return rows, decisions, message
