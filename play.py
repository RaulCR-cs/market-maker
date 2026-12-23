"""you against the bot, on the same simulated day.

  python play.py            # a new day each time
  python play.py --seed 4   # replay day 4
"""
import argparse
import math
import random

from sim import run

STEPS, ROUNDS = 3000, 20
START = (0.2, 0.0)        # spread and skew you open with
BOT = (0.6, 0.05)


def play(ask=input, say=print, seed=1):
    """returns (your profit, the bot's profit)"""
    now = list(START)

    def quote(t, inv, profit):
        if t % (STEPS // ROUNDS) == 0:
            say(f"round {t // (STEPS // ROUNDS) + 1} of {ROUNDS} | profit about {profit:.2f} | holding {inv:+d}")
            while True:
                try:
                    words = ask(f"spread and skew [{now[0]:g} {now[1]:g}]: ").split()
                except EOFError:
                    words = []
                try:
                    values = [float(w) for w in words]
                except ValueError:
                    values = None
                if values is not None and len(values) <= 2 and all(math.isfinite(v) and v >= 0 for v in values):
                    now[:len(values)] = values
                    break
                say("Type a spread and a skew, like 0.6 0.05, or press enter to keep them.")
        return tuple(now)

    you = run(STEPS, *now, seed, quote=quote)[0][-1]
    bot = run(STEPS, *BOT, seed)[0][-1]
    return you, bot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=random.randrange(1, 10000))
    seed = ap.parse_args().seed
    print("Set how far apart your buy and sell prices are (spread) and how hard you push them")
    print("to get rid of what you're holding (skew). Press enter to keep the last ones.")
    you, bot = play(seed=seed)
    result = "You win." if you > bot else "The bot wins." if bot > you else "A tie."
    print(f"\nday {seed}: you made {you:.2f}, the bot made {bot:.2f} (spread {BOT[0]:g}, skew {BOT[1]:g}). {result}")


if __name__ == "__main__":
    main()
