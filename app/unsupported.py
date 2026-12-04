"""Code-only decline for requests the assistant cannot perform; no model call is made."""

import re

from app.config import get_settings


def _has(text: str, phrase: str) -> bool:
    return re.search(rf"\b{re.escape(phrase.lower())}\b", text) is not None


def decline(text: str) -> dict | None:
    """{topic, reply} when the message asks for an unsupported action (a keyword and a synonym), else None."""
    cfg = get_settings().unsupported
    lowered = text.lower()
    if re.findall(r"\w+", lowered)[:1] and re.findall(r"\w+", lowered)[0] in cfg["question_starts"]:
        return None
    # Fraud and loss wording must reach the agent, whose rules escalate immediately.
    if any(_has(lowered, word) for word in cfg["defer_words"]):
        return None
    for topic in cfg["topics"]:
        if (any(_has(lowered, word) for word in topic["keywords"]) and any(_has(lowered, word) for word in topic["synonyms"])
                and not any(_has(lowered, word) for word in topic.get("unless", []))):
            return {"topic": topic["id"], "reply": cfg["reply"].format(topic=topic["label"])}
    return None
