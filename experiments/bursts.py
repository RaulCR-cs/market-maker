"""Does widening after a big move help more when the market has calm and wild stretches?

Same 200 simulated days and skew as experiments/widen.py, run twice: once in the steady market
(price step 0.2 every step) and once with bursts (calm 0.1, wild 0.4, same average variance).
Each widening run is compared with the plain run on the same seed, so the luck of the day cancels out.

  python -m experiments.bursts     # prints a table, writes out/bursts.json
"""
import json
import os

import numpy as np

from sim import run

SEEDS = range(200)
SKEW = 0.05
BASES = (0.4, 0.6, 1.0)
VARIANTS = [("plain", 1.0, 0.5), ("x2 after >0.5", 2.0, 0.5), ("x2 after >0.3", 2.0, 0.3), ("x3 after >0.5", 3.0, 0.5)]

out = {"days": len(SEEDS), "markets": {}}
for market, bursts in (("steady", False), ("bursts", True)):
    print(f"\n{market} market")
    print(f"{'strategy':20s} {'mean':>7s} {'std':>6s} {'profit/risk':>11s} {'losing':>7s} {'vs plain':>9s} {'se':>5s}")
    rows = {}
    for base in BASES:
        plain = None
        for vname, widen, thr in VARIANTS:
            f = np.array([run(2000, base, SKEW, s, widen=widen, big_move=thr, cooldown=20, bursts=bursts)[0][-1]
                          for s in SEEDS])
            if plain is None:
                plain = f
            diff = f - plain
            label = f"{base} {vname}"
            rows[label] = {"mean": float(f.mean()), "std": float(f.std()), "losing": float(np.mean(f < 0)),
                           "diff": float(diff.mean()), "diff_se": float(diff.std() / len(diff) ** 0.5)}
            r = rows[label]
            print(f"{label:20s} {r['mean']:7.1f} {r['std']:6.1f} {r['mean'] / r['std']:11.2f} {r['losing']:7.1%} "
                  f"{r['diff']:+9.1f} {r['diff_se']:5.1f}")
    out["markets"][market] = rows

os.makedirs("out", exist_ok=True)
with open("out/bursts.json", "w") as fh:
    json.dump(out, fh, indent=1)
print("\nsaved out/bursts.json")
