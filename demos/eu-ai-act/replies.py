"""Scripted replies for the EU AI Act Article 50 demo chatbot.

All data in this file is fake. "Example Co." is a made-up company.
The email domain example.com is reserved for examples, and 555-0100
is a phone number set aside for fiction, so neither reaches anyone real.
"""

# Each entry is (keywords, reply). The chatbot checks the entries in order
# and uses the first one whose keyword appears in the user's message.
# The "are you human?" entry comes first so it wins over the others.
SCRIPTED_REPLIES = [
    (
        ("human", "real person", "bot", "are you an ai", "robot"),
        "No, I am an AI system, not a human. "
        "I can only give scripted answers about Example Co.",
    ),
    (
        ("hours", "open", "opening"),
        "Example Co. is open Monday to Friday, 9:00 to 17:00.",
    ),
    (
        ("refund", "return", "money back"),
        "You can ask for a refund within 30 days. "
        "Email refunds@example.com with your order number.",
    ),
    (
        ("contact", "email", "phone", "support"),
        "You can reach Example Co. at support@example.com or +1 555-0100.",
    ),
]

# Used when no keyword matches.
FALLBACK_REPLY = (
    "Sorry, I can only answer questions about opening hours, "
    "refunds or contact details."
)


def find_reply(message):
    """Return the scripted reply for a message, or the fallback reply."""
    text = message.lower()
    for keywords, reply in SCRIPTED_REPLIES:
        if any(keyword in text for keyword in keywords):
            return reply
    return FALLBACK_REPLY
