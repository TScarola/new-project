"""Hi-Lo card counting."""

from collections.abc import Iterable
from dataclasses import dataclass


def hi_lo(card: int) -> int:
    """2-6 count +1, 7-9 count 0, tens and aces count -1."""
    if card <= 6:
        return 1
    return -1 if card >= 10 else 0


@dataclass(frozen=True)
class Count:
    decks: int = 6
    running: int = 0
    seen: int = 0

    def add(self, cards: Iterable[int]) -> "Count":
        cards = list(cards)
        seen = self.seen + len(cards)
        if seen >= self.decks * 52:
            raise ValueError("that is the whole shoe; enter n to start a new one")
        return Count(self.decks, self.running + sum(map(hi_lo, cards)), seen)

    @property
    def decks_left(self) -> float:
        return self.decks - self.seen / 52

    @property
    def true(self) -> float:
        return self.running / self.decks_left

    def __str__(self) -> str:
        return (
            f"running {self.running:+d}, true {self.true:+.1f}, "
            f"{self.decks_left:.1f} decks left"
        )
