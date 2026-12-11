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
        widen=1.0, big_move=0.3, cooldown=20, bursts=False):
    """widen > 1: after our price estimate jumps by more than big_move in one step,
    multiply the spread by widen for the next cooldown steps (the bot can't see the true price,
    only its own estimate, so a jump usually means an informed trader just hit us).

    bursts=True: the price has calm stretches (step size 0.1) and wild ones (0.4). A wild stretch
    starts with chance 1/200 each step and ends with chance 1/50, so it lasts 50 steps on average
    and covers about 20% of the day. The average variance per step matches the steady 0.2 market."""
    rng = np.random.default_rng(seed)
    true = 100.0; est = 100.0; cash = 0.0; inv = 0; wide_left = 0; wild = False
    pnl, invs = [], []
    for _ in range(steps):
        if bursts:
            wild = (rng.random() >= 1 / 50) if wild else (rng.random() < 1 / 200)
            step_vol = 0.4 if wild else 0.1
        else:
            step_vol = vol
        true += rng.normal(0, step_vol)                  # market moves
        prev_est = est
        cur = spread * widen if wide_left > 0 else spread
        wide_left = max(wide_left - 1, 0)
        mid = est - skew * inv                           # lean quotes against inventory
        bid, ask = mid - cur / 2, mid + cur / 2
        # noise traders: fewer show up when our spread is wide (they shop around)
        if rng.random() < noise_prob * np.exp(-cur / sensitivity):
            if rng.random() < 0.5: cash += ask; inv -= 1 # they buy from us
            else: cash -= bid; inv += 1                  # they sell to us
        if rng.random() < informed_prob:                 # informed trader picks us off
            if true > ask: cash += ask; inv -= 1; est += 0.5 * (true - est)
            elif true < bid: cash -= bid; inv += 1; est += 0.5 * (true - est)
        est += 0.05 * (true - est) + rng.normal(0, 0.05) # slowly learn the price
        if widen > 1 and abs(est - prev_est) > big_move:
            wide_left = cooldown                         # big move: back off for a while
        pnl.append(cash + inv * true); invs.append(inv)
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
