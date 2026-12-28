import unittest

from blackjack import Action, Count, Rules, parse_cards, recommend, should_insure
from blackjack.session import Session

H, S, D, P, R = (
    Action.HIT, Action.STAND, Action.DOUBLE, Action.SPLIT, Action.SURRENDER,
)
S17 = Rules(hit_soft_17=False)
NO_SURRENDER = Rules(late_surrender=False)


class CountTest(unittest.TestCase):
    def test_full_deck_is_balanced(self):
        deck = [2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10, 11] * 4
        self.assertEqual(Count(6).add(deck), Count(6, running=0, seen=52))

    def test_true_count_uses_decks_left(self):
        count = Count(6).add([5] * 6 + [8] * 98)  # two decks gone
        self.assertEqual((count.running, count.true), (6, 1.5))

    def test_cannot_exceed_shoe(self):
        with self.assertRaises(ValueError):
            Count(4).add([8] * 208)


class IndexPlayTest(unittest.TestCase):
    def test_index_plays(self):
        for text, rules, index, above, below in [
            ("10 6 10", NO_SURRENDER, 0, S, H), ("10 5 10", NO_SURRENDER, 4, S, H),
            ("10 5 10", Rules(), 0, R, H), ("10 4 10", Rules(), 3, R, H),
            ("10 5 A", Rules(), -1, R, H), ("10 5 A", S17, 2, R, H),
            ("10 2 3", Rules(), 2, S, H), ("10 2 6", Rules(), -3, S, H),
            ("10 2 6", S17, -1, S, H), ("6 5 A", S17, 1, D, H),
            ("6 4 A", Rules(), 3, D, H), ("5 5 10", Rules(), 4, D, H),
            ("K K 6", Rules(), 4, P, S), ("A 8 6", Rules(), 0, D, S),
        ]:
            *hand, dealer = parse_cards(text)
            with self.subTest(cards=text, rules=rules):
                self.assertEqual(recommend(hand, dealer, rules, index), above)
                self.assertEqual(recommend(hand, dealer, rules, index - 0.1), below)

    def test_hands_below_8_never_double(self):
        for hand in ([2, 3], [2, 4], [2, 5], [3, 4]):
            with self.subTest(hand=hand):
                self.assertEqual(recommend(hand, 6, true_count=6), H)

    def test_surrender_falls_back_to_index_play(self):
        self.assertEqual(recommend([10, 3, 2], 10, true_count=4), S)
        self.assertEqual(recommend([10, 3, 2], 10, true_count=3), H)

    def test_insurance(self):
        self.assertTrue(should_insure(11, 3))
        self.assertFalse(should_insure(11, 2.9))
        self.assertFalse(should_insure(10, 5))


class SessionTest(unittest.TestCase):
    def setUp(self):
        self.session = Session()

    def count(self):
        return self.session.state.count.running, self.session.state.count.seen

    def test_each_card_is_counted_once(self):
        self.assertTrue(self.session.handle("5 4 10").startswith("HIT"))
        self.assertEqual(self.count(), (1, 3))
        self.assertTrue(self.session.handle("h 2").startswith("HIT"))
        self.assertEqual(self.count(), (2, 4))
        self.session.handle("s10K3")
        self.assertEqual(self.count(), (1, 7))
        self.session.handle("u")
        self.assertEqual(self.count(), (2, 4))
        self.session.handle("n")
        self.assertEqual(self.count(), (0, 0))

    def test_count_changes_advice(self):
        self.assertTrue(self.session.handle("10 2 3").startswith("HIT"))
        self.session.handle("s " + "5 " * 20)
        reply = self.session.handle("10 2 3")
        self.assertTrue(reply.startswith("STAND"))
        self.assertIn("basic is HIT", reply)
        self.assertIn("TAKE INSURANCE", self.session.handle("10 9 A"))

    def test_split_hands(self):
        self.assertTrue(self.session.handle("8 8 6").startswith("SPLIT"))
        self.assertTrue(self.session.handle("p 3").startswith("DOUBLE"))
        self.assertTrue(self.session.handle("h 10").startswith("STAND"))
        self.assertTrue(self.session.handle("p 10").startswith("STAND"))
        self.assertEqual(self.count(), (0, 6))

    def test_no_surrender_or_disallowed_double_after_split(self):
        session = Session(Rules(double_after_split=False))
        session.handle("8 8 10")
        self.assertFalse(session.handle("p 7").startswith("SURRENDER"))
        self.assertTrue(session.handle("p 3").startswith("HIT"))

    def test_split_aces_get_one_card(self):
        self.session.handle("A A 6")
        self.assertTrue(self.session.handle("p 5").startswith("STAND"))

    def test_bust(self):
        self.session.handle("10 6 10")
        self.assertTrue(self.session.handle("h K").startswith("BUST"))
        with self.assertRaises(ValueError):
            self.session.handle("h 2")

    def test_bad_input_leaves_count_alone(self):
        for line in ("h 5", "p 5", "u", "10 6", "5 4 3 10", "s", "s 5 x", "foo"):
            with self.subTest(line=line), self.assertRaises(ValueError):
                self.session.handle(line)
        self.session.handle("10 6 9")
        with self.assertRaises(ValueError):
            self.session.handle("p 5")
        self.assertEqual(self.count(), (0, 3))


if __name__ == "__main__":
    unittest.main()
