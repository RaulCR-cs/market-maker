"""does the textbook market making model beat my hand tuned spread?

avellaneda and stoikov (2008), see as_gamma in sim.py. gamma and tau picked on seeds 5000 to 7999,
then tested on 0 to 999 in three markets against the best fixed spreads from FINDINGS.md and the
widen only rule. the paper has no informed trader, this sim does. the 0.6 spread with 3 times the
skew is there to see what selling stock off harder costs on its own.

  python -m experiments.avellaneda_stoikov      # about 5 minutes on one core, writes results/as.json
"""
import json

import numpy as np

from sim import run

TUNE, TEST = range(5000, 8000), range(1000)
GAMMAS, TAUS = (0.02, 0.05, 0.1, 0.2, 0.5), (10, 25, 50, 100)
MARKETS = {
    "steady": dict(),
    "calm and wild": dict(bursts=True),
    "wild brings informed traders": dict(bursts=True, informed_wild=0.30),
}


def finals(seeds, spread=0.6, skew=0.05, **kw):
    """final profit of each day"""
    return np.array([run(2000, spread, skew, s, **kw)[0][-1] for s in seeds])


def main():
    print("tuning on seeds 5000 to 7999, calm and wild market")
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
        "0.6, sells stock off 3x harder": dict(spread=0.6, skew=0.15),
        f"Avellaneda-Stoikov (gamma {g}, tau {tau})": dict(as_gamma=g, as_tau=tau),
    }
    out = {"picked": {"gamma": g, "tau": tau},
           "tuning": [{"gamma": a, "tau": b, "profit_per_risk": float(v)} for (a, b), v in tune.items()],
           "days": len(TEST), "tune_days": len(TUNE), "markets": {}}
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
        width = np.mean([run(2000, 0.6, 0.05, s, trace=True, as_gamma=g, as_tau=tau, **mkw)[2]["spread"].mean() for s in TEST])
        out.setdefault("as_spread", {})[market] = float(width)
        print(f"  average Avellaneda-Stoikov spread {width:.2f}")
    with open("results/as.json", "w") as fh:
        json.dump(out, fh, indent=1)
    print("\nsaved results/as.json")


if __name__ == "__main__":
    main()
