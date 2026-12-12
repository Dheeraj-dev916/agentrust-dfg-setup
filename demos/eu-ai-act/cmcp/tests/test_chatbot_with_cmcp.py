"""Tests for the optional cMCP run of the EU AI Act demo.

Run them from demos/eu-ai-act with:

    python3 -m unittest discover -s cmcp/tests -v

These tests need no cmcp-runtime: a fake gateway stands in for it, and
sample_claim.json is a real record saved from a software-only dev-mode run.

The live test at the end is skipped unless you set CMCP_LIVE=1, have the
mock tool server and the runtime running, and have `cmcp` on your PATH.
"""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
CMCP_DIR = TESTS.parent
DEMO_DIR = CMCP_DIR.parent
sys.path.insert(0, str(DEMO_DIR))
sys.path.insert(0, str(CMCP_DIR))

import chatbot_with_cmcp as bot  # noqa: E402
import mock_tool_server  # noqa: E402
import tamper  # noqa: E402
from chatbot import LABEL, NOTICE  # noqa: E402

SAMPLE_CLAIM = json.loads((TESTS / "sample_claim.json").read_text())
SESSION_ID = SAMPLE_CLAIM["gateway"]["session_id"]
HOURS = "Example Co. is open Monday to Friday, 9:00 to 17:00."


class FakeGateway:
    """Answers like the cMCP Runtime does, and records each request."""

    def __init__(self, tool_reply=None):
        self.requests = []
        self.tool_reply = tool_reply or {
            "jsonrpc": "2.0", "id": 1,
            "result": {
                "content": [{"type": "text", "text": HOURS}],
                "_cmcp": {"session_id": SESSION_ID},
            },
        }

    def __call__(self, method, url, payload=None):
        self.requests.append((method, url, payload))
        if url.endswith("/mcp"):
            return self.tool_reply
        if url.endswith(f"/sessions/{SESSION_ID}/close"):
            return SAMPLE_CLAIM
        if "/audit/export" in url:
            return {"session_id": SESSION_ID, "entries": [], "bundle_signature": "x"}
        raise AssertionError(f"unexpected request {method} {url}")


class RunTests(unittest.TestCase):
    def run_bot(self, gateway):
        self.out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.out_dir)
        lines = []
        code = bot.run("http://gw", self.out_dir, gateway,
                       lambda text="": lines.append(text))
        return code, lines

    def test_notice_comes_before_the_tool_call(self):
        gateway = FakeGateway()
        events = []
        original = gateway.__call__

        def recording(method, url, payload=None):
            events.append("request")
            return original(method, url, payload)

        self.out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.out_dir)
        bot.run("http://gw", self.out_dir, recording,
                lambda text="": events.append(text))
        self.assertEqual(events[0], NOTICE)
        self.assertLess(events.index(NOTICE), events.index("request"))

    def test_reply_is_labelled_and_marked(self):
        code, lines = self.run_bot(FakeGateway())
        self.assertEqual(code, 0)
        reply = next(line for line in lines if line.startswith(LABEL))
        self.assertIn(HOURS, reply)
        self.assertIn('"ai_generated": true', reply)

    def test_calls_the_tool_through_cmcp_then_closes_the_session(self):
        gateway = FakeGateway()
        self.run_bot(gateway)
        method, url, payload = gateway.requests[0]
        self.assertEqual((method, url), ("POST", "http://gw/mcp"))
        self.assertEqual(payload["method"], "tools/call")
        self.assertEqual(payload["params"]["name"], bot.TOOL_NAME)
        self.assertEqual(gateway.requests[1][:2],
                         ("POST", f"http://gw/sessions/{SESSION_ID}/close"))
        self.assertEqual(gateway.requests[2][:2],
                         ("GET", f"http://gw/audit/export?session_id={SESSION_ID}"))

    def test_saves_the_claim_and_bundle(self):
        self.run_bot(FakeGateway())
        saved = json.loads((self.out_dir / "claim.json").read_text())
        self.assertEqual(saved, SAMPLE_CLAIM)
        self.assertTrue((self.out_dir / "bundle.json").exists())

    def test_reports_dev_mode_and_no_compliance_claim(self):
        _, lines = self.run_bot(FakeGateway())
        text = "\n".join(lines)
        self.assertIn("software-only dev mode", text)
        self.assertIn("does not show compliance", text)

    def test_tool_error_stops_with_exit_code_1(self):
        gateway = FakeGateway({"jsonrpc": "2.0", "id": 1,
                               "error": {"code": -32601, "message": "nope"}})
        code, lines = self.run_bot(gateway)
        self.assertEqual(code, 1)
        self.assertEqual(len(gateway.requests), 1)
        self.assertTrue(any("Could not use the cMCP Runtime" in line for line in lines))

    def test_missing_session_id_stops_with_exit_code_1(self):
        gateway = FakeGateway({"jsonrpc": "2.0", "id": 1,
                               "result": {"content": [{"type": "text", "text": HOURS}]}})
        code, _ = self.run_bot(gateway)
        self.assertEqual(code, 1)

    def test_gateway_not_running(self):
        code, lines = self.run_bot(
            lambda method, url, payload=None: bot.http_json(
                method, "http://127.0.0.1:9/mcp", payload, timeout=1))
        self.assertEqual(code, 1)
        self.assertTrue(any("Start the mock tool server" in line for line in lines))


class RecordTests(unittest.TestCase):
    def test_describe_record_shows_what_is_in_it(self):
        text = "\n".join(bot.describe_record(SAMPLE_CLAIM))
        self.assertIn("software-only", text)
        self.assertIn("exampleco.opening_hours -> allow", text)
        self.assertIn(SAMPLE_CLAIM["trace"]["policy"]["bundle_hash"], text)
        self.assertIn("1 total, 1 allowed, 0 denied", text)

    def test_record_holds_nothing_about_disclosure(self):
        # The point of the demo: none of what the user was shown is recorded.
        found = bot.search_disclosure(SAMPLE_CLAIM)
        self.assertEqual(set(found), set(bot.DISCLOSURE_ITEMS))
        self.assertFalse(any(found.values()), found)

    def test_search_would_find_an_item_if_it_were_there(self):
        # Guards against a search that can never find anything.
        claim = json.loads(json.dumps(SAMPLE_CLAIM))
        claim["gateway"]["note"] = LABEL
        self.assertTrue(bot.search_disclosure(claim)["the [AI-generated] label"])


class TamperTests(unittest.TestCase):
    def test_tamper_changes_only_the_call_count(self):
        changed = tamper.tamper(SAMPLE_CLAIM)
        total = SAMPLE_CLAIM["gateway"]["call_summary"]["tool_calls_total"]
        self.assertEqual(changed["gateway"]["call_summary"]["tool_calls_total"], total + 1)
        changed["gateway"]["call_summary"]["tool_calls_total"] = total
        self.assertEqual(changed, SAMPLE_CLAIM)

    def test_tamper_writes_a_copy_and_keeps_the_original(self):
        out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out_dir)
        (out_dir / "claim.json").write_text(json.dumps(SAMPLE_CLAIM))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(tamper.main(out_dir), 0)
        self.assertEqual(json.loads((out_dir / "claim.json").read_text()), SAMPLE_CLAIM)
        self.assertTrue((out_dir / "claim.tampered.json").exists())


class MockToolServerTests(unittest.TestCase):
    def test_opening_hours_call(self):
        reply = mock_tool_server.handle({
            "jsonrpc": "2.0", "id": 7, "method": "tools/call",
            "params": {"name": bot.TOOL_NAME, "arguments": {}},
        })
        self.assertEqual(reply["result"]["content"][0]["text"], HOURS)

    def test_unknown_tool_is_an_error(self):
        reply = mock_tool_server.handle({
            "jsonrpc": "2.0", "id": 7, "method": "tools/call",
            "params": {"name": "other.tool"},
        })
        self.assertIn("error", reply)

    def test_tool_matches_the_catalog(self):
        entry = json.loads((CMCP_DIR / "catalog.json").read_text())[0]
        self.assertEqual(entry["tool_name"], mock_tool_server.TOOL_NAME)
        approved = entry["approved_definition"]
        self.assertEqual(approved["description"], mock_tool_server.TOOL["description"])
        self.assertEqual(approved["input_schema"], mock_tool_server.TOOL["inputSchema"])


def verify_lines(*args):
    result = subprocess.run(["cmcp", "verify", *args], capture_output=True, text=True)
    lines = (result.stdout + result.stderr).splitlines()
    return {line.split()[2]: line.split()[3] for line in lines
            if line.startswith("[cmcp verify]") and len(line.split()) > 3
            and line.split()[3] in ("PASS", "FAIL")}


@unittest.skipUnless(os.environ.get("CMCP_LIVE") == "1" and shutil.which("cmcp"),
                     "set CMCP_LIVE=1, start the runtime and mock server, put cmcp on PATH")
class LiveVerifyTest(unittest.TestCase):
    def test_signed_record_verifies_and_tampering_is_caught(self):
        out_dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out_dir)
        code = bot.run(out_dir=out_dir, output_fn=lambda text="": None)
        self.assertEqual(code, 0)
        claim, bundle = str(out_dir / "claim.json"), str(out_dir / "bundle.json")

        checks = verify_lines(claim, "--audit-bundle", bundle)
        self.assertEqual(checks["signature"], "PASS")
        self.assertEqual(checks["audit_bundle"], "PASS")
        # Software-only dev mode: no hardware attestation, so this one fails.
        self.assertEqual(checks["hardware_attestation"], "FAIL")

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(tamper.main(out_dir), 0)
        tampered =verify_lines(str(out_dir / "claim.tampered.json"), "--audit-bundle", bundle)
        self.assertEqual(tampered["signature"], "FAIL")
        self.assertEqual(tampered["audit_bundle"], "FAIL")


if __name__ == "__main__":
    unittest.main()
