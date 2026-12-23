"""the game in the browser. index.html runs this file as it is, so the numbers match play.py."""
from play import BOT, ROUNDS, STEPS
from sim import run

PER_ROUND = STEPS // ROUNDS


class Waiting(Exception):
    """the day has reached a round with no quote yet"""


def turn(choices, seed):
    """replays the day with the quotes picked so far, one (spread, skew) per round"""
    path, stop = [], {}

    def quote(t, inv, profit):
        r = t // PER_ROUND
        if r == len(choices):
            stop.update(round=r + 1, profit=float(profit), holding=int(inv))
            raise Waiting
        path.append(float(profit))
        return tuple(choices[r])

    bot_path = []

    def bot_quote(t, inv, profit):
        bot_path.append(float(profit))
        return BOT

    bot_end = float(run(STEPS, *BOT, seed, quote=bot_quote)[0][-1])
    try:
        end = float(run(STEPS, *BOT, seed, quote=quote)[0][-1])
    except Waiting:
        return {"done": False, **stop, "you": path[::10], "bot": bot_path[:len(path):10]}
    return {"done": True, "round": ROUNDS, "profit": end, "bot_profit": bot_end,
            "you": path[::10] + [end], "bot": bot_path[::10] + [bot_end]}
