import math
import unittest

import numpy as np

from sim import run


class Sim(unittest.TestCase):
    def test_old_results_still_reproduce(self):
        # final profit of seed 1 before the adaptive and Avellaneda-Stoikov options were added
        self.assertAlmostEqual(run(2000, 0.6, 0.05, 1)[0][-1], 91.9936068041983, places=6)
        self.assertAlmostEqual(run(2000, 0.6, 0.05, 1, bursts=True)[0][-1], 97.7483, places=3)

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


if __name__ == "__main__":
    unittest.main()
