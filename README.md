# Blackjack advisor

Tells you the correct play for your hand against the dealer's upcard, using basic
strategy adjusted by the Hi-Lo count. Needs Python 3.10+ and nothing else.

## Usage

Enter your cards, then the dealer's card last:

```
> python -m blackjack A 7 9
HIT  (soft 18 vs 9)
```

This is plain basic strategy. Add `--tc 2` to adjust for a true count you already
know. For later decisions give the whole hand (`5 4 3 10` is 5,4,3 against a 10).

## Counting a shoe

Run `python -m blackjack --decks 6` with no cards to track a shoe. Every card you
enter is counted once, and advice uses the resulting true count.

| Enter | Meaning |
| --- | --- |
| `A 7 9` | New hand: your two cards, then the dealer's |
| `h 5` | You drew a 5 |
| `p 3` | You split and this hand got a 3; repeat for the other hand |
| `s 10 4 K` | Other cards seen: other players, dealer's hole card and draws |
| `c` | Show the count |
| `u` | Undo the last entry |
| `n` | New shoe |
| `q` | Quit |

Enter every card you see, or the count will be wrong. The true count is the
running count divided by the exact number of decks not yet seen, and it includes
the cards in the current hand. An index play applies once the true count reaches
its index.

## Table rules

The charts cover 4-8 decks with a dealer who peeks for blackjack. By default the
dealer hits soft 17, and double after split and late surrender are allowed.

| Flag | Meaning |
| --- | --- |
| `--s17` | Dealer stands on soft 17 |
| `--no-das` | No double after split |
| `--no-surrender` | Surrender not offered |

The charts and count indices are in `blackjack/strategy.py`.

## Tests

```
python -m unittest
```
