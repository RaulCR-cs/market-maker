"""which spread earns the most? six spreads on the same 10,000 days, enough to split 0.6, 0.8 and 1.0.

  python -m experiments.spreads     # about a minute on 28 cores, prints a table
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from sim import run

SPREADS, DAYS = (0.2, 0.4, 0.6, 0.8, 1.0, 1.5), 10_000


def day(seed):
    return [run(2000, spread, 0.05, seed)[0][-1] for spread in SPREADS]


def main():
    with ProcessPoolExecutor() as pool:
        f = np.array(list(pool.map(day, range(DAYS), chunksize=50)))
    base = f[:, SPREADS.index(0.6)]
    for i, spread in enumerate(SPREADS):
        d = f[:, i] - base
        print(f"{spread}: mean {f[:, i].mean():6.1f}  losing {(f[:, i] < 0).mean():5.1%}  "
              f"vs 0.6 {d.mean():+6.1f} (se {d.std() / DAYS ** 0.5:.1f})")


if __name__ == "__main__":
    main()
