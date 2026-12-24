"""the names at the end of the two lines on the web page have to be in the order they finished"""
import json
import pathlib
import re
import shutil
import subprocess
import unittest

PAGE = (pathlib.Path(__file__).parent.parent / "index.html").read_text(encoding="utf-8")


@unittest.skipUnless(shutil.which("node"), "needs node to run the page's javascript")
class EndLabels(unittest.TestCase):
    def place(self, you, bot):
        """the labels from top to bottom, on a chart where 1 of profit is 1 pixel"""
        found = re.search(r"^function endLabels\(.*?^}$", PAGE, re.M | re.S)
        self.assertIsNotNone(found, "index.html has no endLabels function")
        js = found.group() + f"\nconsole.log(JSON.stringify(endLabels({you}, {bot}, v => 200 - v)))"
        out = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout
        return sorted(json.loads(out), key=lambda e: e["y"])

    def test_a_close_win_for_the_bot_puts_the_bot_on_top(self):
        top, under = self.place(143.54, 143.67)
        self.assertEqual((top["name"], under["name"]), ("bot", "you"))
        self.assertGreaterEqual(under["y"] - top["y"], 14)

    def test_a_close_win_for_you_puts_you_on_top(self):
        top, under = self.place(143.67, 143.54)
        self.assertEqual((top["name"], under["name"]), ("you", "bot"))
        self.assertGreaterEqual(under["y"] - top["y"], 14)

    def test_a_tie_gets_one_label(self):
        self.assertEqual([e["name"] for e in self.place(12.5, 12.5)], ["both"])

    def test_lines_far_apart_keep_their_own_height(self):
        self.assertEqual(self.place(100, 20), [{"name": "you", "y": 104}, {"name": "bot", "y": 184}])


if __name__ == "__main__":
    unittest.main()
