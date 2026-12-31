"""the game in the browser. index.html runs this file as it is, so the numbers match play.py."""
from play import BOT, ROUNDS, STEPS
from sim import duel, run

PER_ROUND = STEPS // ROUNDS
# for the game with both of you in one market: the bot quotes the spread that did best against
# yours from the round before. these are the steady market rows of results/rival.json
REPLY = {0.2: 1.0, 0.25: 1.0, 0.3: 1.0, 0.35: 0.3, 0.4: 0.35, 0.45: 0.4, 0.5: 0.45, 0.55: 0.5,
         0.6: 0.5, 0.65: 0.55, 0.7: 0.6, 0.75: 0.6, 0.8: 0.7, 1.0: 0.75, 1.2: 0.75}
OPEN = 0.7                                                  # its spread in the first round


class Waiting(Exception):
    """the day has reached a round with no quote yet"""


def reply(spread):
    """the bot's answer to your spread, from the nearest one in the table"""
    return REPLY[min(REPLY, key=lambda s: abs(s - spread))]


def turn(choices, seed, shared=False):
    """replays the day with the quotes picked so far, one (spread, skew) per round.
    shared=True puts you and the bot in one market, competing for the same traders."""
    if shared:
        return shared_turn(choices, seed)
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
        # one point every 10 steps, and one for where the day stands now, which is the profit shown
        now = len(path)
        you = path[::10] + [stop["profit"]] if now else []
        return {"done": False, **stop, "you": you, "bot": bot_path[:now + 1:10] if now else []}
    return {"done": True, "round": ROUNDS, "profit": end, "bot_profit": bot_end,
            "you": path[::10] + [end], "bot": bot_path[::10] + [bot_end]}


def shared_turn(choices, seed):
    theirs = [OPEN] + [reply(spread) for spread, _ in choices]        # one for each round so far
    cash, held, paths, stop = [0.0, 0.0], [0, 0], ([0.0], [0.0]), {}

    def quote(t, i, inv):
        r = t // PER_ROUND
        if r == len(choices):
            stop.update(round=r + 1, profit=paths[0][t], holding=held[0],
                        bot_spread=theirs[r], bot_holding=held[1])
            raise Waiting
        return tuple(choices[r]) if i == 0 else (theirs[r], BOT[1])

    def watch(t, est, fills):
        for i, side, price in fills:
            cash[i] -= side * float(price)
            held[i] += side
        for i in (0, 1):
            paths[i].append(cash[i] + held[i] * float(est))           # profit as the next step starts

    try:
        end = duel(STEPS, (0.0, 0.0), seed, quote=quote, watch=watch)[0][-1]
    except Waiting:
        t = len(choices) * PER_ROUND
        return {"done": False, **stop, "you": paths[0][:t + 1:10] if t else [],
                "bot": paths[1][:t + 1:10] if t else []}
    you, bot = float(end[0]), float(end[1])
    return {"done": True, "round": ROUNDS, "profit": you, "bot_profit": bot,
            "you": paths[0][:STEPS:10] + [you], "bot": paths[1][:STEPS:10] + [bot]}
