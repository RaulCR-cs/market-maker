import unittest

import numpy as np

import play
from sim import run


def typed(*lines):
    """answers the game's prompts with these lines, then keeps pressing enter"""
    queue = list(lines)
    return lambda prompt: queue.pop(0) if queue else ""


class Play(unittest.TestCase):
    def test_quoting_through_a_function_matches_fixed_settings(self):
        fixed, _ = run(600, 0.4, 0.02, seed=3)
        called, _ = run(600, 9.9, 9.9, seed=3, quote=lambda t, inv, profit: (0.4, 0.02))
        np.testing.assert_array_equal(fixed, called)

    def test_typing_the_bots_settings_ties_it(self):
        you, bot = play.play(typed("0.6 0.05"), say=lambda *a: None, seed=5)
        self.assertEqual(you, bot)
        self.assertEqual(bot, run(play.STEPS, 0.6, 0.05, seed=5)[0][-1])

    def test_one_number_changes_only_the_spread_and_junk_is_asked_again(self):
        said = []
        you, _ = play.play(typed("lots", "-1", "nan", "1 2 3", "0.8"), say=said.append, seed=5)
        self.assertEqual(sum("spread" in s and "Type" in s for s in said), 4)
        self.assertEqual(you, run(play.STEPS, 0.8, play.START[1], seed=5)[0][-1])

    def test_running_out_of_input_keeps_the_last_settings(self):
        def closed(prompt):
            raise EOFError
        you, _ = play.play(closed, say=lambda *a: None, seed=5)
        self.assertEqual(you, run(play.STEPS, *play.START, seed=5)[0][-1])


if __name__ == "__main__":
    unittest.main()
