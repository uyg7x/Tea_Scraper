"""Different words people and shops use for the same thing."""
import re

SAME = [(r"\b(?:ear ?pods?|ear ?buds?|air ?dopes)\b", "earbuds"),
        (r"\bear ?phones?\b", "earphones"),
        (r"\bhead ?phones?\b", "headphones"),
        (r"\bsmart ?watch(?:es)?\b", "smartwatch")]


def same_words(text: str) -> str:
    text = (text or "").lower()
    for pattern, word in SAME:
        text = re.sub(pattern, word, text)
    return text
