"""Keyword search over the policy documents, ranked with BM25."""

import math
import re
from collections import Counter
from pathlib import Path

from .config import DATA_DIR

_STOP_WORDS = {"a", "an", "and", "are", "be", "can", "do", "for", "i", "if", "in", "is", "it", "my",
               "of", "on", "or", "the", "to", "what", "we", "you"}


def _words(text: str) -> list[str]:
    # Trimming endings lets "refunds" and "refunded" match "refund".
    return [re.sub(r"(?<=...)(ed|s)$", "", w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _STOP_WORDS]


class PolicySearch:
    def __init__(self, folder: Path = DATA_DIR / "policies"):
        self.passages = []
        for file in sorted(folder.glob("*.md")):
            for block in file.read_text().split("\n\n"):
                block = block.strip()
                if block and not block.startswith("#"):
                    words = _words(f"{file.stem} {block}")
                    self.passages.append({"source": file.name, "text": block, "words": words})

    def search(self, query: str, limit: int = 3) -> list[dict]:
        terms = set(_words(query))
        average = sum(len(p["words"]) for p in self.passages) / max(len(self.passages), 1)
        scored = []
        for passage in self.passages:
            counts = Counter(passage["words"])
            score = 0.0
            for term in terms:
                if not counts[term]:
                    continue
                containing = sum(term in p["words"] for p in self.passages)
                rarity = math.log(1 + (len(self.passages) - containing + 0.5) / (containing + 0.5))
                length = 0.25 + 0.75 * len(passage["words"]) / average
                score += rarity * counts[term] * 2.2 / (counts[term] + 1.2 * length)
            if score:
                scored.append((score, passage))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [{"source": p["source"], "quote": p["text"]} for _, p in scored[:limit]]
