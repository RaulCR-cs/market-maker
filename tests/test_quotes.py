"""your two prices have to stay apart and on the chart, however much you're holding"""
import json
import pathlib
import re
import shutil
import subprocess
import unittest

PAGE = (pathlib.Path(__file__).parent.parent / "index.html").read_text(encoding="utf-8")
LABEL = 60  # about how wide "sell +3.90" is drawn, in pixels


@unittest.skipUnless(shutil.which("node"), "needs node to run the page's javascript")
class Quotes(unittest.TestCase):
    def marks(self, spread, skew, holding, width, theirs=()):
        found = re.search(r"^function quoteMarks\(.*?^}$", PAGE, re.M | re.S)
        self.assertIsNotNone(found, "index.html has no quoteMarks function")
        mid = -skew * holding
        args = [mid - spread / 2, mid + spread / 2, list(theirs), mid, width]
        js = found.group() + f"\nconsole.log(JSON.stringify(quoteMarks(...{json.dumps(args)})))"
        out = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout
        return json.loads(out)

    def test_far_from_your_guess_the_two_prices_stay_apart(self):
        for holding in (-100, -19, 19, 100):
            for width in (320, 640):
                with self.subTest(holding=holding, width=width):
                    got = self.marks(0.2, 0.2, holding, width)
                    self.assertGreaterEqual(got["sell"] - got["buy"], 7)
                    self.assertGreaterEqual(got["buyLabel"], LABEL)
                    self.assertLessEqual(got["sellLabel"], width - LABEL)

    def test_the_bots_prices_stay_apart_and_on_the_chart(self):
        got = self.marks(0.2, 0.0, 0, 320, theirs=(3.3, 4.3))
        low, high = got["theirs"]
        self.assertGreaterEqual(high - low, 5)
        self.assertLessEqual(high, 320 - 2)

    def test_close_to_your_guess_the_scale_stays_as_it_was(self):
        got = self.marks(0.2, 0.0, 0, 640)
        self.assertAlmostEqual(got["sell"], 320 + 0.1 / 1.3 * (320 - 34))

    def test_no_spread_is_one_price(self):
        got = self.marks(0.0, 0.05, 3, 640)
        self.assertEqual(got["buy"], got["sell"])


if __name__ == "__main__":
    unittest.main()
