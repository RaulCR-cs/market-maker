"""the browser version of the game"""
import subprocess
import sys
import unittest
from pathlib import Path

import play
import readme_numbers
import web
from sim import duel, run

ROOT = Path(__file__).resolve().parent.parent


class Web(unittest.TestCase):
    def test_a_new_day_starts_at_round_one(self):
        got = web.turn([], seed=5)
        self.assertEqual((got["done"], got["round"], got["profit"], got["holding"]), (False, 1, 0.0, 0))

    def test_each_round_matches_the_terminal_game(self):
        said = []
        play.play(lambda prompt: "0.4 0.02", say=said.append, seed=5)
        for n in range(20):
            got = web.turn([[0.4, 0.02]] * n, seed=5)
            self.assertEqual(said[n], f"round {got['round']} of 20 | profit about {got['profit']:.2f} | holding {got['holding']:+d}")

    def test_twenty_rounds_finish_the_day(self):
        got = web.turn([[0.6, 0.05]] * 20, seed=5)
        end = run(play.STEPS, 0.6, 0.05, seed=5)[0][-1]
        self.assertEqual((got["done"], got["profit"], got["bot_profit"]), (True, end, end))

    def test_a_finished_chart_ends_on_the_scores(self):
        got = web.turn([[0.2, 0.0]] * 20, seed=4)
        self.assertEqual((got["you"][-1], got["bot"][-1]), (got["profit"], got["bot_profit"]))
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn(f"POINTS = {len(got['you'])};", page)

    def test_the_chart_keeps_up_with_the_profit_shown(self):
        for shared in (False, True):
            done = web.turn([[0.2, 0.0]] * 20, seed=4, shared=shared)
            for n in (1, 3, 19):
                got = web.turn([[0.2, 0.0]] * n, seed=4, shared=shared)
                self.assertEqual(got["you"][-1], got["profit"], (shared, n))
                # the same points as the finished day, so both lines stop at this round
                self.assertEqual(got["you"], done["you"][:n * 15 + 1], (shared, n))
                self.assertEqual(got["bot"], done["bot"][:n * 15 + 1], (shared, n))

    def test_the_lines_grow_a_round_at_a_time(self):
        got = web.turn([[0.2, 0.0]] * 3, seed=5)
        self.assertEqual((len(got["you"]), len(got["bot"])), (46, 46))

    def test_in_one_market_the_bot_answers_your_last_spread(self):
        self.assertEqual(web.turn([], 5, shared=True)["bot_spread"], web.OPEN)
        self.assertEqual(web.turn([[0.6, 0.05]], 5, shared=True)["bot_spread"], web.REPLY[0.6])
        self.assertEqual(web.turn([[0.6, 0.05], [0.05, 0.0]], 5, shared=True)["bot_spread"], web.REPLY[0.2])

    def test_the_bot_table_matches_the_saved_results(self):
        saved = readme_numbers.load("rival")
        best = saved["markets"]["steady"]["best_reply"]
        self.assertEqual(web.REPLY, dict(zip(saved["grid"], best)))

    def test_one_market_game_matches_the_market(self):
        choices = [[0.4, 0.02]] * 20
        got = web.turn(choices, 5, shared=True)
        theirs = [web.OPEN] + [web.reply(0.4)] * 19
        pnl, inv = duel(play.STEPS, (0.0, 0.0), 5,
                        quote=lambda t, i, held: tuple(choices[0]) if i == 0 else (theirs[t // 150], 0.05))
        self.assertEqual((got["profit"], got["bot_profit"]), (pnl[-1, 0], pnl[-1, 1]))
        self.assertEqual((len(got["you"]), len(got["bot"])), (301, 301))
        half = web.turn(choices[:7], 5, shared=True)
        self.assertEqual(half["you"], got["you"][:106])
        self.assertEqual(half["holding"], inv[7 * 150 - 1, 0])

    def test_the_sim_loads_without_the_chart_library(self):
        code = "import sys; sys.modules['matplotlib'] = None; import web; print(web.turn([], 1)['round'])"
        out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), "1", out.stderr)


if __name__ == "__main__":
    unittest.main()
