import unittest

import numpy as np

from sim import run

BASE = dict(markout=20, markout_c=0.0, trace=True)


def day(seed=1, steps=2000, **kw):
    return run(steps, 0.3, 0.05, seed, **{**BASE, **kw})


class LearnSpread(unittest.TestCase):
    def test_it_tries_a_bit_wider_then_a_bit_tighter(self):
        tr = day(steps=100, learn_spread=True)[2]
        np.testing.assert_allclose(tr["spread"][:50], 0.4)
        np.testing.assert_allclose(tr["spread"][50:], 0.2)

    def test_the_spread_moves_and_stays_in_bounds(self):
        tr = day(learn_spread=True, spread_step=0.5, spread_min=0.2, spread_max=0.8)[2]
        self.assertGreater(len(np.unique(tr["s"])), 1)
        self.assertGreaterEqual(tr["s"].min(), 0.2)
        self.assertLessEqual(tr["s"].max(), 0.8)

    def test_a_zero_step_keeps_the_starting_spread(self):
        tr = day(learn_spread=True, spread_step=0.0)[2]
        np.testing.assert_allclose(tr["s"], 0.3)

    def test_learning_both_takes_turns(self):
        tr = run(200, 0.3, 0.05, 1, markout=20, markout_c=1.0, trace=True, learn=True, learn_spread=True)[2]
        np.testing.assert_allclose(tr["spread"][:20], 0.4)    # no fill checked yet, so no charge
        self.assertTrue((tr["spread"][100:] >= 0.3 - 1e-9).all())   # charge being tested, spread left alone


if __name__ == "__main__":
    unittest.main()
