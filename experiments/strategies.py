"""each strategy over 200 random seeds: average profit, risk and sharpe.
one run can get lucky so each one gets 200 and the table compares averages.

  python -m experiments.strategies      # prints a table, saves out/strategies.png and results/strategies.json
"""
import os
import numpy as np
import matplotlib.pyplot as plt
from sim import run

STRATS = {"0.2, no skew": (0.2, 0.0), "0.2 + skew": (0.2, 0.05), "0.4 + skew": (0.4, 0.05), "0.6 + skew": (0.6, 0.05), "0.8 + skew": (0.8, 0.05), "1.0 + skew": (1.0, 0.05), "1.5 + skew": (1.5, 0.05)}
SEEDS = range(200)

results = {}
for name, (spread, skew) in STRATS.items():
    finals, maxinv = [], []
    for s in SEEDS:
        pnl, inv = run(2000, spread, skew, s)
        finals.append(pnl[-1]); maxinv.append(np.abs(inv).max())
    f = np.array(finals)
    results[name] = f
    print(f"{name:18s} mean {f.mean():8.1f} | std {f.std():7.1f} | Sharpe-ish {f.mean() / f.std():5.2f} | "
          f"losing runs {np.mean(f < 0):5.1%} | avg max inventory {np.mean(maxinv):5.1f}")

os.makedirs("out", exist_ok=True)
# every run's final profit, for chart_market_maker.py (draws assets/strategies.png)
import json
with open("results/strategies.json", "w") as fh:
    json.dump({"days": len(SEEDS), "steps": 2000, "results": {k: [round(float(x), 2) for x in v] for k, v in results.items()}}, fh)
plt.figure(figsize=(8, 4.5))
plt.boxplot(list(results.values()))
plt.xticks(range(1, len(results) + 1), list(results.keys()))
plt.axhline(0, color="grey", lw=0.8); plt.ylabel("Final profit (200 runs each)")
plt.title("Which spread wins? Profit across 200 simulated days"); plt.tight_layout()
plt.savefig("out/strategies.png", dpi=120); print("saved out/strategies.png")
