"""The multi-worker scripts load numpy with one thread, so each worker stays small."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ['experiments.adverse', 'experiments.feedback', 'experiments.learn', 'experiments.learn_spread', 'experiments.rival', 'experiments.seed_blocks', 'experiments.spreads']
WATCH = """
import os, sys
class Watch:
    def find_spec(self, name, path=None, target=None):
        if name == "numpy":
            sys.meta_path.remove(self)
            print(os.environ.get("OPENBLAS_NUM_THREADS"))
sys.meta_path.insert(0, Watch())
__import__(sys.argv[1])
"""


class OneThread(unittest.TestCase):
    def test_numpy_loads_with_one_thread(self):
        env = {k: v for k, v in os.environ.items() if k != "OPENBLAS_NUM_THREADS"}
        for name in SCRIPTS:
            with self.subTest(name):
                out = subprocess.run([sys.executable, "-c", WATCH, name], cwd=ROOT, env=env,
                                     capture_output=True, text=True, check=True).stdout
                self.assertEqual(out.split()[0], "1")


if __name__ == "__main__":
    unittest.main()
