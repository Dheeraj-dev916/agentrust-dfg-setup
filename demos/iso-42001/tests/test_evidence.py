"""Integration checks for generated ISO 42001 demo evidence.

Set ISO42001_TEST_SESSION to select a recorded session.
These tests check evidence consistency, not cryptographic signatures.
"""

import json
import os
import unittest

from pathlib import Path
from uuid import UUID


BASE_DIR = Path(__file__).resolve().parents[1]


class TestEvidence(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        session_id = os.environ.get(
            "ISO42001_TEST_SESSION"
        )

        if not session_id:
            raise unittest.SkipTest(
                "Set ISO42001_TEST_SESSION to test "
                "a generated evidence package."
            )

        cls.session_id = str(UUID(session_id))

        session_dir = (
            BASE_DIR / "output" / cls.session_id
        )

        cls.claim = json.loads(
            (session_dir / "agent-claim.json")
            .read_text(encoding="utf-8")
        )

        cls.audit = json.loads(
            (session_dir / "agent-audit.json")
            .read_text(encoding="utf-8")
        )

        cls.approved = json.loads(
            (BASE_DIR / "cmcp" / "approved-hashes.json")
            .read_text(encoding="utf-8")
        )

        cls.entries = cls.audit["entries"]

    def test_session_identifiers(self):
        self.assertEqual(
            self.claim["gateway"]["session_id"],
            self.session_id,
        )

        self.assertEqual(
            self.audit["session_id"],
            self.session_id,
        )

        for entry in self.entries:
            self.assertEqual(
                entry["session_id"],
                self.session_id,
            )

    def test_session_lifecycle(self):
        self.assertEqual(len(self.entries), 4)

        self.assertEqual(
            [entry["entry_type"] for entry in self.entries],
            [
                "session_start",
                "tool_call",
                "tool_call",
                "session_end",
            ],
        )

    def test_tool_decisions(self):
        expected = [
            ("orders.get_status", "allow"),
            ("salesforce.contacts", "deny"),
        ]

        transcript = self.claim["trace"]["tool_transcript"]

        actual = [
            (entry["tool_name"], entry["decision"])
            for entry in transcript["entries"]
        ]

        self.assertEqual(actual, expected)
        self.assertEqual(transcript["call_count"], 2)

        audit_decisions = [
            (
                entry["tool_name"],
                entry["policy_decision"],
            )
            for entry in self.entries
            if entry["entry_type"] == "tool_call"
        ]

        self.assertEqual(audit_decisions, expected)

    def test_call_summary(self):
        summary = self.claim["gateway"]["call_summary"]

        self.assertEqual(summary["tool_calls_total"], 2)
        self.assertEqual(summary["tool_calls_allowed"], 1)
        self.assertEqual(summary["tool_calls_denied"], 1)
        self.assertEqual(summary["tool_calls_faulted"], 0)

    def test_reference_hashes(self):
        self.assertEqual(
            self.claim["trace"]["policy"]["bundle_hash"],
            self.approved["policy_bundle_hash"],
        )

        self.assertEqual(
            self.claim["gateway"]["catalog"]["hash"],
            self.approved["tool_catalog_hash"],
        )

        self.assertEqual(
            self.claim["trace"]["policy"]["enforcement_mode"],
            "enforce",
        )

    def test_audit_chain_links(self):
        chain = self.claim["gateway"]["audit_chain"]

        self.assertEqual(
            chain["length"],
            len(self.entries),
        )

        self.assertEqual(
            chain["root"],
            self.entries[0]["entry_hash"],
        )

        self.assertEqual(
            chain["tip"],
            self.entries[-1]["entry_hash"],
        )

        previous_hash = "genesis"

        for index, entry in enumerate(self.entries):
            self.assertEqual(
                entry["sequence_number"],
                index,
            )

            self.assertEqual(
                entry["prev_entry_hash"],
                previous_hash,
            )

            previous_hash = entry["entry_hash"]

    def test_payload_evidence(self):
        allowed = self.entries[1]
        denied = self.entries[2]

        self.assertTrue(
            allowed["request_payload_hash"]
        )

        self.assertTrue(
            allowed["response_payload_hash"]
        )

        self.assertTrue(
            denied["request_payload_hash"]
        )

        self.assertIsNone(
            denied["response_payload_hash"]
        )

        self.assertNotEqual(
            allowed["call_id"],
            denied["call_id"],
        )

        for entry in self.entries:
            self.assertEqual(
                entry["evidence_class"],
                "hash-only",
            )

    def test_signatures_present(self):
        self.assertTrue(self.claim["signature"])
        self.assertTrue(self.audit["bundle_signature"])


if __name__ == "__main__":
    unittest.main()
