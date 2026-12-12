"""Does widening the spread after a big move help?

Same 200 simulated days as experiments/strategies.py. For each base spread, compare:
  plain (always the same spread) vs widen x2 / x3 for 20 steps after a big jump in our price estimate.

  python -m experiments.widen     # prints a table, saves out/widen.png
"""
import os
import numpy as np
import matplotlib.pyplot as plt
from sim import run

SEEDS = range(200)
SKEW = 0.05
CONFIGS = []  # (label, base spread, widen factor, big_move threshold)
for base in (0.4, 0.6, 1.0):
    CONFIGS.append((f"{base} plain", base, 1.0, 0.5))
    for widen in (2.0, 3.0):
        for thr in (0.3, 0.5):
            CONFIGS.append((f"{base} x{widen:g} after >{thr}", base, widen, thr))

results = {}
print(f"{'strategy':22s} {'mean':>7s} {'std':>6s} {'profit/risk':>11s} {'losing':>7s} {'avg max inv':>11s}")
for label, base, widen, thr in CONFIGS:
    finals, maxinv = [], []
    for s in SEEDS:
        pnl, inv = run(2000, base, SKEW, s, widen=widen, big_move=thr, cooldown=20)
        finals.append(pnl[-1]); maxinv.append(np.abs(inv).max())
    f = np.array(finals)
    results[label] = f
    print(f"{label:22s} {f.mean():7.1f} {f.std():6.1f} {f.mean() / f.std():11.2f} {np.mean(f < 0):7.1%} {np.mean(maxinv):11.1f}")

# chart: profit/risk for each base spread, plain vs the widen variants
os.makedirs("out", exist_ok=True)
# mean and std of final profit per strategy, for chart_market_maker.py (draws assets/widen.png)
import json
with open("out/widen.json", "w") as fh:
    json.dump({"days": len(SEEDS), "results": {k: {"mean": float(v.mean()), "std": float(v.std())} for k, v in results.items()}}, fh)
fig, ax = plt.subplots(figsize=(9, 4.5))
bases = (0.4, 0.6, 1.0)
variants = [("plain", 1.0, 0.5), ("x2 after >0.5", 2.0, 0.5), ("x3 after >0.5", 3.0, 0.5),
            ("x2 after >0.3", 2.0, 0.3), ("x3 after >0.3", 3.0, 0.3)]
w = 0.16
for i, (vname, widen, thr) in enumerate(variants):
    label_of = (lambda b: f"{b} plain") if widen == 1.0 else (lambda b, wd=widen, t=thr: f"{b} x{wd:g} after >{t}")
    vals = [results[label_of(b)].mean() / results[label_of(b)].std() for b in bases]
    ax.bar(np.arange(len(bases)) + (i - 2) * w, vals, w, label=vname)
ax.set_xticks(range(len(bases)), [f"base spread {b}" for b in bases])
ax.set_ylabel("Profit / risk (mean / std, 200 days)")
ax.axhline(0, color="grey", lw=0.8)
ax.set_title("Widening the spread after a big move")
ax.legend(fontsize=8, ncol=3); fig.tight_layout()
fig.savefig("out/widen.png", dpi=120); print("saved out/widen.png")
