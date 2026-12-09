"""Tolerant name matching: case, spacing, hyphens, plurals and one-character typos never hide a product, a tenure unit or a segment the customer named.

Names are compared in a normalised form (lower case, letters and digits only, spaces and hyphens removed, a trailing plural s dropped). A name of
`products.name_match.typo_min_chars` letters or more also matches with one typo (a letter missing, added, changed or swapped with its neighbour);
shorter names ("fd", "rd", "nri") must match exactly so that ordinary words are not mistaken for them.
"""
import re

from app.config import get_settings


def tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def stem(word: str) -> str:
    return word[:-1] if len(word) > 2 and word.endswith("s") else word


def within_one(a: str, b: str) -> bool:
    """True when a and b differ by at most one letter added, dropped, changed or swapped with its neighbour."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    rest_a, rest_b = a[i:], b[i:]
    return (rest_a[1:] == rest_b[1:] or rest_a[1:] == rest_b or rest_a == rest_b[1:]
            or (len(rest_a) > 1 and len(rest_b) > 1 and rest_a[0] == rest_b[1] and rest_a[1] == rest_b[0] and rest_a[2:] == rest_b[2:]))


def same_name(a: str, b: str) -> bool:
    a, b = stem(a), stem(b)
    return a == b or min(len(a), len(b)) >= get_settings().products["name_match"]["typo_min_chars"] and within_one(a, b)


def phrase_in(text: str, phrase: str, longest: int = 4) -> bool:
    """True when the text holds the phrase as one to `longest` consecutive words, joined, so "homeloan" and "home-loan" both match "home loan"."""
    words, target = tokens(text), "".join(tokens(phrase))
    return bool(target) and any(same_name("".join(words[start:start + size]), target) for size in range(1, longest + 1) for start in range(len(words) - size + 1))


def question_terms(question: str, ignored: set[str]) -> list[str]:
    """The distinctive words of a question: no stop words or generic words, plurals folded, each once."""
    found: dict[str, None] = {}
    for word in tokens(question):
        if word not in ignored and stem(word) not in ignored and (len(word) > 1 or word.isdigit()):
            found[stem(word)] = None
    return list(found)


def term_share(terms: list[str], passage: str) -> float:
    """The share of the terms a passage holds (one to three words joined, so "home loan" holds the term "homeloan"); 1.0 when there are no terms.

    A number in the question ("15") must be in the passage: a passage about another number is not about the question, whatever else it shares."""
    if not terms:
        return 1.0
    held = _holder(passage)
    if any(term.isdigit() and not held(term) for term in terms):
        return 0.0
    return sum(held(term) for term in terms) / len(terms)


def _holder(text: str):
    """A function that says whether the text holds a term: as one to three words joined, as a long word run into its neighbours ("TransactionReference"), or with one typo."""
    words = [stem(word) for word in tokens(text)]
    grams = {"".join(words[start:start + size]) for size in (1, 2, 3) for start in range(len(words) - size + 1)}
    squashed, minimum = "".join(tokens(text)), get_settings().products["name_match"]["typo_min_chars"]
    return lambda term: term in grams or len(term) >= minimum and (term in squashed or any(within_one(term, gram) for gram in grams))


def missing_terms(terms: list[str], text: str, synonym_groups: list[list[str]]) -> list[str]:
    """The terms the text does not hold. A word counts as held when one of its configured synonyms is ("fee" by "charges"); a number only when it is there itself."""
    held = _holder(text)
    missing = []
    for term in terms:
        options = [term] if term.isdigit() else [term, *(stem("".join(tokens(member))) for group in synonym_groups if term in {stem("".join(tokens(item))) for item in group} for member in group)]
        if not any(held(option) for option in options):
            missing.append(term)
    return missing
