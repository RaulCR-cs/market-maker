"""what happens to the spread when a second market maker shows up?

first every pair of fixed spreads shares a market, which gives the best spread against each rival
spread. then bots that tune their own spread (the same 50 wider, 50 tighter test as learn_spread)
trade next to each other for 200 days, with 1 to 4 bots in the market.

  python -m experiments.rival     # 15 to 30 minutes, writes results/rival.json
"""
import json
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from experiments.learn import MARKETS
from sim import duel

TUNE, TEST = range(5000, 6000), range(1000)
GRID = (0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 1.0, 1.2)
SWEEP = "steady, informed takes every wrong price"
SETUPS = {**MARKETS, SWEEP: {"sweep": True}}
STEPS = 2000
GROUPS, DAYS = 25, 200
STARTS = (0.3, 1.2)
BLOCK, WAIT, DELTA, STEP = 50, 20, 0.1, 0.02


def pair(args):
    """the profit of each of two bots on one day"""
    a, b, seed, mkw = args
    return duel(STEPS, (a, b), seed, **mkw)[0][-1].tolist()


class Tuner:
    """one bot's spread test. which half of a round is the wider one is its own coin flip, so a
    rival testing at the same time only adds noise"""

    def __init__(self, spread, days_seed, who, rounds):
        self.s = spread
        self.first = np.random.default_rng([days_seed, 3 + who]).random(rounds).tolist()
        self.score, self.pending = {}, []

    def arm(self, t):
        block = t // BLOCK
        first = 1 if self.first[block // 2] < 0.5 else -1
        return first if block % 2 == 0 else -first

    def quote(self, t):
        return max(self.s + self.arm(t) * DELTA, 0.0)

    def tick(self, t, est, mine):
        """mine: this step's fills as (side, price). a fill is scored WAIT steps later"""
        rnd = t // (2 * BLOCK)
        self.pending += [(t + WAIT, side, price, rnd, self.arm(t)) for side, price in mine]
        while self.pending and self.pending[0][0] <= t:
            _, side, price, r, a = self.pending.pop(0)
            self.score[r, a] = self.score.get((r, a), 0.0) + side * (est - price)
        if (t + 1) % (2 * BLOCK) == 0 and rnd > 0:           # last round is fully checked by now
            diff = self.score.pop((rnd - 1, 1), 0.0) - self.score.pop((rnd - 1, -1), 0.0)
            self.s = min(max(self.s + STEP * np.sign(diff), 0.05), 2.0)


def day_with_tuners(spreads, seed, mkw):
    """one day where every bot tunes. returns (spreads at the close, profits, average spread of each)"""
    bots = [Tuner(s, seed, i, STEPS // (2 * BLOCK)) for i, s in enumerate(spreads)]
    held = np.zeros(len(bots))

    def quote(t, i, inv):
        return bots[i].quote(t), 0.05

    def watch(t, est, fills):
        for i, bot in enumerate(bots):
            bot.tick(t, est, [(side, price) for who, side, price in fills if who == i])
            held[i] += bot.s

    pnl = duel(STEPS, spreads, seed, quote=quote, watch=watch, **mkw)[0]
    return [float(b.s) for b in bots], pnl[-1].tolist(), (held / STEPS).tolist()


def group(args):
    """n bots living in one market for DAYS days, keeping their spreads overnight"""
    g, n, start, mkw = args
    spreads, path, profit = [start] * n, [], []
    for day in range(DAYS):
        spreads, made, held = day_with_tuners(spreads, g * DAYS + day, mkw)
        path.append(spreads); profit.append(made)
    return path, profit


def grid(pool, mkw, seeds):
    """days[d, i, j]: profit on day d for a bot at GRID[i] next to one at GRID[j]"""
    g = len(GRID)
    days = np.zeros((len(seeds), g, g))
    for i in range(g):
        for j in range(i, g):
            r = np.array(list(pool.map(pair, [(GRID[i], GRID[j], s, mkw) for s in seeds], chunksize=50)))
            if i == j:                              # both bots are the same, so average the two
                days[:, i, i] = r.mean(1)
            else:
                days[:, i, j], days[:, j, i] = r[:, 0], r[:, 1]
    return days


def best_replies(days):
    """for each rival spread, the grid spread that made the most next to it"""
    return days.mean(0).argmax(0).tolist()


def price_war(best, start):
    """two bots take turns picking the best reply to each other. stops when a spread comes back"""
    path = [start]
    while best[path[-1]] not in path:
        path.append(best[path[-1]])
    return path + [best[path[-1]]]


def gains(days):
    """what the best reply earns over just copying each rival spread, with its standard error"""
    out = []
    for j, i in enumerate(best_replies(days)):
        more = days[:, i, j] - days[:, j, j]
        out.append((float(more.mean()), float(more.std(ddof=1) / len(more) ** 0.5)))
    return out


def fixed_grids(pool):
    out = {}
    for name, mkw in SETUPS.items():
        days = grid(pool, mkw, TUNE)
        best = best_replies(days)
        war = price_war(best, GRID.index(0.7))
        out[name] = {"profit": days.mean(0).tolist(),
                     "best_reply": [GRID[i] for i in best], "price_war": [GRID[i] for i in war],
                     "reply_gain": gains(days)}
        print(f"{name}\n  best reply: " + "  ".join(f"{GRID[j]}>{GRID[i]}" for j, i in enumerate(best)))
        print("  price war: " + " ".join(f"{GRID[i]}" for i in war), flush=True)
    return out


def test_days(pool, found):
    """replays the pairs that matter on days that weren't used to pick them"""
    out = {}
    for name, mkw in SETUPS.items():
        rows = {}
        replies = found[name]["best_reply"]
        for rival, reply in zip(GRID, replies):
            mine = np.array(list(pool.map(pair, [(reply, rival, s, mkw) for s in TEST], chunksize=50)))[:, 0]
            copy = np.array(list(pool.map(pair, [(rival, rival, s, mkw) for s in TEST], chunksize=50)))
            more = mine - copy.mean(1)
            rows[str(rival)] = {"reply": reply, "profit": float(mine.mean()), "copy": float(copy.mean()),
                                "gain": float(more.mean()), "se": float(more.std(ddof=1) / len(more) ** 0.5)}
        out[name] = rows
        print(f"{name}, test days\n  " + "  ".join(f"{k}>{r['reply']} {r['gain']:+.1f}" for k, r in rows.items()),
              flush=True)
    return out


def fills_per_day(a, b, days=200):
    """average trades a day for each of two bots with these spreads"""
    n = [0, 0]

    def watch(t, est, fills):
        for i, _, _ in fills:
            n[i] += 1

    for seed in range(days):
        duel(STEPS, (a, b), seed, watch=watch)
    return [k / days for k in n]


def learners(pool):
    out = {}
    for name, mkw in MARKETS.items():
        for n in (1, 2, 3, 4):
            for start in STARTS:
                res = list(pool.map(group, [(g, n, start, mkw) for g in range(GROUPS)]))
                path = np.array([r[0] for r in res])            # group, day, bot
                profit = np.array([r[1] for r in res])
                late = profit[:, DAYS // 2:].mean((1, 2))       # per bot, days 101 to 200
                row = {"path": path.mean((0, 2)).tolist(), "s_end": float(path[:, -1].mean()),
                       "s_late": float(path[:, DAYS // 2:].mean()),
                       "s_p10": float(np.percentile(path[:, -1], 10)), "s_p90": float(np.percentile(path[:, -1], 90)),
                       "profit_late": float(late.mean()), "se": float(late.std(ddof=1) / GROUPS ** 0.5)}
                out[f"{name} | bots {n} | start {start}"] = row
                print(f"{name} | {n} bots from {start}: spread {row['s_late']:.2f} "
                      f"({row['s_p10']:.2f} to {row['s_p90']:.2f} at the end), "
                      f"each made {row['profit_late']:.1f} (se {row['se']:.1f})", flush=True)
    return out


def main():
    out = {"tune_days": len(TUNE), "test_days": len(TEST), "grid": GRID, "groups": GROUPS,
           "days_per_group": DAYS}
    with ProcessPoolExecutor(min(6, os.cpu_count())) as pool:
        out["learners"] = learners(pool)
        out["markets"] = fixed_grids(pool)
        out["test"] = test_days(pool, out["markets"])
    tight, wide = fills_per_day(0.3, 1.0)
    out["step_aside"] = {"tight": 0.3, "wide": 1.0, "tight_fills": tight, "wide_fills": wide}
    os.makedirs("results", exist_ok=True)
    with open("results/rival.json", "w") as fh:
        json.dump(out, fh, indent=1)
    print("saved results/rival.json")


if __name__ == "__main__":
    main()
