import unittest

from blackjack import Action, Rules, parse_cards, recommend

H, S, D, P, R = (
    Action.HIT, Action.STAND, Action.DOUBLE, Action.SPLIT, Action.SURRENDER,
)
S17 = Rules(hit_soft_17=False)
NO_DAS = Rules(double_after_split=False)
NO_SURRENDER = Rules(late_surrender=False)


class RecommendTest(unittest.TestCase):
    def check(self, text, expected, rules=Rules()):
        *hand, dealer = parse_cards(text)
        with self.subTest(cards=text, rules=rules):
            self.assertEqual(recommend(hand, dealer, rules), expected)

    def test_common_hands(self):
        for text, expected in [
            ("2 3 6", H), ("6 3 2", H), ("6 3 3", D), ("6 4 9", D), ("6 4 10", H),
            ("10 2 3", H), ("10 2 4", S), ("10 6 6", S), ("10 6 7", H),
            ("10 7 10", S), ("A 2 5", D), ("A 7 9", H), ("A 7 7", S), ("A 9 6", S),
            ("A K 10", S), ("5 5 6", D), ("8 8 10", P), ("9 9 7", S), ("9 9 9", P),
            ("K Q 6", S), ("A A A", P),
        ]:
            self.check(text, expected)

    def test_soft_17_rule(self):
        for text, h17, s17 in [
            ("6 5 A", D, H), ("10 5 A", R, H), ("10 7 A", R, S),
            ("A 7 2", D, S), ("A 8 6", D, S), ("8 8 A", R, P),
        ]:
            self.check(text, h17)
            self.check(text, s17, S17)

    def test_double_after_split_rule(self):
        for text in ("2 2 2", "3 3 3", "4 4 5", "6 6 2"):
            self.check(text, P)
            self.check(text, H, NO_DAS)

    def test_surrender_rule(self):
        for text, fallback in [("10 6 10", H), ("10 7 A", S), ("8 8 A", P)]:
            self.check(text, R)
            self.check(text, fallback, NO_SURRENDER)

    def test_three_card_hands_cannot_double_or_surrender(self):
        for text, expected in [
            ("2 3 6 6", H), ("A 3 4 5", S), ("5 5 6 10", H), ("2 2 2 5", H),
        ]:
            self.check(text, expected)

    def test_every_hand_has_an_answer(self):
        for a in range(2, 12):
            for b in range(2, 12):
                for dealer in range(2, 12):
                    self.assertEqual(
                        recommend([a, b], dealer), recommend([b, a], dealer)
                    )

    def test_invalid_input(self):
        for hand, dealer in [([10], 5), ([10, 6, 10], 5), ([1, 6], 5), ([10, 6], 12)]:
            with self.subTest(hand=hand), self.assertRaises(ValueError):
                recommend(hand, dealer)


class ParseCardsTest(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(parse_cards("10 6 A"), [10, 6, 11])
        self.assertEqual(parse_cards("k,q,t,j"), [10] * 4)
        self.assertEqual(parse_cards("A79"), [11, 7, 9])

    def test_unknown_card(self):
        for text in ("1", "0", "X"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_cards(text)


if __name__ == "__main__":
    unittest.main()
