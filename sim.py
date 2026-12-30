"""mini market maker sim.

a hidden "true" price random walks. the bot quotes a bid and ask around its estimate. noise
traders buy or sell at random, an informed trader only trades when our quote is wrong.
tracks cash, inventory and profit (marked at the true price).

  python sim.py                      # compare 3 strategies, saves out/pnl.png
  python sim.py --steps 5000 --seed 7
"""
import numpy as np

def run(steps, spread, skew, seed, informed_prob=0.15, noise_prob=0.5, vol=0.2, sensitivity=0.5,
        widen=1.0, big_move=0.3, cooldown=20, bursts=False,
        adapt=False, fast=0.05, slow=0.002, lo=0.5, hi=3.0, trace=False,
        informed_wild=None, as_gamma=None, as_tau=50, as_k=4.0, as_extra=0.0,
        markout=0, markout_c=1.0, markout_w=0.02,
        learn=False, learn_block=50, learn_delta=0.25, learn_step=0.1, learn_max=2.0,
        learn_spread=False, spread_delta=0.1, spread_step=0.05, spread_min=0.05, spread_max=2.0,
        quote=None):
    """widen > 1: after our estimate jumps more than big_move, multiply the spread by widen for
    cooldown steps (a jump usually means the informed trader just hit us).

    bursts=True: calm (step 0.1) and wild (0.4) stretches, wild about 20% of the day.
    adapt=True: scale the spread by recent vs usual volatility, between lo and hi.
    informed_wild: informed trader's chance per step when it's wild. None = informed_prob.
    as_gamma: avellaneda stoikov quotes instead of a fixed spread and skew (k = 4 fits this sim).
    as_extra: added to the avellaneda stoikov spread.
    markout > 0: check each fill markout steps later, add markout_c * 2 * avg cost per fill to the spread.
    learn=True: a/b test markout_c during the day and nudge it toward whichever side made more.
    learn_spread=True: the same test on the spread. with learn=True too, they take turns.
        both learners need markout between 1 and 2 * learn_block, or they have nothing to score.
    quote(t, inv, profit) returns (spread, skew) for that step instead. profit is marked at our estimate.
    trace=True also returns spread, true price, estimate and wild flag per step.

    the day's luck is drawn up front, the same amount every step, so one seed gives the same price
    path and the same traders walking past whatever the bot quotes."""
    if (learn or learn_spread) and not 0 < markout <= 2 * learn_block:
        raise ValueError(f"learning needs markout between 1 and {2 * learn_block}, not {markout}")
    luck = np.random.default_rng([seed, 0]).random((steps, 4)).tolist()
    noise = np.random.default_rng([seed, 1]).standard_normal((steps, 2)).tolist()
    true = 100.0; est = 100.0; cash = 0.0; inv = 0; wide_left = 0; wild = False
    f_var = s_var = 0.0; n = 0; mult = 1.0               # running averages of squared moves
    pnl, invs = [], []
    fills = []; adv = 0.0; n_adv = 0                     # fills waiting to be checked, cost per fill
    c = markout_c; s = spread; score = {}                # learned charge and spread, profit by (round, arm)
    testing = lambda r: "spread" if learn_spread and not (learn and r % 2) else "charge"
    tr = {"spread": [], "wild": [], "true": [], "est": [], "adverse": [], "c": [], "s": []} if trace else None
    for t in range(steps):
        u_wild, u_noise, u_side, u_informed = luck[t]
        z_price, z_est = noise[t]
        if bursts:
            wild = (u_wild >= 1 / 50) if wild else (u_wild < 1 / 200)
            step_vol = 0.4 if wild else 0.1
        else:
            step_vol = vol
        true += step_vol * z_price
        prev_est = est
        if quote:
            spread, skew = quote(t, inv, cash + inv * est)
            s = spread
        s_now, c_now, rnd, arm = s, markout_c, 0, 0
        if learn or learn_spread:                        # which side of the A/B test this block is
            block = t // learn_block; rnd = block // 2
            turn = rnd // 2 if learn and learn_spread else rnd
            arm = (1 if turn % 2 == 0 else -1) * (1 if block % 2 == 0 else -1)
            if learn:
                c_now = c
            if testing(rnd) == "spread":
                s_now = max(s + arm * spread_delta, 0.0)
            else:
                c_now = max(c + arm * learn_delta, 0.0)
        cur = (s_now * widen if wide_left > 0 else s_now) * mult
        wide_left = max(wide_left - 1, 0)
        mid = est - skew * inv                           # lean quotes against inventory
        if as_gamma:                                     # avellaneda stoikov quotes
            v = f_var / (1 - (1 - fast) ** n) if n >= 20 else vol ** 2
            lean = as_gamma * v * as_tau
            cur = lean + 2 / as_gamma * np.log(1 + as_gamma / as_k) + as_extra
            mid = est - lean * inv
        if markout and n_adv:                            # charge for getting picked off
            cur += 2 * c_now * max(adv / (1 - (1 - markout_w) ** n_adv), 0.0)
        bid, ask = mid - cur / 2, mid + cur / 2
        new = []                                         # our fills this step, +1 bought, -1 sold
        # noise traders: fewer show up when our spread is wide (they shop around)
        if u_noise < noise_prob * np.exp(-cur / sensitivity):
            side = -1 if u_side < 0.5 else 1       # -1: they buy from us, +1: they sell to us
            cash += ask if side < 0 else -bid; inv += side; new.append(side)
        p_inf = informed_wild if (wild and informed_wild is not None) else informed_prob
        if u_informed < p_inf:                           # informed trader picks us off
            if true > ask: cash += ask; inv -= 1; est += 0.5 * (true - est); new.append(-1)
            elif true < bid: cash -= bid; inv += 1; est += 0.5 * (true - est); new.append(1)
        est += 0.05 * (true - est) + 0.05 * z_est
        if markout:
            fills += [(t + markout, side, mid, bid if side > 0 else ask, rnd, arm) for side in new]
            while fills and fills[0][0] <= t:            # fills old enough to check
                _, side, m, price, r, a = fills.pop(0)
                n_adv += 1
                adv += markout_w * (side * (m - est) - adv)
                if learn or learn_spread:                # what this fill made, marked at our estimate
                    score[r, a] = score.get((r, a), 0.0) + side * (est - price)
        if (learn or learn_spread) and (t + 1) % (2 * learn_block) == 0 and rnd > 0:
            diff = score.pop((rnd - 1, 1), 0.0) - score.pop((rnd - 1, -1), 0.0)   # last round is fully checked
            if testing(rnd - 1) == "spread":
                s = min(max(s + spread_step * np.sign(diff), spread_min), spread_max)
            else:
                c = min(max(c + learn_step * np.sign(diff), 0.0), learn_max)
        if widen > 1 and abs(est - prev_est) > big_move:
            wide_left = cooldown                         # big move: back off for a while
        if adapt or as_gamma:                            # how busy has our estimate been lately?
            move2 = (est - prev_est) ** 2; n += 1
            f_var += fast * (move2 - f_var); s_var += slow * (move2 - s_var)
        if adapt:
            f_hat = f_var / (1 - (1 - fast) ** n)        # undo the pull toward the zero start
            s_hat = s_var / (1 - (1 - slow) ** n)
            mult = min(max((f_hat / s_hat) ** 0.5, lo), hi) if s_hat > 0 else 1.0
        if trace:
            tr["spread"].append(cur); tr["wild"].append(wild); tr["true"].append(true); tr["est"].append(est)
            tr["adverse"].append(adv / (1 - (1 - markout_w) ** n_adv) if n_adv else 0.0)
            tr["c"].append(c); tr["s"].append(s)
        pnl.append(cash + inv * true); invs.append(inv)
    if trace:
        return np.array(pnl), np.array(invs), {k: np.array(v) for k, v in tr.items()}
    return np.array(pnl), np.array(invs)

def duel(steps, spreads, seed, skew=0.05, informed_prob=0.15, noise_prob=0.5, vol=0.2, sensitivity=0.5,
         bursts=False, informed_wild=None, sweep=False, quote=None, watch=None):
    """the same market with several bots in it, one fixed spread each. returns (profit, inventory),
    one row per step and one column per bot.

    a random trader takes the best price among the bots whose spread they can live with. the informed
    trader takes the best wrong price, or every wrong price when sweep=True. the bots see the same
    trades, so they share one price estimate. one bot on its own is exactly run().
    quote(t, i, inv) returns bot i's (spread, skew) for that step instead.
    watch(t, est, fills) is called after each step with that step's fills as (bot, side, price)."""
    luck = np.random.default_rng([seed, 0]).random((steps, 4)).tolist()
    noise = np.random.default_rng([seed, 1]).standard_normal((steps, 2)).tolist()
    coin = np.random.default_rng([seed, 2]).random((steps, 2)).tolist()      # breaks ties on price
    n = len(spreads)
    bots = range(n)
    true = 100.0; est = 100.0; wild = False
    cash = [0.0] * n; inv = [0] * n
    pnl, invs = [], []

    def best(prices, among, u):
        """the bot with the lowest price among these, a coin picks between equals"""
        low = min(prices[i] for i in among)
        level = [i for i in among if prices[i] == low]
        return level[int(u * len(level))]

    for t in range(steps):
        u_wild, u_noise, u_side, u_informed = luck[t]
        z_price, z_est = noise[t]
        if bursts:
            wild = (u_wild >= 1 / 50) if wild else (u_wild < 1 / 200)
            step_vol = 0.4 if wild else 0.1
        else:
            step_vol = vol
        true += step_vol * z_price
        s, lean = zip(*[quote(t, i, inv[i]) for i in bots]) if quote else (spreads, [skew] * n)
        bid = [est - lean[i] * inv[i] - s[i] / 2 for i in bots]
        ask = [est - lean[i] * inv[i] + s[i] / 2 for i in bots]
        neg_bid = [-b for b in bid]                      # so the best bid is the lowest too
        fills = []                                       # +1 the bot bought, -1 it sold

        def trade(i, side):
            price = bid[i] if side > 0 else ask[i]
            cash[i] -= side * price; inv[i] += side
            fills.append((i, side, price))

        side = -1 if u_side < 0.5 else 1                 # -1: they buy from us, +1: they sell to us
        willing = [i for i in bots if u_noise < noise_prob * np.exp(-s[i] / sensitivity)]
        if willing:
            trade(best(ask if side < 0 else neg_bid, willing, coin[t][0]), side)

        p_inf = informed_wild if (wild and informed_wild is not None) else informed_prob
        if u_informed < p_inf:
            buys = [i for i in bots if true > ask[i]]
            sells = [i for i in bots if true < bid[i]]
            hit = [(i, -1) for i in buys] + [(i, 1) for i in sells]
            if hit and not sweep:                        # only the best wrong price
                hit = [(best(ask, buys, coin[t][1]), -1)] if buys else [(best(neg_bid, sells, coin[t][1]), 1)]
            for i, way in hit:
                trade(i, way)
            if hit:
                est += 0.5 * (true - est)
        est += 0.05 * (true - est) + 0.05 * z_est
        if watch:
            watch(t, est, fills)
        pnl.append([cash[i] + inv[i] * true for i in bots]); invs.append(list(inv))
    return np.array(pnl), np.array(invs)

def main():
    import argparse, os
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    import matplotlib.pyplot as plt                    # only needed for this chart
    strategies = {"tight, no skew": (0.2, 0.0), "tight + inventory skew": (0.2, 0.05), "wide + skew": (0.6, 0.05)}
    os.makedirs("out", exist_ok=True)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
    for name, (spread, skew) in strategies.items():
        pnl, inv = run(a.steps, spread, skew, a.seed)
        ax1.plot(pnl, label=name); ax2.plot(inv, label=name)
        print(f"{name:24s} final PnL {pnl[-1]:8.2f} | max |inventory| {np.abs(inv).max():4d}")
    ax1.set_ylabel("Profit"); ax2.set_ylabel("Inventory"); ax2.set_xlabel("Step")
    ax1.legend(); ax1.set_title("Mini market maker: 3 strategies")
    fig.tight_layout(); fig.savefig("out/pnl.png", dpi=120)
    print("saved out/pnl.png")

if __name__ == "__main__":
    main()
