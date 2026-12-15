"""Rule-based classifier and card retrieval (LR4 steps 1-2).

Rules follow section 2 of the LR4 guide. rules-v1 was tuned on data/triage-dev.jsonl (D01-D04) only;
rules-v2 adds the markers found in the error analysis of the first control run (docs/lab-04.md §3).
Words are matched by their beginning (stem), after lower-casing; see README "Правила класифікатора".
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path

RULES_VERSION = "rules-v2"
CARDS_PATH = Path(__file__).resolve().parents[2] / "data" / "category_cards.json"
CARD_ORDER = ("C-ACCOUNT", "C-BACKEND", "C-FRONTEND", "C-OTHER")
SUMMARY_MAX = 160


@dataclass(frozen=True)
class Card:
    id: str
    category: str
    rule: str
    keywords: tuple[str, ...]

    @property
    def text(self) -> str:
        return f"{self.rule} Ключові слова: {', '.join(self.keywords)}."


def load_cards(path: Path = CARDS_PATH) -> dict[str, Card]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    cards = {c["id"]: Card(c["id"], c["category"], c["rule"], tuple(c["keywords"])) for c in raw}
    if tuple(cards) != CARD_ORDER:
        raise ValueError(f"cards must be exactly {CARD_ORDER} in this order")
    return cards


def tokens(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", text.lower())


def has(words: list[str], *stems: str) -> bool:
    return any(w.startswith(s) for w in words for s in stems)


def one_user(words: list[str]) -> bool:
    """'один користувач', 'одного учасника' ... - the problem affects only part of the users."""
    return any(
        w in ("один", "одного", "одному") and nxt.startswith(("корист", "учасн"))
        for w, nxt in zip(words, words[1:])
    )


def card_score(card: Card, words: list[str]) -> int:
    """Number of words of the issue that start with one of the card keywords."""
    return sum(1 for w in words if any(w.startswith(k) for k in card.keywords))


def select_cards(title: str, description: str, cards: dict[str, Card]) -> list[str]:
    """Up to two cards with the highest positive score; ties keep CARD_ORDER; no match -> C-OTHER."""
    words = tokens(f"{title} {description}")
    scored = [(card_score(cards[cid], words), i, cid) for i, cid in enumerate(CARD_ORDER)]
    positive = sorted((s for s in scored if s[0] > 0), key=lambda s: (-s[0], s[1]))
    return [cid for _, _, cid in positive[:2]] or ["C-OTHER"]


def summarize(description: str, title: str) -> str:
    text = " ".join((description or title).split())
    if len(text) <= SUMMARY_MAX:
        return text
    cut = text[: SUMMARY_MAX - 1].rsplit(" ", 1)[0]
    return cut + "…"


class RuleBasedClassifier:
    """Baseline: category by component words, priority by described consequences."""

    version = RULES_VERSION

    def __init__(self, cards: dict[str, Card] | None = None):
        self.cards = cards or load_cards()

    def category(self, words: list[str]) -> str:
        score = {c.category: card_score(c, words) for c in self.cards.values()}
        # account wins over backend (access rights); backend over frontend (server cause known).
        for category in ("account", "backend", "frontend"):
            if score[category] > 0:
                return category
        return "other"

    @staticmethod
    def priority(words: list[str]) -> str:
        text = " ".join(words)
        everyone = has(words, "всі", "усі", "всім", "усім")
        blocked = has(words, "неможлив", "недоступн") or "немає" in words
        no_workaround = has(words, "обхід", "альтернатив")
        if ("втрат" in text and has(words, "дан")) or has(words, "чуж", "розмежуван"):
            return "high"  # confirmed data loss or access-control violation
        if everyone and blocked and no_workaround:
            return "high"  # main function unavailable to everyone, no other way
        partial = "але" in words  # v2 (TRI-04): "..., але <інший спосіб> працює" = partial work
        if has(words, "частков", "частин", "обхідн", "відновлю") or one_user(words) or partial:
            return "medium"  # partial, a subset of users or a workaround exists
        works = has(words, "працю", "справн") or ("не" in words and has(words, "порушен"))  # v2: TRI-10, 15
        nothing_broken = "немає" in words and has(words, "збо", "несправн")  # v2: TRI-20
        if works or nothing_broken or has(words, "косметич", "побажан") or "просимо" in words:
            return "low"  # functions work, cosmetic issue or a wish
        return "medium"  # not enough information about consequences

    def classify(self, title: str, description: str) -> dict:
        words = tokens(f"{title} {description}")
        return {
            "category": self.category(words),
            "priority": self.priority(words),
            "summary": summarize(description, title),
        }
