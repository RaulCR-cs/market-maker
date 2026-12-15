"""How much does a gain measured on 150 days move from one block of days to the next?

x0.25 markout on the 0.6 spread made +6.1 a day over plain 0.6 on the tuning days
(seeds 5000 to 5149) and nothing on the test days. This reruns that comparison, calm and wild
market, on nine blocks of 150 days.

  python -m experiments.seed_blocks     # about a minute on 8 workers
"""
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from sim import run

STARTS = (0, 150, 300, 1000, 2000, 5000, 5150, 6000, 7000)


def gain(seed):
    plain = run(2000, 0.6, 0.05, seed, bursts=True)[0][-1]
    charged = run(2000, 0.6, 0.05, seed, bursts=True, markout=20, markout_c=0.25)[0][-1]
    return charged - plain


def main():
    with ProcessPoolExecutor(min(8, os.cpu_count())) as pool:
        for start in STARTS:
            d = np.array(list(pool.map(gain, range(start, start + 150), chunksize=10)))
            print(f"seeds {start} to {start + 149}: gain {d.mean():+5.1f} a day (se {d.std() / len(d) ** 0.5:.1f})")


if __name__ == "__main__":
    main()
