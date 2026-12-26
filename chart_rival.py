"""draws assets/rival.png (plus svg and dark) from results/rival.json: the best answer to each rival
spread, and where learning bots end up alone or in pairs

  python -m experiments.rival
  python chart_rival.py
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

THEMES = {
    "light": dict(bg="#efdfe3", panel="#f6ecee", ink="#240a13", ink2="#5e2d3a", grid="#e0c6cd",
                  wine="#a3324f", gold="#a07820"),
    "dark": dict(bg="#240a13", panel="#2e121b", ink="#efdfe3", ink2="#c49aa5", grid="#3d1b26",
                 wine="#d66a89", gold="#c4952a"),
}

d = json.load(open("results/rival.json"))
grid = d["grid"]
steady = d["markets"]["steady"]
war = steady["price_war"]


def style(ax, t):
    ax.set_facecolor(t["panel"])
    ax.grid(color=t["grid"], lw=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(t["ink2"])
    ax.tick_params(colors=t["ink2"], labelsize=9, length=0)


def draw(t, path, **save):
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.8), facecolor=t["bg"],
                                      gridspec_kw=dict(width_ratios=[1, 1.35]))
    style(left, t)
    left.plot([0.2, 1.2], [0.2, 1.2], color=t["ink2"], lw=1, ls=(0, (4, 3)))
    left.text(0.93, 0.97, "copy them", color=t["ink2"], fontsize=8.5, rotation=45, rotation_mode="anchor")
    # each move answers the spread before it: up or down to the answer, then across to the dashed line
    xs, ys = [war[0]], [war[0]]
    for seen, answer in zip(war, war[1:]):
        xs += [seen, answer]
        ys += [answer, answer]
    left.plot(xs, ys, color=t["gold"], lw=1.6, label="taking turns, starting at 0.7")
    left.plot(grid, [steady["best_reply"][i] for i in range(len(grid))], "o", color=t["wine"], ms=6,
              label="my best spread")
    left.set_xlim(0.15, 1.25)
    left.set_ylim(0.15, 1.25)
    left.set_xlabel("the rival's spread", color=t["ink2"], fontsize=9)
    left.set_ylabel("spread that earns me the most", color=t["ink2"], fontsize=9)
    left.set_title("Undercut down to 0.30, then jump back up", fontsize=11, color=t["ink"], loc="left")
    left.legend(frameon=False, fontsize=8.5, labelcolor=t["ink"], loc="upper left")

    style(right, t)
    days = range(1, d["days_per_group"] + 1)
    for bots, color, name in ((1, t["gold"], "alone"), (2, t["wine"], "against each other")):
        for start in (0.3, 1.2):
            k = d["learners"][f"steady | bots {bots} | start {start}"]
            right.plot(days, k["path"], color=color, lw=2, label=name if start == 0.3 else None)
        runs = [d["learners"][f"steady | bots {bots} | start {s}"] for s in (0.3, 1.2)]
        spread, profit = (sum(r[key] for r in runs) / 2 for key in ("s_late", "profit_late"))
        right.annotate(f"spread {spread:.2f}, about {profit:.{0 if bots == 1 else 1}f} a day"
                       + (" each" if bots > 1 else ""), (d["days_per_group"], spread),
                       xytext=(0, 14 if bots == 1 else -20), textcoords="offset points", ha="right",
                       fontsize=8.5, color=t["ink"])
    right.set_xlim(1, d["days_per_group"])
    right.set_ylim(0.15, 1.25)
    right.set_xlabel(f"trading day ({d['groups']} runs per line, each bot starting at 0.3 or 1.2)",
                     color=t["ink2"], fontsize=9)
    right.set_ylabel("spread the bots have learned", color=t["ink2"], fontsize=9)
    right.set_title("Two learning bots end up with a much thinner spread", fontsize=11, color=t["ink"],
                    loc="left")
    right.legend(frameon=False, fontsize=8.5, labelcolor=t["ink"], loc="upper right")

    fig.suptitle("A second market maker in the same market", x=0.01, ha="left", fontsize=12,
                 color=t["ink"])
    fig.tight_layout()
    fig.savefig(path, facecolor=t["bg"], **save)
    plt.close(fig)
    print("saved", path)


draw(THEMES["light"], "assets/rival.svg", metadata=dict.fromkeys(["Creator", "Date", "Format", "Type"]))
draw(THEMES["light"], "assets/rival.png", dpi=150)
draw(THEMES["dark"], "assets/rival-dark.png", dpi=150)
