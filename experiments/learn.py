"""Can the bot pick its own markout multiple, so the charge for the informed trader needs no tuning?

The bot runs an A/B test while it trades (learn=True in sim.py): one block of 50 steps with the
multiple a bit higher, the next with it a bit lower, then it moves toward whichever block's
fills made more. Steps:
  1. Profit of a plain 0.6 spread with a fixed markout multiple from 0 to 1.5, on seeds 5000 to
     5149 in the calm and wild market. The best multiple is picked here and never retuned.
  2. Test on seeds 0 to 999 in the three markets, each against plain 0.6 on the same seed:
     the picked fixed multiple, and the learner starting fresh at 0.5 every day.
  3. A bot that keeps its multiple overnight. 25 bots each trade 40 days in a row (the same
     1,000 test seeds), starting at 0 or 1.5, with a learning step of 0.1 or 0.02.

  python -m experiments.learn     # about 10 minutes on 8 workers, writes results/learn.json
"""
import json
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from sim import run

TUNE, TEST = range(5000, 5150), range(1000)
BOTS, DAYS = 25, 40
MARKETS = {
    "steady": dict(),
    "calm and wild": dict(bursts=True),
    "wild brings informed traders": dict(bursts=True, informed_wild=0.30),
}
GRID = (0.0, 0.25, 0.5, 0.75, 1.0, 1.5)
MARKOUT = dict(markout=20)


def final(args):
    seed, kw = args
    return run(2000, 0.6, 0.05, seed, **kw)[0][-1]


def finals(pool, seeds, **kw):
    return np.array(list(pool.map(final, [(s, kw) for s in seeds], chunksize=25)))


def one_day_learner(args):
    """Final profit and the multiple the learner ended the day on."""
    seed, kw = args
    p, _, tr = run(2000, 0.6, 0.05, seed, trace=True, **kw)
    return p[-1], tr["c"][-1]


def bot(args):
    """One bot trading DAYS days in a row, keeping its multiple overnight.
    Bot b trades seeds b * DAYS to b * DAYS + DAYS - 1."""
    b, start, step, mkw = args
    c, profit, path = start, [], []
    for day in range(DAYS):
        p, _, tr = run(2000, 0.6, 0.05, b * DAYS + day, trace=True, learn=True,
                       markout_c=c, learn_step=step, **MARKOUT, **mkw)
        c = float(tr["c"][-1])
        profit.append(float(p[-1])); path.append(c)
    return profit, path


def compare(f, base):
    d = f - base
    return {"mean": float(f.mean()), "std": float(f.std()), "losing": int((f < 0).sum()),
            "vs_fixed_06": float(d.mean()), "se": float(d.std() / len(d) ** 0.5)}


def main():
    out = {"days": len(TEST), "bots": BOTS, "days_per_bot": DAYS, "tuning": {}, "markets": {}, "bots_kept": {}}
    with ProcessPoolExecutor(min(8, os.cpu_count())) as pool:
        print("tuning: plain 0.6 + fixed markout multiple, seeds 5000 to 5149, calm and wild")
        for c in GRID:
            f = finals(pool, TUNE, bursts=True, markout_c=c, **MARKOUT)
            out["tuning"][str(c)] = float(f.mean())
            print(f"  x{c:<5} mean {f.mean():6.1f}")
        best = float(max(GRID, key=lambda c: out["tuning"][str(c)]))
        out["picked_c"] = best
        print(f"  picked x{best}\n")

        for market, mkw in MARKETS.items():
            print(market)
            base = finals(pool, TEST, **mkw)
            rows = {"fixed 0.6": compare(base, base)}
            f = finals(pool, TEST, markout_c=best, **MARKOUT, **mkw)
            rows[f"0.6 + markout x{best}"] = compare(f, base)
            r = list(pool.map(one_day_learner, [(s, dict(learn=True, markout_c=0.5, **MARKOUT, **mkw)) for s in TEST],
                              chunksize=25))
            rows["0.6 + learns each day from x0.5"] = compare(np.array([x[0] for x in r]), base)
            rows["0.6 + learns each day from x0.5"]["c_end"] = float(np.mean([x[1] for x in r]))
            rows["0.6 + learns each day from x0.5"]["c_end_std"] = float(np.std([x[1] for x in r]))
            for name, row in rows.items():
                print(f"  {name:34s} mean {row['mean']:6.1f}  std {row['std']:5.1f}  losing {row['losing']:4d}  "
                      f"vs fixed 0.6 {row['vs_fixed_06']:+5.1f} (se {row['se']:.1f})")
            out["markets"][market] = rows

            # bots that keep their multiple overnight, on the same 1,000 days
            base_by_bot = base.reshape(BOTS, DAYS)
            for step in (0.1, 0.02):
                for start in (0.0, 1.5):
                    res = list(pool.map(bot, [(b, start, step, mkw) for b in range(BOTS)]))
                    profit = np.array([x[0] for x in res]); path = np.array([x[1] for x in res])
                    late = (profit - base_by_bot)[:, DAYS // 2:].ravel()       # days 21 to 40
                    key = f"{market} | step {step} | start {start}"
                    out["bots_kept"][key] = {
                        "c_mean": path.mean(0).tolist(), "c_p10": np.percentile(path, 10, 0).tolist(),
                        "c_p90": np.percentile(path, 90, 0).tolist(),
                        "late_vs_fixed_06": float(late.mean()), "late_se": float(late.std() / len(late) ** 0.5),
                        "all_vs_fixed_06": float((profit - base_by_bot).mean()),
                    }
                    k = out["bots_kept"][key]
                    print(f"  kept overnight, step {step:<4} start x{start}: multiple after day 10 {k['c_mean'][9]:.2f}, "
                          f"day 40 {k['c_mean'][-1]:.2f} (10% to 90% of bots {k['c_p10'][-1]:.2f} to {k['c_p90'][-1]:.2f}), "
                          f"days 21 to 40 vs fixed 0.6 {k['late_vs_fixed_06']:+.1f} (se {k['late_se']:.1f})")
            print()

    os.makedirs("results", exist_ok=True)
    with open("results/learn.json", "w") as fh:
        json.dump(out, fh, indent=1)
    print("saved results/learn.json")


if __name__ == "__main__":
    main()
