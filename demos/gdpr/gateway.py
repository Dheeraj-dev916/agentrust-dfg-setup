import hashlib
import json

from audit_log import LOG_PATH, ROOT, append_record, pseudonym

CUSTOMERS_PATH = ROOT / "data" / "customers.json"


def mask(field, value):
    text = str(value)
    if field == "email":
        local, sep, domain = text.partition("@")
        if sep:
            return f"{local[:1]}***@{domain}"
    if len(text) <= 4:
        return "***"
    return f"***{text[-4:]}"


class Gateway:
    def __init__(self, *, log_path=LOG_PATH, officer=False):
        policy_bytes = (ROOT / "policy.json").read_bytes()
        self.policy = json.loads(policy_bytes)
        self.policy_hash = hashlib.sha256(policy_bytes).hexdigest()
        self.customers = json.loads(CUSTOMERS_PATH.read_text())
        self.log_path = log_path
        self.role, self.purpose, self.agent_id = (
            ("privacy_officer", "subject_access", "demo-officer")
            if officer else ("support_agent", "customer_support", "demo-agent")
        )

    def lookup_customer(self, customer_id, fields):
        matches = [row for row in self.customers if row["customer_id"] == customer_id]
        return self._evaluate("lookup_customer", fields, matches, [customer_id])

    def search_customers(self, city):
        matches = [row for row in self.customers if row["city"] == city]
        fields = [field for field, category in self.policy["fields"].items() if category == "public"]
        return self._evaluate("search_customers", fields, matches, [row["customer_id"] for row in matches])

    def access_request(self, customer_id, approved_by=""):
        matches = [row for row in self.customers if row["customer_id"] == customer_id]
        return self._evaluate("access_request", self.policy["fields"], matches, [customer_id], approved_by)

    def _evaluate(self, tool, fields, matches, subject_ids, approved_by=""):
        support = self.policy["support"]
        access = self.policy["access_request"]
        support_allowed = (tool in support["tools"] and self.role == support["role"]
                           and self.purpose == support["purpose"])
        access_allowed = (tool == "access_request" and self.role == access["role"]
                          and self.purpose == access["purpose"] and access["require_human_approval"] and bool(approved_by.strip()))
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
            "agent_id": self.agent_id, "role": self.role, "purpose": self.purpose, "tool": tool,
            "subject_ids": [pseudonym(value) for value in subject_ids],
            "requested_fields": list(safe_decisions), "decisions": safe_decisions,
            "policy_bundle_hash": self.policy_hash,
        }
        if access_allowed:
            record["human_approval"] = {"approver_id": pseudonym(approved_by.strip(), "approver")}
        append_record(self.log_path, record)

        rows = [
            {field: row[field] if decision == "allow" else mask(field, row[field])
             for field, decision in decisions.items() if decision != "deny"}
            for row in matches
        ] if any(decision != "deny" for decision in decisions.values()) else []
        denied = [field for field, decision in decisions.items() if decision == "deny"]
        message = f"Denied by policy: {', '.join(denied)}" if denied else ""
        if tool == "access_request" and not access_allowed:
            message = "Denied by policy: access requests require the privacy_officer role and recorded human approval."
        return rows, decisions, message
