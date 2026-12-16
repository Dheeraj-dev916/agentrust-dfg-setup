
import json

import pytest

from chatbot import chatbot_with_cmcp as cmcp


def mock_mcp_response():
    return {
        "result": {
            "content": [
                {
                    "type": "text",
                    "text": '{"tool": "search_public_documents", "documents": []}'
                }
            ],
            "_cmcp": {
                "session_id": "test-session-123"
            }
        }
    }


def sample_claim():
    return {
        "trace": {
            "runtime": {"platform": "software-only"},
            "policy": {"version": "0.1.0"},
            "tool_transcript": {
                "entries": [
                    {
                        "tool_name": "search_public_documents",
                        "decision": "allow"
                    }
                ]
            }
        },
        "gateway": {
            "session_id": "test-session-123",
            "call_summary": {
                "tool_calls_total": 1,
                "tool_calls_allowed": 1,
                "tool_calls_denied": 0
            }
        },
        "signature": {
            "algorithm": "Ed25519"
        }
    }


def test_call_tool_sends_mcp_request(monkeypatch):
    captured = {}

    def fake_http_json(method, url, payload=None, timeout=15):
        captured["method"] = method
        captured["url"] = url
        captured["payload"] = payload
        return mock_mcp_response()

    monkeypatch.setattr(cmcp, "http_json", fake_http_json)

    text, session_id = cmcp.call_tool(
        "http://127.0.0.1:8445",
        "Find NIST AI RMF information"
    )

    assert captured["method"] == "POST"
    assert captured["url"] == "http://127.0.0.1:8445/mcp"
    assert captured["payload"]["method"] == "tools/call"
    assert captured["payload"]["params"]["name"] == "search_public_documents"
    assert captured["payload"]["params"]["arguments"]["query"] == (
        "Find NIST AI RMF information"
    )
    assert "search_public_documents" in text
    assert session_id == "test-session-123"


def test_call_tool_rejects_missing_session_id(monkeypatch):
    def fake_http_json(*args, **kwargs):
        return {
            "result": {
                "content": [{"type": "text", "text": "result"}],
                "_cmcp": {}
            }
        }

    monkeypatch.setattr(cmcp, "http_json", fake_http_json)

    with pytest.raises(cmcp.GatewayError, match="session_id"):
        cmcp.call_tool(
            "http://127.0.0.1:8445",
            "Test query"
        )


def test_call_tool_rejects_mcp_error(monkeypatch):
    def fake_http_json(*args, **kwargs):
        return {
            "error": {
                "code": -32000,
                "message": "Policy denied"
            }
        }

    monkeypatch.setattr(cmcp, "http_json", fake_http_json)

    with pytest.raises(cmcp.GatewayError, match="MCP tool call failed"):
        cmcp.call_tool(
            "http://127.0.0.1:8445",
            "Test query"
        )


def test_fetch_record_closes_session_and_exports_audit(monkeypatch):
    calls = []

    claim = sample_claim()
    bundle = {"entries": [{"event": "session_start"}]}

    def fake_http_json(method, url, payload=None, timeout=15):
        calls.append((method, url))

        if method == "POST":
            return claim

        return bundle

    monkeypatch.setattr(cmcp, "http_json", fake_http_json)

    returned_claim, returned_bundle = cmcp.fetch_record(
        "http://127.0.0.1:8445",
        "test-session-123"
    )

    assert returned_claim == claim
    assert returned_bundle == bundle

    assert calls == [
        (
            "POST",
            "http://127.0.0.1:8445/sessions/test-session-123/close"
        ),
        (
            "GET",
            "http://127.0.0.1:8445/audit/export?session_id=test-session-123"
        )
    ]


def test_save_record_creates_claim_and_bundle(monkeypatch, tmp_path):
    monkeypatch.setattr(cmcp, "OUT_DIR", tmp_path)

    claim = sample_claim()
    bundle = {"entries": [{"event": "session_start"}]}

    claim_path, bundle_path = cmcp.save_record(claim, bundle)

    assert claim_path.exists()
    assert bundle_path.exists()

    assert json.loads(claim_path.read_text(encoding="utf-8")) == claim
    assert json.loads(bundle_path.read_text(encoding="utf-8")) == bundle


def test_disclosure_check_does_not_find_presentation_labels():
    claim = sample_claim()

    results = cmcp.check_disclosures(claim)

    assert all(found is False for found in results.values())


def test_run_completes_mocked_cmcp_workflow(monkeypatch, tmp_path):
    monkeypatch.setattr(cmcp, "OUT_DIR", tmp_path)

    claim = sample_claim()
    bundle = {"entries": [{"event": "session_start"}]}

    def fake_http_json(method, url, payload=None, timeout=15):
        if url.endswith("/mcp"):
            return mock_mcp_response()

        if url.endswith("/sessions/test-session-123/close"):
            return claim

        if "/audit/export?" in url:
            return bundle

        raise AssertionError(f"Unexpected request: {method} {url}")

    monkeypatch.setattr(cmcp, "http_json", fake_http_json)

    outputs = []

    exit_code = cmcp.run(output_fn=outputs.append)

    combined_output = "\n".join(outputs)

    assert exit_code == 0
    assert "[Tool result]" in combined_output
    assert "SIGNED TRACE RECORD" in combined_output
    assert "TRACE DISCLOSURE CHECK" in combined_output
    assert "Ed25519 signature present: yes" in combined_output

    assert (tmp_path / "trace-claim.json").exists()
    assert (tmp_path / "audit-bundle.json").exists()


def test_run_handles_gateway_failure(monkeypatch):
    def fake_http_json(*args, **kwargs):
        raise cmcp.GatewayError("Gateway unavailable")

    monkeypatch.setattr(cmcp, "http_json", fake_http_json)

    outputs = []

    exit_code = cmcp.run(output_fn=outputs.append)

    assert exit_code == 1
    assert any("Gateway unavailable" in line for line in outputs)
