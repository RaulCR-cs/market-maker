"""if the bot can tune its own spread, does it find 0.6 starting from 0.3 or 1.0?

first it checks which fixed spread actually makes the most. then 25 bots
trade 200 days in a row, keeping what they learned overnight, tuning the spread alone or the
spread and the charge for getting picked off, taking turns.

  python -m experiments.learn_spread     # a few minutes, writes results/learn_spread.json
"""
import json
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from experiments.learn import MARKETS
from sim import run

TUNE = range(5000, 8000)
BOTS, DAYS = 25, 200
GRID = (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 1.0, 1.2)
STARTS = (0.3, 1.0)


def fixed(args):
    spread, seed, mkw = args
    return run(2000, spread, 0.05, seed, **mkw)[0][-1]


def bot(args):
    """one bot, DAYS days in a row. bot b trades seeds b * DAYS to b * DAYS + DAYS - 1"""
    b, start, both, step, mkw = args
    s, c, profit, path, charge = start, 0.5 if both else 0.0, [], [], []
    for day in range(DAYS):
        p, _, tr = run(2000, s, 0.05, b * DAYS + day, trace=True, markout=20, markout_c=c,
                       learn=both, learn_spread=True, spread_step=step, **mkw)
        s, c = float(tr["s"][-1]), float(tr["c"][-1])
        profit.append(float(p[-1])); path.append(s); charge.append(c)
    return profit, path, charge


def main():
    out = {"tune_days": len(TUNE), "bots": BOTS, "days_per_bot": DAYS, "fixed": {}, "learned": {}}
    with ProcessPoolExecutor(min(8, os.cpu_count())) as pool:
        for market, mkw in MARKETS.items():
            means = {s: float(np.mean(list(pool.map(fixed, [(s, seed, mkw) for seed in TUNE], chunksize=50))))
                     for s in GRID}
            best = max(means, key=means.get)
            out["fixed"][market] = {"mean": {str(s): m for s, m in means.items()}, "best": best}
            print(market, "| fixed spreads:", "  ".join(f"{s} {m:.1f}" for s, m in means.items()), "| best", best)

            base = np.array(list(pool.map(fixed, [(0.6, seed, mkw) for seed in range(BOTS * DAYS)], chunksize=50)))
            base = base.reshape(BOTS, DAYS)
            for both in (False, True):
                for step in (0.05, 0.02):
                    for start in STARTS:
                        res = list(pool.map(bot, [(b, start, both, step, mkw) for b in range(BOTS)]))
                        profit, path, charge = (np.array([r[i] for r in res]) for i in range(3))
                        by_bot = (profit - base)[:, DAYS // 2:].mean(1)      # days 101 to 200
                        row = {"s_day10": float(path[:, 9].mean()), "s_day40": float(path[:, 39].mean()),
                               "s_end": float(path[:, -1].mean()), "s_p10": float(np.percentile(path[:, -1], 10)),
                               "s_p90": float(np.percentile(path[:, -1], 90)), "c_end": float(charge[:, -1].mean()),
                               "late_vs_fixed_06": float(by_bot.mean()),
                               "late_se": float(by_bot.std(ddof=1) / BOTS ** 0.5)}
                        key = f"{market} | {'spread and charge' if both else 'spread'} | step {step} | start {start}"
                        out["learned"][key] = row
                        print(f"  {key.split(' | ', 1)[1]:40s} spread day 10 {row['s_day10']:.2f}, 40 {row['s_day40']:.2f}, "
                              f"200 {row['s_end']:.2f} ({row['s_p10']:.2f} to {row['s_p90']:.2f}), charge {row['c_end']:.2f}, "
                              f"vs fixed 0.6 {row['late_vs_fixed_06']:+.1f} (se {row['late_se']:.1f})", flush=True)

    os.makedirs("results", exist_ok=True)
    with open("results/learn_spread.json", "w") as fh:
        json.dump(out, fh, indent=1)
    print("saved results/learn_spread.json")


if __name__ == "__main__":
    main()
