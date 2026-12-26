"""the market with more than one bot in it"""
import unittest

import numpy as np

import readme_numbers
from experiments import rival
from sim import duel, run


def trades(spreads, seed=3, **kw):
    """every fill of the day as (step, bot, side, price)"""
    got = []

    def watch(t, est, fills):
        got.extend((t, *f) for f in fills)

    duel(2000, spreads, seed, watch=watch, **kw)
    return got


class Duel(unittest.TestCase):
    def test_one_bot_alone_is_the_old_market(self):
        for seed in range(3):
            for kw in ({}, {"bursts": True}, {"bursts": True, "informed_wild": 0.3}):
                with self.subTest(seed=seed, **kw):
                    pnl, inv = duel(2000, [0.6], seed, **kw)
                    old_pnl, old_inv = run(2000, 0.6, 0.05, seed, **kw)
                    np.testing.assert_array_equal(pnl[:, 0], old_pnl)
                    np.testing.assert_array_equal(inv[:, 0], old_inv)

    def test_a_rival_nobody_can_afford_changes_nothing(self):
        pnl, _ = duel(2000, [0.6, 60.0], 4)
        np.testing.assert_array_equal(pnl[:, 0], run(2000, 0.6, 0.05, 4)[0])
        self.assertTrue((pnl[:, 1] == 0).all())

    def test_the_tighter_bot_gets_more_of_the_trades(self):
        who = [f[1] for f in trades([0.4, 0.8])]
        self.assertGreater(who.count(0), 2 * who.count(1))

    def test_equal_bots_share_the_trades(self):
        who = [f[1] for s in range(10) for f in trades([0.6, 0.6], seed=s)]
        self.assertAlmostEqual(who.count(0) / len(who), 0.5, delta=0.05)

    def test_only_one_bot_trades_at_a_time_unless_the_informed_sweeps(self):
        def most_at_once(got):
            steps = [f[0] for f in got]
            return max(steps.count(t) for t in set(steps))

        self.assertLessEqual(most_at_once(trades([0.3, 0.3, 0.3])), 2)        # one random, one informed
        self.assertGreater(most_at_once(trades([0.3, 0.3, 0.3], sweep=True)), 2)

    def test_the_profit_adds_up(self):
        # cash from every fill plus stock at the true price. only bot 0 trades with no rival in reach
        cash = stock = 0.0
        for _, who, side, price in trades([0.6, 60.0], seed=8):
            cash -= side * price
            stock += side
        true = 100 + 0.2 * np.random.default_rng([8, 1]).standard_normal((2000, 2))[:, 0].sum()
        self.assertAlmostEqual(duel(2000, [0.6, 60.0], 8)[0][-1, 0], cash + stock * true, places=6)


class Saved(unittest.TestCase):
    def test_saved_grid_still_matches_the_simulation(self):
        d = readme_numbers.load("rival")
        i, j = rival.GRID.index(0.6), rival.GRID.index(0.5)
        got = np.mean([rival.pair((0.5, 0.6, seed, {}))[1] for seed in rival.TUNE])
        self.assertAlmostEqual(got, d["markets"]["steady"]["profit"][i][j], places=6)


class Tuners(unittest.TestCase):
    def test_each_round_has_a_wider_and_a_tighter_half(self):
        bot = rival.Tuner(0.6, 7, 0, 20)
        for r in range(20):
            arms = {bot.arm(2 * rival.BLOCK * r), bot.arm(2 * rival.BLOCK * r + rival.BLOCK)}
            self.assertEqual(arms, {1, -1})

    def test_two_bots_dont_test_in_step(self):
        a, b = rival.Tuner(0.6, 7, 0, 200), rival.Tuner(0.6, 7, 1, 200)
        same = np.mean([a.arm(2 * rival.BLOCK * r) == b.arm(2 * rival.BLOCK * r) for r in range(200)])
        self.assertTrue(0.35 < same < 0.65)

    def test_price_war_stops_when_a_spread_comes_back(self):
        # replies by grid position: 0 and 1 answer upwards, 2 to 4 undercut
        best = [3, 0, 1, 2, 3]
        self.assertEqual(rival.price_war(best, 4), [4, 3, 2, 1, 0, 3])


if __name__ == "__main__":
    unittest.main()
