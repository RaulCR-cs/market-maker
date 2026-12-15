"""Draws assets/learn.svg, assets/learn.png and assets/learn-dark.png from results/learn.json:
the markout multiple bots settle on when they keep it overnight, starting from 0 and from 1.5.

  python -m experiments.learn
  python chart_learn.py
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

THEMES = {
    "light": dict(bg="#e0e2de", panel="#eceeea", ink="#0f0f12", ink2="#4c5157", grid="#d0d3ce",
                  sea="#5f7a85", gold="#a7802f"),
    "dark": dict(bg="#0f0f12", panel="#18191d", ink="#e0e2de", ink2="#9a9f9c", grid="#2a2c31",
                 sea="#99adb6", gold="#c99a3c"),
}
TITLES = {"wild brings informed traders": "calm and wild, more informed\ntraders when wild"}
STEP = 0.02

d = json.load(open("results/learn.json"))
markets = list(d["markets"])
days = range(1, d["days_per_bot"] + 1)


def draw(t, path, **save):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), sharey=True, facecolor=t["bg"])
    for ax, m in zip(axes, markets):
        ax.set_facecolor(t["panel"])
        ax.axhline(d["picked_c"], color=t["ink2"], lw=1, ls=(0, (4, 3)))
        for start, color in ((0.0, t["sea"]), (1.5, t["gold"])):
            k = d["bots_kept"][f"{m} | step {STEP} | start {start}"]
            ax.fill_between(days, k["c_p10"], k["c_p90"], color=color, alpha=0.18, lw=0)
            ax.plot(days, k["c_mean"], color=color, lw=2, label=f"starts at x{start:g}")
        ax.set_title(TITLES.get(m, m), fontsize=11, color=t["ink"], loc="left")
        ax.set_xlim(1, d["days_per_bot"])
        ax.grid(color=t["grid"], lw=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(t["ink2"])
        ax.tick_params(colors=t["ink2"], labelsize=9, length=0)
    axes[0].set_ylabel("markout multiple at the end of the day", color=t["ink2"], fontsize=9)
    axes[0].text(1.8, d["picked_c"] + 0.04, f"best fixed multiple on the tuning days, x{d['picked_c']:g}",
                 ha="left", va="bottom", fontsize=8.5, color=t["ink2"])
    axes[0].legend(frameon=False, fontsize=9, labelcolor=t["ink"], loc="upper right", bbox_to_anchor=(1, 0.93))
    axes[1].set_xlabel(f"trading day ({d['bots']} bots per line, each keeps its multiple overnight and moves it "
                       f"{STEP:g} a round; band: middle 80% of bots)", color=t["ink2"], fontsize=9)
    fig.suptitle("The bot learns its own charge for the informed trader", x=0.01, ha="left",
                 fontsize=12, color=t["ink"])
    fig.tight_layout()
    fig.savefig(path, facecolor=t["bg"], **save)
    plt.close(fig)
    print("saved", path)


draw(THEMES["light"], "assets/learn.svg")
draw(THEMES["light"], "assets/learn.png", dpi=150)
draw(THEMES["dark"], "assets/learn-dark.png", dpi=150)
