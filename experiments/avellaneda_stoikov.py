"""Does the textbook market-making model beat my hand-tuned spread?

Avellaneda and Stoikov (2008) work out the best quotes for a market maker who dislikes
risk: lean the mid against inventory by gamma * variance * horizon, and quote a spread that
grows with risk aversion and with how fast traders drop off as the quote widens. See the
as_gamma notes in sim.py for how it's set up here.

Steps:
  1. Pick gamma and tau on seeds 5000 to 5149 only, in the calm and wild market, by best
     profit / risk. These days are never used again.
  2. Test on seeds 0 to 999 in three markets: steady, calm and wild, and calm and wild where
     the informed trader shows up twice as often (0.30 a step) during wild stretches.
  3. Compare with the best fixed spreads from FINDINGS.md (0.6 and 1.0 with skew 0.05) and
     the widen-only rule from experiments/adapt.py, each on the same seeds.

The paper's model has no informed trader, so its spread only pays for inventory risk. This
sim has adverse selection too, which is a fair test of whether the formula still holds up.

  python -m experiments.avellaneda_stoikov      # about 2 minutes, writes out/as.json
"""
import json
import os

import numpy as np

from sim import run

TUNE, TEST = range(5000, 5150), range(1000)
GAMMAS, TAUS = (0.02, 0.05, 0.1, 0.2, 0.5), (10, 25, 50, 100)
MARKETS = {
    "steady": dict(),
    "calm and wild": dict(bursts=True),
    "wild brings informed traders": dict(bursts=True, informed_wild=0.30),
}


def finals(seeds, spread=0.6, skew=0.05, **kw):
    """Final profit of each simulated day."""
    return np.array([run(2000, spread, skew, s, **kw)[0][-1] for s in seeds])


def main():
    print("tuning on seeds 5000 to 5149, calm and wild market")
    tune = {}
    for g in GAMMAS:
        for tau in TAUS:
            f = finals(TUNE, bursts=True, as_gamma=g, as_tau=tau)
            tune[(g, tau)] = f.mean() / f.std()
            print(f"  gamma {g:<5} tau {tau:<4} mean {f.mean():6.1f}  profit/risk {tune[(g, tau)]:.2f}")
    g, tau = max(tune, key=tune.get)
    print(f"picked gamma {g}, tau {tau}")

    rules = {
        "fixed 0.6": dict(spread=0.6),
        "fixed 1.0": dict(spread=1.0),
        "widen only 1.0": dict(spread=1.0, adapt=True, lo=1.0, hi=3.0),
        f"Avellaneda-Stoikov (gamma {g}, tau {tau})": dict(as_gamma=g, as_tau=tau),
    }
    out = {"picked": {"gamma": g, "tau": tau},
           "tuning": [{"gamma": a, "tau": b, "profit_per_risk": float(v)} for (a, b), v in tune.items()],
           "days": len(TEST), "markets": {}}
    for market, mkw in MARKETS.items():
        print(f"\n{market}")
        base = None
        rows = {}
        for name, rkw in rules.items():
            f = finals(TEST, **mkw, **rkw)
            if base is None:
                base = f
            d = f - base
            rows[name] = {"mean": float(f.mean()), "std": float(f.std()), "losing": int((f < 0).sum()),
                          "vs_fixed_06": float(d.mean()), "se": float(d.std() / len(d) ** 0.5)}
            r = rows[name]
            print(f"  {name:36s} mean {r['mean']:6.1f}  std {r['std']:5.1f}  profit/risk {r['mean'] / r['std']:.2f}  "
                  f"losing {r['losing']:4d}  vs fixed 0.6 {r['vs_fixed_06']:+6.1f} (se {r['se']:.1f})")
        out["markets"][market] = rows
    os.makedirs("out", exist_ok=True)
    with open("out/as.json", "w") as fh:
        json.dump(out, fh, indent=1)
    print("\nsaved out/as.json")


if __name__ == "__main__":
    main()
