"""Does the textbook model catch up once its spread pays for the informed trader?

Last test, Avellaneda and Stoikov (2008) lost to a plain 0.6 spread by 7 to 11 a day, because
the paper has no informed trader and its spread came out too tight. Two fixes:
  constant   add a fixed amount to the textbook spread (as_extra in sim.py)
  markout    the bot checks each fill a few steps later, measures how far the price moved
             against it, and adds twice its average cost per fill to the spread (markout in
             sim.py). It needs no settings for the market; it learns the cost as it trades.
The markout charge also goes on top of a plain fixed spread, to see if it helps a simple rule.

Steps:
  1. Pick every setting on seeds 5000 to 5149 in the calm and wild market, once by best
     profit / risk (how the textbook model was tuned last time) and once by most profit.
     These days are never used again.
  2. Test on seeds 0 to 999 in the same three markets as experiments/avellaneda_stoikov.py,
     each rule compared with the plain 0.6 spread on the same seed.

  python -m experiments.adverse     # about 5 minutes on 28 cores, writes results/adverse.json
"""
import json
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from sim import run

TUNE, TEST = range(5000, 5150), range(1000)
MARKETS = {
    "steady": dict(),
    "calm and wild": dict(bursts=True),
    "wild brings informed traders": dict(bursts=True, informed_wild=0.30),
}
GRIDS = {
    "textbook": [dict(as_gamma=0.5, as_tau=10)],                      # tuned last time, kept as is
    "textbook + constant": [dict(as_gamma=g, as_tau=10, as_extra=e)
                            for g in (0.2, 0.5, 1.0) for e in (0.1, 0.2, 0.3, 0.4)],
    "textbook + markout": [dict(as_gamma=g, as_tau=10, markout=m, markout_c=c)
                           for g in (0.2, 0.5, 1.0) for m in (5, 20) for c in (0.25, 0.5, 1.0)],
    "fixed + markout": [dict(spread=b, markout=20, markout_c=c)
                        for b in (0.2, 0.3, 0.4) for c in (0.25, 0.5, 1.0)],
}


def final(args):
    seed, kw = args
    kw = dict(kw)
    return run(2000, kw.pop("spread", 0.6), kw.pop("skew", 0.05), seed, **kw)[0][-1]


def finals(pool, seeds, **kw):
    """Final profit of each simulated day, in seed order."""
    return np.array(list(pool.map(final, [(s, kw) for s in seeds], chunksize=25)))


def cost_per_fill(seeds, **kw):
    """Average measured cost per fill in wild and calm stretches (markout rules only)."""
    wild, calm = [], []
    for s in seeds:
        kw2 = dict(kw)
        _, _, tr = run(2000, kw2.pop("spread", 0.6), 0.05, s, trace=True, **kw2)
        w = tr["wild"]
        if w.any():
            wild.append(tr["adverse"][w].mean())
        calm.append(tr["adverse"][~w].mean())
    return float(np.mean(wild)), float(np.mean(calm))


def main():
    out = {"days": len(TEST), "tuning": {}, "picked": {}, "markets": {}}
    with ProcessPoolExecutor() as pool:
        print("tuning on seeds 5000 to 5149, calm and wild market")
        for name, grid in GRIDS.items():
            scores = []
            for kw in grid:
                f = finals(pool, TUNE, bursts=True, **kw)
                scores.append({"settings": kw, "mean": float(f.mean()), "profit_per_risk": float(f.mean() / f.std())})
                print(f"  {name:34s} {kw}  mean {f.mean():6.1f}  profit/risk {f.mean() / f.std():.2f}")
            out["tuning"][name] = scores
            out["picked"][name] = max(scores, key=lambda r: r["profit_per_risk"])["settings"]
            print(f"  best profit / risk: {out['picked'][name]}")
            richest = max(scores, key=lambda r: r["mean"])["settings"]
            if richest != out["picked"][name]:
                out["picked"][name + ", most profit"] = richest
                print(f"  most profit: {richest}")
            print()
        f = finals(pool, TUNE, bursts=True, spread=0.6)
        out["tuning"]["fixed 0.6"] = {"mean": float(f.mean()), "profit_per_risk": float(f.mean() / f.std())}
        print(f"  fixed 0.6 on the same days: mean {f.mean():.1f}  profit/risk {f.mean() / f.std():.2f}\n")

        rules = {"fixed 0.6": dict(spread=0.6), "fixed 1.0": dict(spread=1.0), **out["picked"]}
        for market, mkw in MARKETS.items():
            print(market)
            base, rows = None, {}
            for name, rkw in rules.items():
                f = finals(pool, TEST, **mkw, **rkw)
                base = f if base is None else base
                d = f - base
                rows[name] = {"mean": float(f.mean()), "std": float(f.std()), "losing": int((f < 0).sum()),
                              "vs_fixed_06": float(d.mean()), "se": float(d.std() / len(d) ** 0.5)}
                r = rows[name]
                print(f"  {name:34s} mean {r['mean']:6.1f}  std {r['std']:5.1f}  profit/risk {r['mean'] / r['std']:.2f}  "
                      f"losing {r['losing']:4d}  vs fixed 0.6 {r['vs_fixed_06']:+6.1f} (se {r['se']:.1f})")
            out["markets"][market] = rows

    print("\nmeasured cost per fill (seeds 0 to 99), wild vs calm stretches")
    out["cost_per_fill"] = {}
    for market in ("calm and wild", "wild brings informed traders"):
        for name in ("textbook + markout", "fixed + markout"):
            w, c = cost_per_fill(range(100), **MARKETS[market], **out["picked"][name])
            out["cost_per_fill"][f"{market} | {name}"] = {"wild": w, "calm": c}
            print(f"  {market:30s} {name:34s} wild {w:.3f}  calm {c:.3f}")

    os.makedirs("results", exist_ok=True)
    with open("results/adverse.json", "w") as fh:
        json.dump(out, fh, indent=1)
    print("\nsaved results/adverse.json")


if __name__ == "__main__":
    main()
