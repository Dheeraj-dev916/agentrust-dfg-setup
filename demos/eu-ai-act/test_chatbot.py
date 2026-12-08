"""Tests for the EU AI Act Article 50 demo chatbot.

Run them with:  python3 -m unittest -v
"""

import json
import unittest

from chatbot import LABEL, NOTICE, run
from replies import FALLBACK_REPLY, SCRIPTED_REPLIES


class FakeChat:
    """Plays the user's part so the tests can run without anyone typing.

    It hands the chatbot a fixed list of messages and records everything
    in order: each prompt the chatbot asks with, and each thing it prints.
    """

    def __init__(self, messages):
        self.messages = list(messages)
        self.events = []  # ("prompt", text) or ("output", text)

    def input_fn(self, prompt):
        self.events.append(("prompt", prompt))
        if not self.messages:
            raise EOFError  # Same as the user pressing Ctrl+D.
        return self.messages.pop(0)

    def output_fn(self, text=""):
        self.events.append(("output", text))

    def outputs(self):
        return [text for kind, text in self.events if kind == "output"]

    def replies(self):
        """Return only the printed chatbot replies."""
        return [text for text in self.outputs() if text.startswith(LABEL)]


def chat(messages):
    fake = FakeChat(messages)
    run(input_fn=fake.input_fn, output_fn=fake.output_fn)
    return fake


def marker_from(reply):
    """Read the JSON marker from the second line of a reply."""
    marker_line = reply.splitlines()[1]
    prefix = "marker: "
    assert marker_line.startswith(prefix), marker_line
    return json.loads(marker_line[len(prefix):])


class TestChatbot(unittest.TestCase):

    def test_notice_comes_before_first_prompt(self):
        fake = chat(["quit"])
        first_kind, first_text = fake.events[0]
        self.assertEqual(first_kind, "output")
        self.assertEqual(first_text, NOTICE)
        self.assertIn("AI system", first_text)
        first_prompt = next(
            i for i, (kind, _) in enumerate(fake.events) if kind == "prompt"
        )
        self.assertGreater(first_prompt, 0)

    def test_every_reply_has_label(self):
        messages = ["hours", "refund", "contact", "are you human?", "quit"]
        fake = chat(messages)
        # One reply for each message except "quit".
        self.assertEqual(len(fake.replies()), len(messages) - 1)
        for reply in fake.replies():
            self.assertTrue(reply.startswith(LABEL + " "), reply)

    def test_every_scripted_reply_is_reachable_and_labelled(self):
        # Use the first keyword of each entry so no scripted reply is missed.
        messages = [keywords[0] for keywords, _ in SCRIPTED_REPLIES]
        fake = chat(messages + ["quit"])
        expected = [reply for _, reply in SCRIPTED_REPLIES]
        got = [r.splitlines()[0][len(LABEL) + 1:] for r in fake.replies()]
        self.assertEqual(got, expected)

    def test_marker_is_json_and_says_ai_generated(self):
        fake = chat(["hours", "quit"])
        marker = marker_from(fake.replies()[0])
        self.assertIs(marker["ai_generated"], True)
        self.assertEqual(marker["marker_type"], "demo")
        self.assertIn("not proof of compliance", marker["note"])

    def test_fallback_reply_is_labelled_and_marked(self):
        fake = chat(["tell me a joke", "quit"])
        reply = fake.replies()[0]
        self.assertEqual(reply.splitlines()[0], f"{LABEL} {FALLBACK_REPLY}")
        self.assertIs(marker_from(reply)["ai_generated"], True)

    def test_empty_message_gets_no_reply(self):
        fake = chat(["", "   ", "quit"])
        self.assertEqual(fake.replies(), [])

    def test_quit_exits_cleanly(self):
        fake = chat(["quit", "hours"])
        self.assertEqual(fake.outputs()[-1], "Goodbye.")
        # "hours" was never read: the chat stopped at "quit".
        self.assertEqual(fake.messages, ["hours"])
        self.assertEqual(fake.replies(), [])

    def test_ctrl_d_exits_cleanly(self):
        # No messages left makes FakeChat raise EOFError, like Ctrl+D.
        fake = chat(["hours"])
        self.assertEqual(fake.outputs()[-1], "Goodbye.")
        self.assertEqual(len(fake.replies()), 1)


if __name__ == "__main__":
    unittest.main()
