"""can the bot set its own spread from how jumpy the market's been?

four rules (plain, triple on jump, adaptive, widen only) at spreads 0.4, 0.6 and 1.0, in a steady
and a calm/wild market, 1,000 days each. settings were picked on seeds 5000 to 5149 only, and each
rule is compared with plain on the same seed so the day's luck cancels out.

  python -m experiments.adapt     # prints a table, writes results/adapt.json and out/adapt_day.json
"""
import json
import os

import numpy as np

from sim import run

SEEDS = range(1000)
SKEW = 0.05
BASES = (0.4, 0.6, 1.0)
RULES = {
    "plain": {},
    "triple on jump": dict(widen=3.0, big_move=0.5, cooldown=20),
    "adaptive": dict(adapt=True, lo=0.5, hi=3.0),
    "widen only": dict(adapt=True, lo=1.0, hi=3.0),
}

out = {"days": len(SEEDS), "steps": 2000, "markets": {}}
for market, bursts in (("steady", False), ("bursts", True)):
    print(f"\n{market} market")
    print(f"{'rule':22s} {'mean':>6s} {'std':>6s} {'p/risk':>6s} {'losing':>7s} {'vs plain':>9s} {'se':>4s} "
          f"{'x wild':>6s} {'x calm':>6s}")
    rows = {}
    for base in BASES:
        plain = None
        for rule, kw in RULES.items():
            finals, wild_x, calm_x = [], [], []
            for s in SEEDS:
                pnl, _, tr = run(2000, base, SKEW, s, bursts=bursts, trace=True, **kw)
                finals.append(pnl[-1])
                if tr["wild"].any():
                    wild_x.append(tr["spread"][tr["wild"]].mean() / base)
                calm_x.append(tr["spread"][~tr["wild"]].mean() / base)
            f = np.array(finals)
            if plain is None:
                plain = f
            d = f - plain
            r = {"mean": float(f.mean()), "std": float(f.std()), "losing": int(np.sum(f < 0)),
                 "diff": float(d.mean()), "diff_se": float(d.std() / len(d) ** 0.5),
                 "spread_x_wild": float(np.mean(wild_x)) if wild_x else None,
                 "spread_x_calm": float(np.mean(calm_x))}
            rows[f"{base} {rule}"] = r
            wx = f"{r['spread_x_wild']:6.2f}" if wild_x else "     -"
            print(f"{base} {rule:18s} {r['mean']:6.1f} {r['std']:6.1f} {r['mean'] / r['std']:6.2f} "
                  f"{r['losing']:7d} {r['diff']:+9.1f} {r['diff_se']:4.1f} {wx} {r['spread_x_calm']:6.2f}")
    out["markets"][market] = rows

os.makedirs("out", exist_ok=True)
with open("results/adapt.json", "w") as fh:
    json.dump(out, fh, indent=1)
print("\nsaved results/adapt.json")

# one example day for the chart: spread 1.0, calm and wild market, adaptive rule
DAY_SEED = 3
pnl, inv, tr = run(2000, 1.0, SKEW, DAY_SEED, bursts=True, trace=True, **RULES["adaptive"])
plain_pnl, _ = run(2000, 1.0, SKEW, DAY_SEED, bursts=True)
with open("out/adapt_day.json", "w") as fh:
    json.dump({"seed": DAY_SEED, "base": 1.0, "spread": [round(float(v), 4) for v in tr["spread"]],
               "wild": [bool(v) for v in tr["wild"]], "true": [round(float(v), 3) for v in tr["true"]],
               "pnl": [round(float(v), 2) for v in pnl], "plain_pnl": [round(float(v), 2) for v in plain_pnl]}, fh)
print("saved out/adapt_day.json")
