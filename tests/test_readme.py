import pathlib
import unittest

import readme_numbers
from sim import run

README = pathlib.Path(__file__).parent.parent / "README.md"


class Readme(unittest.TestCase):
    def test_quoted_numbers_match_the_saved_results(self):
        text = README.read_text(encoding="utf-8")
        for quote in readme_numbers.quotes():
            with self.subTest(quote):
                self.assertIn(quote, text)

    def test_what_it_says_in_words_still_holds(self):
        for text, ok in readme_numbers.claims():
            with self.subTest(text):
                self.assertTrue(ok)

    def test_settings_were_picked_on_enough_days(self):
        for name in ("adverse", "as", "learn"):
            with self.subTest(name):
                self.assertGreaterEqual(readme_numbers.load(name).get("tune_days", 150), 1000)

    def test_saved_results_still_match_the_simulation(self):
        # the first 3 days of a few saved runs, so a change in sim.py can't leave old results behind
        saved = readme_numbers.load("strategies")["results"]
        for name, spread, skew in (("0.2, no skew", 0.2, 0.0), ("0.6 + skew", 0.6, 0.05), ("1.0 + skew", 1.0, 0.05)):
            for seed in range(3):
                with self.subTest(name, seed=seed):
                    self.assertAlmostEqual(run(2000, spread, skew, seed)[0][-1], saved[name][seed], delta=0.006)


if __name__ == "__main__":
    unittest.main()
