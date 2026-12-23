"""does the charge for getting picked off push itself higher on a fixed spread?

charging widens the spread, so fewer random traders show up and more of the trades left are with
the one who knows the real price. that could raise the cost and push the charge up again.

  python -m experiments.feedback     # about a minute, writes results/feedback.json
"""
import json
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from experiments.learn import MARKETS
from sim import run

SEEDS = range(3000)
CHARGES = (0.0, 0.25, 0.5, 1.0, 1.5)


def day(args):
    """average cost per trade, average spread quoted and profit over one day"""
    seed, c, mkw = args
    p, _, tr = run(2000, 0.6, 0.05, seed, trace=True, markout=20, markout_c=c, **mkw)
    return tr["adverse"][500:].mean(), tr["spread"][500:].mean(), p[-1]     # skips the warm up


def long_day(args):
    """does it keep climbing? cost per trade in each quarter of a day four times as long"""
    seed, c = args
    cost = run(8000, 0.6, 0.05, seed, trace=True, markout=20, markout_c=c)[2]["adverse"]
    return cost.reshape(4, -1).mean(1)


def main():
    out = {"days": len(SEEDS), "spread": 0.6, "markets": {}}
    with ProcessPoolExecutor(min(8, os.cpu_count())) as pool:
        out["long_day"] = {}
        for c in CHARGES:
            r = np.array(list(pool.map(long_day, [(s, c) for s in range(400)], chunksize=10)))
            out["long_day"][str(c)] = [float(x) for x in r.mean(0)]     # cost in each quarter of the day
            print(f"  long day x{c}: " + "  ".join(f"{x:.3f}" for x in r.mean(0)))

        for market, mkw in MARKETS.items():
            rows, plain = {}, None
            print(market)
            for c in CHARGES:
                r = np.array(list(pool.map(day, [(s, c, mkw) for s in SEEDS], chunksize=50)))
                if plain is None:
                    plain = r[:, 0]
                more = r[:, 0] - plain
                rows[str(c)] = {"cost": float(r[:, 0].mean()), "spread": float(r[:, 1].mean()),
                                "profit": float(r[:, 2].mean()), "cost_vs_no_charge": float(more.mean()),
                                "se": float(more.std(ddof=1) / len(more) ** 0.5)}
                k = rows[str(c)]
                print(f"  x{c:<5} cost per trade {k['cost']:.4f} ({k['cost_vs_no_charge']:+.4f}, se {k['se']:.4f})  "
                      f"spread {k['spread']:.3f}  profit {k['profit']:.1f}")
            out["markets"][market] = rows

    os.makedirs("results", exist_ok=True)
    with open("results/feedback.json", "w") as fh:
        json.dump(out, fh, indent=1)
    print("saved results/feedback.json")


if __name__ == "__main__":
    main()
