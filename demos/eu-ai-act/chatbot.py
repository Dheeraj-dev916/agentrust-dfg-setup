"""EU AI Act Article 50 demo chatbot.

A command-line chatbot with scripted replies. It shows two ideas from
Article 50 of the EU AI Act:

- An "I'm an AI" notice before the first message (Art. 50(1)).
- A label and a machine-readable marker on every reply (Art. 50(2)).

This is a demo only. It is not proof of compliance with the EU AI Act,
and it has no AgenTrust integration.

Run this with:  python3 chatbot.py
"""

import json

from replies import find_reply

# Shown once, before the user can type anything.
NOTICE = (
    "NOTICE: You are chatting with an AI system, not a human.\n"
    "Replies are generated automatically and may be wrong.\n"
    "Type 'quit' to leave."
)

# The label a person sees at the start of every reply.
LABEL = "[AI-generated]"

# The machine-readable marker added to every reply.
# This is a demo marker only. It is easy to remove and is not proof
# that a system follows Article 50(2).
MARKER = {
    "ai_generated": True,
    "generator": "eu-ai-act-demo-bot",
    "marker_type": "demo",
    "note": "Demo marker only, not proof of compliance",
}

QUIT_WORD = "quit"


def format_reply(reply):
    """Add the visible label and the JSON marker line to a reply."""
    return f"{LABEL} {reply}\nmarker: {json.dumps(MARKER)}"


def run(input_fn=input, output_fn=print):
    """Run the chat loop.

    input_fn and output_fn default to the keyboard and the screen.
    The tests pass in their own versions so they can check the output.
    """
    output_fn(NOTICE)
    output_fn("")

    while True:
        try:
            message = input_fn("You: ")
        except (EOFError, KeyboardInterrupt):
            # Ctrl+D or Ctrl+C: leave cleanly instead of showing an error.
            output_fn("")
            output_fn("Goodbye.")
            return

        if message.strip().lower() == QUIT_WORD:
            output_fn("Goodbye.")
            return

        if not message.strip():
            continue

        output_fn(format_reply(find_reply(message)))
        output_fn("")


if __name__ == "__main__":
    run()
