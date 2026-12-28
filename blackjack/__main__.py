"""Command line: python -m blackjack A 7 9  (your cards, then the dealer's)."""

import argparse

from .session import HELP, Session, advise
from .strategy import Rules, parse_cards


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="blackjack",
        description="Strategy advisor and Hi-Lo counter for 4-8 deck blackjack.",
    )
    parser.add_argument(
        "cards", nargs="*",
        help="your cards, then the dealer's card last; omit to track a whole shoe",
    )
    parser.add_argument(
        "--tc", type=float, metavar="N", help="true count, when giving cards directly"
    )
    parser.add_argument(
        "--decks", type=int, choices=range(4, 9), default=6,
        help="decks in the shoe, when tracking one (default 6)",
    )
    parser.add_argument("--s17", action="store_true", help="dealer stands on soft 17")
    parser.add_argument("--no-das", action="store_true", help="no double after split")
    parser.add_argument("--no-surrender", action="store_true", help="no late surrender")
    args = parser.parse_args()
    rules = Rules(
        hit_soft_17=not args.s17,
        double_after_split=not args.no_das,
        late_surrender=not args.no_surrender,
    )

    if args.cards:
        try:
            cards = parse_cards(" ".join(args.cards))
            if len(cards) < 3:
                parser.error("enter your cards then the dealer's card, e.g. A 7 9")
            print(advise(cards[:-1], cards[-1], rules, args.tc))
        except ValueError as error:
            parser.error(str(error))
        return
    if args.tc is not None:
        parser.error("--tc needs cards; without them the count is tracked for you")

    session = Session(rules, args.decks)
    print(HELP)
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if line.lower() in {"q", "quit", "exit"}:
            return
        if line:
            try:
                print(session.handle(line))
            except ValueError as error:
                print(f"Error: {error}")


if __name__ == "__main__":
    main()
