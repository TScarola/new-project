"""Interactive shoe tracking: counts cards as they are entered."""

import re
from dataclasses import dataclass, replace

from .count import Count
from .strategy import (
    ACE, Action, Rules, hand_total, parse_cards, recommend, should_insure,
)

HELP = """\
  A 7 9     new hand: your two cards, then the dealer's
  h 5       you drew a 5
  p 3       you split and this hand got a 3 (repeat for the other hand)
  s 10 4 K  other cards seen (other players, dealer's hole card and draws)
  c  show count    u  undo    n  new shoe    ?  help    q  quit"""


def _name(card: int) -> str:
    return "A" if card == ACE else str(card)


def advise(
    hand: list[int],
    dealer: int,
    rules: Rules,
    true_count: float | None = None,
    after_split: bool = False,
) -> str:
    action = recommend(hand, dealer, rules, true_count, after_split)
    basic = recommend(hand, dealer, rules, after_split=after_split)
    total, soft = hand_total(hand)
    if len(hand) == 2 and total == 21 and not after_split:
        label = "blackjack"
    elif len(hand) == 2 and hand[0] == hand[1]:
        label = f"pair of {_name(hand[0])}s"
    else:
        label = f"{'soft' if soft else 'hard'} {total}"
    text = f"{action.value}  ({label} vs {_name(dealer)})"
    if action != basic:
        text += f"  [count play: basic is {basic.value}]"
    first_decision = len(hand) == 2 and not after_split
    if first_decision and true_count is not None and should_insure(dealer, true_count):
        text = f"TAKE INSURANCE, then {text}"
    return text


@dataclass(frozen=True)
class _State:
    count: Count
    hand: tuple[int, ...] = ()
    dealer: int = 0
    split_card: int = 0  # 0 until the hand is split


class Session:
    def __init__(self, rules: Rules = Rules(), decks: int = 6):
        self.rules = rules
        self.state = _State(Count(decks))
        self._history: list[_State] = []

    def handle(self, line: str) -> str:
        """Process one line of input and return the text to show.

        Raises ValueError, leaving the state unchanged, if the line is invalid.
        """
        text = line.strip().lower()
        if text in {"?", "help"}:
            return HELP
        if text in {"c", "count"}:
            return str(self.state.count)
        if text in {"u", "undo"}:
            if not self._history:
                raise ValueError("nothing to undo")
            self.state = self._history.pop()
            return f"Undone: {self.state.count}"
        if text in {"n", "new", "shuffle"}:
            self._save(_State(Count(self.state.count.decks)))
            return f"New shoe: {self.state.count}"

        match = re.fullmatch(r"(hit|h|split|p|seen|s)\s*(.*)", text)
        if not match:
            return self._deal(parse_cards(text))
        command, cards = match[1], parse_cards(match[2])
        if not cards:
            raise ValueError(f"add the card, e.g. {command} 5")
        if command in {"s", "seen"}:
            self._save(replace(self.state, count=self.state.count.add(cards)))
            return str(self.state.count)
        if len(cards) != 1:
            raise ValueError("enter one card at a time")
        if not self.state.hand:
            raise ValueError("no hand in play; enter one first, e.g. A 7 9")
        return self._hit(cards[0]) if command in {"h", "hit"} else self._split(cards[0])

    def _save(self, state: _State) -> None:
        self._history.append(self.state)
        self.state = state

    def _deal(self, cards: list[int]) -> str:
        if len(cards) != 3:
            raise ValueError(
                "a new hand is your two cards then the dealer's; "
                "use h for a card you drew or s for other cards seen"
            )
        count = self.state.count.add(cards)
        self._save(_State(count, tuple(cards[:2]), cards[2]))
        return self._advice()

    def _hit(self, card: int) -> str:
        state = self.state
        if hand_total(list(state.hand))[0] > 21:
            raise ValueError("that hand is already bust")
        self._save(
            replace(state, count=state.count.add([card]), hand=(*state.hand, card))
        )
        return self._advice()

    def _split(self, card: int) -> str:
        state = self.state
        split_card = state.split_card
        if not split_card:
            if len(state.hand) != 2 or state.hand[0] != state.hand[1]:
                raise ValueError("only a pair can be split")
            split_card = state.hand[0]
        self._save(
            replace(
                state,
                count=state.count.add([card]),
                hand=(split_card, card),
                split_card=split_card,
            )
        )
        return self._advice()

    def _advice(self) -> str:
        state = self.state
        hand = list(state.hand)
        total, _ = hand_total(hand)
        if total > 21:
            advice = f"BUST  (hard {total})"
        elif state.split_card == ACE and hand != [ACE, ACE]:
            advice = f"{Action.STAND.value}  (split aces get one card)"
        else:
            advice = advise(
                hand, state.dealer, self.rules, state.count.true, bool(state.split_card)
            )
        return f"{advice}\n  {state.count}"
