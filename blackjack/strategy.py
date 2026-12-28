"""Basic strategy and Hi-Lo index plays for 4-8 deck blackjack.

The dealer is assumed to peek for blackjack.

Cards are ints: 2-10 (10 covers J/Q/K) and 11 for an ace.
"""

from dataclasses import dataclass
from enum import Enum

ACE = 11


class Action(Enum):
    HIT = "HIT"
    STAND = "STAND"
    DOUBLE = "DOUBLE"
    SPLIT = "SPLIT"
    SURRENDER = "SURRENDER"


@dataclass(frozen=True)
class Rules:
    hit_soft_17: bool = True  # H17 (dealer hits soft 17) vs S17
    double_after_split: bool = True
    late_surrender: bool = True


# Chart codes:
#   H  hit                    S  stand                  P  split
#   D  double, else hit       Ds double, else stand
#   Ph split if double after split is allowed, else hit
#   Rh surrender, else hit    Rs surrender, else stand  Rp surrender, else split


def _chart(text: str) -> dict[tuple[int, int], str]:
    """Parse rows of 'key: code...' with one column per dealer card, 2 to A."""
    chart = {}
    for line in text.strip().splitlines():
        key, codes = line.split(":")
        for dealer, code in zip(range(2, 12), codes.split(), strict=True):
            chart[int(key), dealer] = code
    return chart


# Keyed by hand total. 4-7 always hit and 18+ always stand.
HARD = _chart("""
     8:  H  H  H  H  H  H  H  H  H  H
     9:  H  D  D  D  D  H  H  H  H  H
    10:  D  D  D  D  D  D  D  D  H  H
    11:  D  D  D  D  D  D  D  D  D  H
    12:  H  H  S  S  S  H  H  H  H  H
    13:  S  S  S  S  S  H  H  H  H  H
    14:  S  S  S  S  S  H  H  H  H  H
    15:  S  S  S  S  S  H  H  H  Rh H
    16:  S  S  S  S  S  H  H  Rh Rh Rh
    17:  S  S  S  S  S  S  S  S  S  S
""")

# Keyed by hand total, so 18 is A,7. 12 is A,A, relevant only after splitting.
SOFT = _chart("""
    12:  H  H  H  H  H  H  H  H  H  H
    13:  H  H  H  D  D  H  H  H  H  H
    14:  H  H  H  D  D  H  H  H  H  H
    15:  H  H  D  D  D  H  H  H  H  H
    16:  H  H  D  D  D  H  H  H  H  H
    17:  H  D  D  D  D  H  H  H  H  H
    18:  S  Ds Ds Ds Ds S  S  H  H  H
    19:  S  S  S  S  S  S  S  S  S  S
""")

# Keyed by the paired card. 5,5 is absent because it plays as hard 10.
PAIRS = _chart("""
     2:  Ph Ph P  P  P  P  H  H  H  H
     3:  Ph Ph P  P  P  P  H  H  H  H
     4:  H  H  H  Ph Ph H  H  H  H  H
     6:  Ph P  P  P  P  H  H  H  H  H
     7:  P  P  P  P  P  P  H  H  H  H
     8:  P  P  P  P  P  P  P  P  P  P
     9:  P  P  P  P  P  S  P  P  S  S
    10:  S  S  S  S  S  S  S  S  S  S
    11:  P  P  P  P  P  P  P  P  P  P
""")

# The charts above are for S17. These cells change when the dealer hits soft 17.
HARD_H17 = {(11, ACE): "D", (15, ACE): "Rh", (17, ACE): "Rs"}
SOFT_H17 = {(18, 2): "Ds", (19, 6): "Ds"}
PAIRS_H17 = {(8, ACE): "Rp"}

# Hi-Lo index plays: (index, code at or above it, code below it), by true count.
# These are the Illustrious 18 plus a few other common multi-deck indices.
HARD_INDEX = {
    (8, 6): (2, "D", "H"),
    (9, 2): (1, "D", "H"),
    (9, 7): (3, "D", "H"),
    (10, 10): (4, "D", "H"),
    (10, ACE): (4, "D", "H"),
    (11, ACE): (1, "D", "H"),
    (12, 2): (3, "S", "H"),
    (12, 3): (2, "S", "H"),
    (12, 4): (0, "S", "H"),
    (12, 5): (-2, "S", "H"),
    (12, 6): (-1, "S", "H"),
    (13, 2): (-1, "S", "H"),
    (13, 3): (-2, "S", "H"),
    (15, 10): (4, "S", "H"),
    (16, 9): (5, "S", "H"),
    (16, 10): (0, "S", "H"),
}
SOFT_INDEX = {
    (17, 2): (1, "D", "H"),
    (19, 4): (3, "Ds", "S"),
    (19, 5): (1, "Ds", "S"),
    (19, 6): (1, "Ds", "S"),
}
PAIRS_INDEX = {
    (10, 4): (6, "P", "S"),
    (10, 5): (5, "P", "S"),
    (10, 6): (4, "P", "S"),
}
# Surrender hard totals at or above these counts, otherwise play the hand out.
SURRENDER_INDEX = {
    (14, 10): 3,
    (15, 9): 2,
    (15, 10): 0,
    (15, ACE): 2,
    (16, 8): 4,
    (16, 9): 0,
}
INSURANCE_INDEX = 3

# Index changes when the dealer hits soft 17. None means always play the chart.
HARD_INDEX_H17 = {
    (10, ACE): (3, "D", "H"),
    (11, ACE): None,
    (12, 6): (-3, "S", "H"),
    (15, ACE): (5, "S", "H"),
    (16, ACE): (3, "S", "H"),
}
SOFT_INDEX_H17 = {(19, 6): (0, "Ds", "S")}
SURRENDER_INDEX_H17 = {(15, ACE): -1}


def parse_cards(text: str) -> list[int]:
    """Parse cards such as 'A7', '10 6' or 'K,Q'. T, J, Q and K count as 10."""
    chars = text.upper().replace("10", "T").replace(",", " ")
    cards = []
    for char in "".join(chars.split()):
        if char == "A":
            cards.append(ACE)
        elif char in "TJQK":
            cards.append(10)
        elif char in "23456789":
            cards.append(int(char))
        else:
            raise ValueError(f"unknown card {char!r} (use 2-10, J, Q, K, A)")
    return cards


def hand_total(cards: list[int]) -> tuple[int, bool]:
    """Return (total, is_soft). Soft means an ace is still counted as 11."""
    total = sum(cards)
    aces = cards.count(ACE)
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total, aces > 0


def _lookup(cards: list[int], dealer: int, h17: bool, true_count: float | None) -> str:
    """Return the chart code for a hand, adjusted for the count if one is given."""

    def cell(table, h17_changes, key):
        if h17 and (key, dealer) in h17_changes:
            return h17_changes[key, dealer]
        return table.get((key, dealer))

    total, soft = hand_total(cards)
    surrender_index = None
    if len(cards) == 2 and cards[0] == cards[1] != 5:
        code = cell(PAIRS, PAIRS_H17, cards[0])
        index = cell(PAIRS_INDEX, {}, cards[0])
    elif soft:
        code = cell(SOFT, SOFT_H17, total) or "S"
        index = cell(SOFT_INDEX, SOFT_INDEX_H17, total)
    else:
        code = cell(HARD, HARD_H17, max(total, 8)) if total < 18 else "S"
        index = cell(HARD_INDEX, HARD_INDEX_H17, total)
        surrender_index = cell(SURRENDER_INDEX, SURRENDER_INDEX_H17, total)

    assert code is not None, f"no chart entry for {cards} vs {dealer}"
    if true_count is None:
        return code
    surrender = code[0] == "R"
    if surrender_index is not None:
        surrender = true_count >= surrender_index
    play = code[1].upper() if code[0] == "R" else code
    if index is not None:
        threshold, at_or_above, below = index
        play = at_or_above if true_count >= threshold else below
    return f"R{play.lower()}" if surrender else play


def should_insure(dealer: int, true_count: float) -> bool:
    return dealer == ACE and true_count >= INSURANCE_INDEX


def recommend(
    cards: list[int],
    dealer: int,
    rules: Rules = Rules(),
    true_count: float | None = None,
    after_split: bool = False,
) -> Action:
    """Return the correct action for a hand against the dealer's upcard.

    Without a true count this is basic strategy. With one, Hi-Lo index plays
    apply. Doubling, splitting and surrendering need a two-card hand.
    """
    if len(cards) < 2:
        raise ValueError("a hand needs at least two cards")
    if any(card not in range(2, 12) for card in [*cards, dealer]):
        raise ValueError("cards must be 2-10, or 11 for an ace")
    if hand_total(cards)[0] > 21:
        raise ValueError("that hand is already bust")

    code = _lookup(cards, dealer, rules.hit_soft_17, true_count)
    two_cards = len(cards) == 2
    can_double = two_cards and (rules.double_after_split or not after_split)
    can_surrender = two_cards and rules.late_surrender and not after_split

    if code[0] == "R":
        if can_surrender:
            return Action.SURRENDER
        code = code[1].upper()
    elif code == "Ph":
        code = "P" if rules.double_after_split else "H"
    elif code[0] == "D" and not can_double:
        code = "S" if code == "Ds" else "H"

    return {
        "H": Action.HIT,
        "S": Action.STAND,
        "D": Action.DOUBLE,
        "P": Action.SPLIT,
    }[code[0]]
