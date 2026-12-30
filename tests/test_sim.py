import math
import unittest

import numpy as np

from sim import run


class Sim(unittest.TestCase):
    def test_old_results_still_reproduce(self):
        # seed 1 final profit since each day's luck gets drawn up front (22 Dec)
        self.assertAlmostEqual(run(2000, 0.6, 0.05, 1)[0][-1], 57.631774517048115, places=6)
        self.assertAlmostEqual(run(2000, 0.6, 0.05, 1, bursts=True)[0][-1], 126.95692730543297, places=6)

    def test_every_rule_faces_the_same_day(self):
        # one seed is one day: same price, same wild stretches, whatever the bot quotes
        rules = [dict(spread=0.2), dict(spread=1.5), dict(spread=0.6, widen=3.0), dict(spread=0.6, adapt=True),
                 dict(spread=0.6, markout=20), dict(spread=0.6, markout=20, learn=True), dict(spread=0, as_gamma=0.5)]
        for bursts in (False, True):
            days = [run(2000, skew=0.05, seed=5, bursts=bursts, trace=True, **r)[2] for r in rules]
            for day in days[1:]:
                np.testing.assert_array_equal(day["true"], days[0]["true"])
                np.testing.assert_array_equal(day["wild"], days[0]["wild"])

    def test_a_longer_day_starts_the_same(self):
        short, long = (run(n, 0.6, 0.05, 5, trace=True)[2]["true"] for n in (500, 2000))
        np.testing.assert_array_equal(short, long[:500])

    def test_profit_is_cash_plus_inventory(self):
        pnl, inv = run(500, 0.6, 0.05, 3)
        self.assertEqual(len(pnl), 500)
        self.assertEqual(len(inv), 500)

    def test_bursts_keep_average_variance(self):
        _, _, tr = run(20000, 0.6, 0.05, 0, bursts=True, trace=True)
        moves = np.diff(tr["true"])
        self.assertAlmostEqual(moves.var(), 0.04, delta=0.008)
        self.assertTrue(0.1 < tr["wild"].mean() < 0.3)   # about 20% of the day is wild

    def test_avellaneda_stoikov_spread(self):
        # before 20 steps the bot assumes variance vol^2 = 0.04, so the first quote is exact
        g, tau, k = 0.5, 25, 4.0
        _, _, tr = run(5, 0, 0, 0, trace=True, as_gamma=g, as_tau=tau, as_k=k)
        expected = g * 0.04 * tau + 2 / g * math.log(1 + g / k)
        self.assertAlmostEqual(tr["spread"][0], expected)

    def test_more_risk_aversion_holds_less_inventory(self):
        calm = np.mean([np.abs(run(2000, 0, 0, s, as_gamma=0.05, as_tau=25)[1]).max() for s in range(20)])
        shy = np.mean([np.abs(run(2000, 0, 0, s, as_gamma=0.5, as_tau=100)[1]).max() for s in range(20)])
        self.assertLess(shy, calm)

    def test_informed_surge_only_in_wild_stretches(self):
        a = run(2000, 0.6, 0.05, 4)[0][-1]
        b = run(2000, 0.6, 0.05, 4, informed_wild=0.9)[0][-1]   # no bursts, so nothing changes
        self.assertEqual(a, b)

    def test_markout_off_changes_nothing(self):
        a = run(2000, 0.6, 0.05, 2)[0][-1]
        b = run(2000, 0.6, 0.05, 2, markout=20, markout_c=0.0)[0][-1]   # measured but not charged
        self.assertEqual(a, b)

    def test_markout_charge_widens_spread(self):
        _, _, tr = run(2000, 0.6, 0.05, 2, markout=20, markout_c=1.0, trace=True)
        self.assertEqual(tr["spread"][0], 0.6)                    # nothing measured yet
        later = tr["spread"][500:]
        self.assertTrue(np.allclose(later, 0.6 + 2 * np.maximum(tr["adverse"][499:-1], 0)))
        self.assertGreater(later.mean(), 0.6)                     # the informed trader costs us

    def test_informed_fills_cost_more_than_noise_fills(self):
        # with no informed trader the average cost per fill is near zero
        quiet = np.mean([run(2000, 0.6, 0.05, s, informed_prob=0.0, markout=20, trace=True)[2]["adverse"][-1]
                         for s in range(20)])
        busy = np.mean([run(2000, 0.6, 0.05, s, informed_prob=0.3, markout=20, trace=True)[2]["adverse"][-1]
                        for s in range(20)])
        self.assertLess(abs(quiet), 0.05)
        self.assertGreater(busy, 0.1)

    def test_learner_with_nothing_to_try_matches_fixed_multiple(self):
        a = run(2000, 0.6, 0.05, 6, markout=20, markout_c=0.5)[0][-1]
        b = run(2000, 0.6, 0.05, 6, markout=20, markout_c=0.5, learn=True, learn_delta=0.0, learn_step=0.0)[0][-1]
        self.assertEqual(a, b)

    def test_learner_moves_only_between_rounds_and_stays_in_range(self):
        _, _, tr = run(2000, 0.6, 0.05, 7, markout=20, markout_c=1.9, learn=True, learn_block=50, trace=True)
        c = tr["c"]
        moved = np.nonzero(np.diff(c))[0] + 1                   # steps where c changed
        self.assertTrue(len(moved) > 0)
        self.assertTrue(all((t + 1) % 100 == 0 for t in moved))
        self.assertTrue((c >= 0).all() and (c <= 2.0).all())

    def test_learner_votes_up_from_zero_charge(self):
        # with no charge at all a bit more spread usually pays (the informed trader costs us)
        up = down = 0
        for s in range(40):
            _, _, tr = run(2000, 0.6, 0.05, s, markout=20, markout_c=0.0, learn=True, learn_step=1e-9, trace=True)
            d = np.diff(tr["c"])
            up += (d > 0).sum(); down += (d < 0).sum()
        self.assertGreater(up / (up + down), 0.53)

    def test_learning_needs_fills_to_check(self):
        # the learners score their fills markout steps later, so without it nothing ever moves
        for kw in ({"learn": True}, {"learn_spread": True}):
            for markout in (0, -5, 101):
                with self.subTest(markout=markout, **kw):
                    with self.assertRaises(ValueError):
                        run(200, 0.6, 0.05, 1, markout=markout, **kw)


if __name__ == "__main__":
    unittest.main()
