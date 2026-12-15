"""Mini market-maker simulation.

A hidden "true" price random-walks. Our bot quotes a bid and an ask around its estimate.
Noise traders buy or sell at random; an informed trader trades only when our quote is wrong.
We track cash, inventory and profit (marked at the true price).

  python sim.py                      # compare 3 strategies, saves out/pnl.png
  python sim.py --steps 5000 --seed 7
"""
import argparse, os
import numpy as np
import matplotlib.pyplot as plt

def run(steps, spread, skew, seed, informed_prob=0.15, noise_prob=0.5, vol=0.2, sensitivity=0.5,
        widen=1.0, big_move=0.3, cooldown=20, bursts=False,
        adapt=False, fast=0.05, slow=0.002, lo=0.5, hi=3.0, trace=False,
        informed_wild=None, as_gamma=None, as_tau=50, as_k=4.0, as_extra=0.0,
        markout=0, markout_c=1.0, markout_w=0.02,
        learn=False, learn_block=50, learn_delta=0.25, learn_step=0.1, learn_max=2.0):
    """widen > 1: after our price estimate jumps by more than big_move in one step,
    multiply the spread by widen for the next cooldown steps (the bot can't see the true price,
    only its own estimate, so a jump usually means an informed trader just hit us).

    bursts=True: the price has calm stretches (step size 0.1) and wild ones (0.4). A wild stretch
    starts with chance 1/200 each step and ends with chance 1/50, so it lasts 50 steps on average
    and covers about 20% of the day. The average variance per step matches the steady 0.2 market.

    adapt=True: the bot measures how much its own estimate has been moving and scales the spread
    with it. It keeps two running averages of the squared move per step, a fast one (weight fast,
    about 14 steps of memory at 0.05) and a slow one (weight slow, about 350 steps at 0.002).
    The spread is multiplied by sqrt(fast / slow), kept between lo and hi. So when the last few
    dozen steps were busier than usual the spread widens, and when they were quieter it narrows.
    The bot needs no idea of what "normal" volatility is; the slow average learns it.

    informed_wild: in a market with bursts, the informed trader's chance per step during wild
    stretches (news brings informed traders out). None keeps informed_prob all day.

    as_gamma: quote with the Avellaneda and Stoikov (2008) formulas instead of a fixed spread
    and skew. With gamma the risk aversion, v the variance per step, tau the horizon in steps
    and k how fast traders drop off as the quote moves away from the mid:
        mid    = estimate - inventory * gamma * v * tau
        spread = gamma * v * tau + (2 / gamma) * ln(1 + gamma / k)
    The paper counts down to the end of the day. Here tau is a fixed window, so the bot behaves
    the same all day. v is the bot's fast running variance of its own estimate (it can't see
    the true price). k = 4 matches this sim: noise traders arrive at rate exp(-spread / 0.5),
    which is exp(-4 x distance from the mid) per side. The spread and skew arguments are ignored.

    as_extra: a constant added to the Avellaneda-Stoikov spread, the simplest fix for the
    informed trader the paper leaves out.

    markout > 0: the bot checks each of its fills markout steps later. If it bought, how far has
    its estimate fallen below the mid it quoted around? If it sold, how far has it risen? That
    move is what the fill cost it in adverse selection. It keeps a running average of this cost
    per fill (weight markout_w, about 50 fills of memory at 0.02) and adds markout_c times twice
    that average to its spread, so each half of the spread covers the move it expects to lose
    after a fill. Noise fills cost nothing on average, so the average is the informed share of
    fills times what an informed fill costs. Works with a fixed spread or with as_gamma.

    learn=True: the bot picks its own markout multiple as it trades, with an A/B test inside the
    day. Starting from markout_c, it quotes with c + learn_delta for one block of learn_block
    steps and c - learn_delta for the next (the order flips every round). Each fill is scored by
    what it made once checked markout steps later: the price it traded at against its estimate
    by then. After a round's fills have all been checked, c moves learn_step toward the side
    that made more, kept between 0 and learn_max. It judges the charge by profit rather than by
    the measured cost, so a wider spread that loses noise traders counts against it.
    Needs markout <= 2 * learn_block.

    trace=True also returns a dict with the spread quoted, the true price, the estimate and
    whether each step was in a wild stretch."""
    rng = np.random.default_rng(seed)
    true = 100.0; est = 100.0; cash = 0.0; inv = 0; wide_left = 0; wild = False
    f_var = s_var = 0.0; n = 0; mult = 1.0               # running averages of squared moves
    pnl, invs = [], []
    fills = []; adv = 0.0; n_adv = 0                     # fills waiting to be checked, cost per fill
    c = markout_c; score = {}                            # learned multiple, profit by (round, arm)
    tr = {"spread": [], "wild": [], "true": [], "est": [], "adverse": [], "c": []} if trace else None
    for t in range(steps):
        if bursts:
            wild = (rng.random() >= 1 / 50) if wild else (rng.random() < 1 / 200)
            step_vol = 0.4 if wild else 0.1
        else:
            step_vol = vol
        true += rng.normal(0, step_vol)                  # market moves
        prev_est = est
        cur = (spread * widen if wide_left > 0 else spread) * mult
        wide_left = max(wide_left - 1, 0)
        mid = est - skew * inv                           # lean quotes against inventory
        if as_gamma:                                     # Avellaneda-Stoikov quotes
            v = f_var / (1 - (1 - fast) ** n) if n >= 20 else vol ** 2
            lean = as_gamma * v * as_tau
            cur = lean + 2 / as_gamma * np.log(1 + as_gamma / as_k) + as_extra
            mid = est - lean * inv
        c_now, rnd, arm = markout_c, 0, 0
        if learn:                                        # which side of the A/B test this block is
            block = t // learn_block; rnd = block // 2
            arm = (1 if rnd % 2 == 0 else -1) * (1 if block % 2 == 0 else -1)
            c_now = max(c + arm * learn_delta, 0.0)
        if markout and n_adv:                            # charge for expected adverse selection
            cur += 2 * c_now * max(adv / (1 - (1 - markout_w) ** n_adv), 0.0)
        bid, ask = mid - cur / 2, mid + cur / 2
        new = []                                         # our fills this step, +1 bought, -1 sold
        # noise traders: fewer show up when our spread is wide (they shop around)
        if rng.random() < noise_prob * np.exp(-cur / sensitivity):
            side = -1 if rng.random() < 0.5 else 1       # -1: they buy from us, +1: they sell to us
            cash += ask if side < 0 else -bid; inv += side; new.append(side)
        p_inf = informed_wild if (wild and informed_wild is not None) else informed_prob
        if rng.random() < p_inf:                         # informed trader picks us off
            if true > ask: cash += ask; inv -= 1; est += 0.5 * (true - est); new.append(-1)
            elif true < bid: cash -= bid; inv += 1; est += 0.5 * (true - est); new.append(1)
        est += 0.05 * (true - est) + rng.normal(0, 0.05) # slowly learn the price
        if markout:
            fills += [(t + markout, side, mid, bid if side > 0 else ask, rnd, arm) for side in new]
            while fills and fills[0][0] <= t:            # fills old enough to check
                _, side, m, price, r, a = fills.pop(0)
                n_adv += 1
                adv += markout_w * (side * (m - est) - adv)
                if learn:                                # what this fill made, marked at our estimate
                    score[r, a] = score.get((r, a), 0.0) + side * (est - price)
        if learn and (t + 1) % (2 * learn_block) == 0 and rnd > 0:
            diff = score.pop((rnd - 1, 1), 0.0) - score.pop((rnd - 1, -1), 0.0)
            c = min(max(c + learn_step * np.sign(diff), 0.0), learn_max)   # last round is fully checked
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
            tr["c"].append(c)
        pnl.append(cash + inv * true); invs.append(inv)
    if trace:
        return np.array(pnl), np.array(invs), {k: np.array(v) for k, v in tr.items()}
    return np.array(pnl), np.array(invs)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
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
