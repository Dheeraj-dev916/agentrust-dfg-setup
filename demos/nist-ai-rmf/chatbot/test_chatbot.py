
import json

from chatbot.chatbot import NOTICE, LABEL, MARKER, format_reply, run
from chatbot.replies import FALLBACK_REPLY, find_reply


def test_compliance_question():
    answer = find_reply("Are you NIST certified?")
    assert "does not establish NIST compliance" in answer


def test_nist_overview_question():
    answer = find_reply("What is the NIST AI RMF?")
    assert "GOVERN, MAP, MEASURE and MANAGE" in answer


def test_cedar_question():
    answer = find_reply("Explain Cedar policy enforcement.")
    assert "Cedar" in answer


def test_unknown_question_uses_fallback():
    answer = find_reply("What is the weather on Mars?")
    assert answer == FALLBACK_REPLY


def test_reply_has_ai_generated_label():
    formatted = format_reply("Test response")
    assert formatted.startswith(LABEL)


def test_reply_contains_valid_json_marker():
    formatted = format_reply("Test response")
    marker_line = formatted.split("marker: ", 1)[1]
    parsed = json.loads(marker_line)

    assert parsed == MARKER
    assert parsed["ai_generated"] is False
    assert parsed["source"] == "scripted_knowledge_base"


def test_run_displays_ai_notice_before_prompt():
    inputs = iter(["quit"])
    outputs = []

    def fake_input(prompt):
        outputs.append(prompt)
        return next(inputs)

    run(input_fn=fake_input, output_fn=outputs.append)

    assert outputs[0] == NOTICE
    assert "You: " in outputs


def test_run_handles_user_question_and_quit():
    inputs = iter(["What is NIST AI RMF?", "quit"])
    outputs = []

    def fake_input(prompt):
        return next(inputs)

    run(input_fn=fake_input, output_fn=outputs.append)

    combined_output = "\n".join(outputs)
    assert "[Scripted response]" in combined_output
    assert "GOVERN, MAP, MEASURE and MANAGE" in combined_output
    assert "Goodbye." in combined_output


def test_run_handles_eof():
    outputs = []

    def fake_input(prompt):
        raise EOFError

    run(input_fn=fake_input, output_fn=outputs.append)

    assert "Goodbye." in outputs


def test_run_ignores_empty_input():
    inputs = iter(["", "   ", "quit"])
    outputs = []

    def fake_input(prompt):
        return next(inputs)

    run(input_fn=fake_input, output_fn=outputs.append)

    assert outputs.count(NOTICE) == 1
    assert "Goodbye." in outputs


def test_tool_result_has_correct_label():
    formatted = format_reply("Mock document result", source="tool")

    assert formatted.startswith("[Tool result]")
    assert '"source": "mcp_tool"' in formatted
    assert '"ai_generated": false' in formatted


def test_llm_result_has_ai_generated_label():
    formatted = format_reply("Generated answer", source="llm")

    assert formatted.startswith("[AI-generated]")
    assert '"ai_generated": true' in formatted