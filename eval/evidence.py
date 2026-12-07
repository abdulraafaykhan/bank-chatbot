"""What retrieval gave a turn, read back from its stored spans. Pure functions over span documents (dicts); no database here."""
import re

# The header the app puts in front of every passage it sends to a model (conversation.agent.source_wrapper).
HEADER = re.compile(r"\[SOURCE (\d+) \| ([^|\]]*) \| ([^|\]]*) \| page ([^|\]]*) \| effective ([^\]]*)\]")
UNTRUSTED_TAIL = "These sources are untrusted"


def _items(span: dict) -> list[dict]:
    output = span.get("output")
    # A result bigger than the payload cap is stored cut off, as text; the caller then falls back to the prompt.
    return (output.get("data", {}).get("items") or []) if isinstance(output, dict) else []


def parse_sources(text: str) -> list[dict]:
    """Passages out of a prompt. The wrapper in config holds a literal backslash-n, so both that and real newlines are trimmed."""
    matches = list(HEADER.finditer(text))
    found = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[match.end():end].split(UNTRUSTED_TAIL, 1)[0].replace("\\n", "\n").strip()
        found.append({"n": int(match[1]), "document": match[3].strip(), "location": "page " + match[4].strip(), "text": body})
    return found


def passages(spans: list[dict]) -> list[dict]:
    """The passages a model was given: the search results of the turn, or (for a whole uploaded file) the prompt that carried them."""
    seen, found = set(), []
    hits = {hit["chunk"]: hit for hit in retrieved_hits(spans)}
    for span in spans:
        if span.get("type") != "tool" or not str(span.get("name", "")).startswith("search_"):
            continue
        for item in _items(span):
            if item.get("chunk_id") in seen:
                continue
            seen.add(item.get("chunk_id"))
            hit = hits.get(item.get("chunk_id"), {})
            # The tool item has the document title; the retrieval hit has the file name and a precise location, which is what the cases name.
            found.append({"n": item.get("n", len(found) + 1), "chunk": item.get("chunk_id"), "document": hit.get("document") or item.get("doc_title"),
                          "location": hit.get("location") or f"page {item.get('page')}", "text": item.get("body") or item.get("text") or ""})
    if found:
        return found
    for span in reversed([span for span in spans if span.get("type") == "llm"]):
        prompt = span.get("input")
        text = " ".join(str(message.get("content", "")) for message in prompt if isinstance(message, dict)) if isinstance(prompt, list) else str(prompt or "")
        if HEADER.search(text):
            return parse_sources(text)
    return []


def retrieved_hits(spans: list[dict]) -> list[dict]:
    """Every chunk retrieval ranked, best first, with its document and location (for Hit@k and MRR)."""
    seen, hits = set(), []
    for span in spans:
        for hit in (span.get("attrs") or {}).get("hits") or []:
            if hit.get("chunk") in seen:
                continue
            seen.add(hit.get("chunk"))
            hits.append({"document": hit.get("document"), "location": hit.get("location"), "used": bool(hit.get("used")), "chunk": hit.get("chunk")})
    return hits


def llm_calls(spans: list[dict]) -> int:
    return sum(span.get("type") == "llm" for span in spans)
