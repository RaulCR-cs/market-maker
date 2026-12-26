"""prints every result the README quotes, worked out from the saved files in results/.

tests/test_readme.py fails if one of these lines isn't in the README any more, so after rerunning
an experiment, run this and fix the README.

  python readme_numbers.py
"""
import json
import pathlib

HERE = pathlib.Path(__file__).parent


def load(name):
    return json.loads((HERE / "results" / f"{name}.json").read_text())


def whole(x):
    """nearest whole number, with halves going up"""
    return int(x + 0.5)


def span(values, digits=0):
    """lowest and highest, written the way the README does: 11 to 12"""
    lo, hi = min(values), max(values)
    return f"{whole(lo)} to {whole(hi)}" if digits == 0 else f"{lo:.{digits}f} to {hi:.{digits}f}"


def mean(v):
    return sum(v) / len(v)


def std(v):
    m = mean(v)
    return (sum((x - m) ** 2 for x in v) / len(v)) ** 0.5


def losing(v):
    return sum(x < 0 for x in v) / len(v)


def quotes():
    """sentences and bits of sentences that have to be in the README, numbers filled in"""
    days = load("strategies")["results"]
    best = [days[f"{s} + skew"] for s in ("0.6", "0.8", "1.0")]
    bursts, adapt = load("bursts"), load("adapt")
    wild, wild_long = bursts["markets"]["bursts"], adapt["markets"]["bursts"]
    textbook, adverse, learn = load("as"), load("adverse"), load("learn")

    # each market's gap to the plain 0.6 spread, and its daily swing next to it
    def gaps(*rules):
        return [m[r]["vs_fixed_06"] for m in adverse["markets"].values() for r in rules]

    def swings(*rules):
        return [100 * (m[r]["std"] / m["fixed 0.6"]["std"] - 1) for m in adverse["markets"].values() for r in rules]

    model = next(r for r in textbook["markets"]["steady"] if r.startswith("Avellaneda"))
    lost = [-m[model]["vs_fixed_06"] for m in textbook["markets"].values()]
    steady = ("textbook + constant", "textbook + markout")
    profit = [f"{r}, most profit" for r in steady]
    charges = [b["c_mean"][-1] for name, b in learn["bots_kept"].items() if "step 0.02" in name]
    worth = [m["0.6 + markout x0.25"]["vs_fixed_06"] for m in learn["markets"].values()]

    return [
        f"Over {len(best[0])} simulated days, a tight 0.2 spread lost money on about "
        f"{round(100 * losing(days['0.2 + skew']), -1):.0f}% of days.",
        f"Spreads from 0.6 to 1.0 did best, making {span([mean(v) for v in best])} a day and "
        f"losing money on {span([100 * losing(v) for v in best])}% of days.",
        f"cut the risk about {whole(std(days['0.2, no skew']) / std(days['0.2 + skew']))} times.",
        f"took the losing days from {whole(wild['1.0 plain']['losing'] * bursts['days'])} to "
        f"{whole(wild['1.0 x3 after >0.5']['losing'] * bursts['days'])} out of {bursts['days']}.",
        f"Over {adapt['days']:,} days it was {wild_long['1.0 plain']['losing']} to "
        f"{wild_long['1.0 triple on jump']['losing']},",
        f"It lost to my plain 0.6 spread in all three markets, by {span(lost)} a day.",
        f"their daily profit swung {span(swings(*profit)).replace(' to ', '% to ')}% more.",
        f"they swung less than 0.6 but made {span([-g for g in gaps(*steady)])} a day less:",
        f"ended up charging {span(charges, 2)} of what they'd lost, near the {learn['picked_c']} that did best in tuning.",
        f"On the {learn['days']:,} test days a fixed {learn['picked_c']} was only worth "
        f"{whole(min(worth))} to {max(worth):.1f} a day,",
        f"It only paid at the 1.0 spread with wild stretches ({wild_long['1.0 adaptive']['diff']:+.1f} a day,",
        f"the charge is worth {max(worth):.1f} a day at most",
        *new_quotes(),
        *rival_quotes(),
    ]


def small_steps(both):
    """the spread learner with the smaller step: one row per market and starting spread"""
    name = "spread and charge" if both else "spread"
    return [r for k, r in load("learn_spread")["learned"].items() if f"| {name} | step 0.02 |" in k]


def both_ways(both):
    """every spread learner row, both step sizes"""
    name = "spread and charge" if both else "spread"
    return [r for k, r in load("learn_spread")["learned"].items() if f"| {name} | step" in k]


def new_quotes():
    loop = load("feedback")["markets"]["steady"]
    none, full = loop["0.0"], loop["1.0"]
    return [
        f"more than doubled the loss per trade ({none['cost']:.2f} to {full['cost']:.2f})",
        f"the spread ended up at {full['spread']:.2f} instead of about {0.6 + 2 * none['cost']:.0f}",
        "The best fixed spread is about 0.7 or 0.8",
        f"made {span([-r['late_vs_fixed_06'] for r in small_steps(False)])} a day less than leaving it at 0.6",
        f"{span([-r['late_vs_fixed_06'] for r in both_ways(True)])} a day less",
    ]


def learned(market, bots, key):
    """a learner number averaged over the two starting spreads"""
    runs = load("rival")["learners"]
    return mean([runs[f"{market} | bots {bots} | start {s}"][key] for s in (0.3, 1.2)])


def rival_quotes():
    rival = load("rival")
    t, aside = rival["test"]["steady"]["0.75"], rival["step_aside"]
    return [
        f"Quoting 0.75 too earns you about {t['copy']:.0f} a day, and quoting {t['reply']:g} earns about {t['profit']:.0f}.",
        f"about {aside['wide_fills']:.0f} trades a day against its {aside['tight_fills']:.0f}",
        f"A bot alone settled around {learned('steady', 1, 's_late'):.2f} and made about "
        f"{learned('steady', 1, 'profit_late'):.0f} a day.",
        f"ended up around {learned('steady', 2, 's_late'):.2f} and made about "
        f"{learned('steady', 2, 'profit_late'):.1f} a day each",
    ]


def rival_claims():
    rival = load("rival")
    markets, test = rival["markets"], rival["test"]
    war = markets["steady"]["price_war"]
    edge = test["steady"]["0.3"]
    return [
        ("no spread was the best answer to itself",
         all(reply != spread for m in markets.values() for spread, reply in zip(rival["grid"], m["best_reply"]))),
        ("the undercutting goes down to 0.3, then jumps to 1.0", war[war.index(0.3) + 1] == 1.0),
        ("at 0.3, jumping back up comes out about even", abs(edge["gain"]) < 2 * edge["se"]),
        ("the best answer beat copying at every rival spread from 0.35 up",
         all(v["gain"] > 2 * v["se"] for m in test.values() for s, v in m.items() if float(s) >= 0.35)),
        ("3 or 4 bots lost money, and so did 2 with more informed traders",
         all(learned(m, n, "profit_late") < 0 for m in ("steady", "calm and wild", "wild brings informed traders")
             for n in (3, 4)) and learned("wild brings informed traders", 2, "profit_late") < 0),
    ]


def claims():
    """things the README says in words, as (what it says, still true?)"""
    wild = load("bursts")["markets"]["bursts"]
    textbook, adverse, learn = load("as"), load("adverse"), load("learn")
    model = next(r for r in textbook["markets"]["steady"] if r.startswith("Avellaneda"))
    steady = ("textbook + constant", "textbook + markout")
    worth = {name: m["0.6 + markout x0.25"]["vs_fixed_06"] for name, m in learn["markets"].items()}
    blocks = load("seed_blocks")["blocks"]
    return [
        ("tripling the spread after a jump kept profit about the same",
         abs(wild["1.0 x3 after >0.5"]["diff"]) < 2 * wild["1.0 x3 after >0.5"]["diff_se"]),
        ("the textbook spread averages about the same as mine",
         all(abs(s - 0.6) < 0.03 for s in textbook["as_spread"].values())),
        ("selling stock off 3 times harder loses about as much",
         all(abs(m["0.6, sells stock off 3x harder"]["vs_fixed_06"] - m[model]["vs_fixed_06"]) < 3
             for m in textbook["markets"].values())),
        ("tuned for profit, both caught up with the 0.6 spread",
         all(m[f"{r}, most profit"]["vs_fixed_06"] > -m[f"{r}, most profit"]["se"]
             for m in adverse["markets"].values() for r in steady)),
        ("tuned to be steady, both swung less than 0.6",
         all(m[r]["std"] < m["fixed 0.6"]["std"] for m in adverse["markets"].values() for r in steady)),
        ("the bots that learned the charge made less than the fixed one",
         all(b["late_vs_fixed_06"] < worth[name.split(" | ")[0]] for name, b in learn["bots_kept"].items())),
        ("150 days can't tell apart settings closer than about 2.5 a day",
         2 <= 2 * mean([b["se"] for b in blocks]) <= 3),
        ("charging the full loss more than doubled the loss per trade",
         all(m["1.0"]["cost"] > 2 * m["0.0"]["cost"] for m in load("feedback")["markets"].values())),
        ("the full charge levels off and 1.5 times is still creeping up",
         load("feedback")["long_day"]["1.0"][3] < 1.03 * load("feedback")["long_day"]["1.0"][1]
         and load("feedback")["long_day"]["1.5"][3] > 1.1 * load("feedback")["long_day"]["1.5"][1]),
        ("anything from 0.6 to 0.8 is within about 3 a day of the best",
         all(max(f["mean"].values()) - min(f["mean"][s] for s in ("0.6", "0.7", "0.8")) <= 3.5
             for f in load("learn_spread")["fixed"].values())),
        ("small steps got bots from both 0.3 and 1.0 to about 0.7 or 0.8",
         all(0.65 <= r["s_end"] <= 0.85 for r in small_steps(False))),
        *rival_claims(),
    ]


if __name__ == "__main__":
    print("In the README, word for word:")
    for q in quotes():
        print("  " + q)
    print("\nSaid in words:")
    for text, ok in claims():
        print(f"  {'yes' if ok else 'NO '}  {text}")
