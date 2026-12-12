"""Draws assets/adverse.svg, assets/adverse.png and assets/adverse-dark.png from results/adverse.json:
how much each rule made per day compared with the plain 0.6 spread on the same days,
labelled with how much its daily profit swings (std).

  python -m experiments.adverse
  python chart_adverse.py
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

d = json.load(open("results/adverse.json"))
markets = list(d["markets"])
rules = [r for r in d["markets"][markets[0]] if r != "fixed 0.6"]


def draw(t, path, **save):
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), sharey=True, facecolor=t["bg"])
    lo = min(d["markets"][m][r]["vs_fixed_06"] - 2 * d["markets"][m][r]["se"] for m in markets for r in rules)
    hi = max(d["markets"][m][r]["vs_fixed_06"] + 2 * d["markets"][m][r]["se"] for m in markets for r in rules)
    for ax, m in zip(axes, markets):
        ax.set_facecolor(t["panel"])
        ax.axvline(0, color=t["ink2"], lw=1)
        for i, r in enumerate(rules):
            row = d["markets"][m][r]
            color = t["gold"] if "markout" in r else t["sea"]
            ax.errorbar(row["vs_fixed_06"], i, xerr=1.96 * row["se"], fmt="o", color=color, ms=7, capsize=3, lw=1.5)
            ax.text(row["vs_fixed_06"], i - 0.3, f"{row['vs_fixed_06']:+.1f}, std {row['std']:.0f}".replace("-", "−"),
                    ha="center", fontsize=9, color=t["ink2"])
        ax.set_title(TITLES.get(m, m), fontsize=11, color=t["ink"], loc="left")
        ax.set_xlim(lo - 1, max(hi, 0) + 2)
        ax.grid(axis="x", color=t["grid"], lw=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(t["ink2"])
        ax.tick_params(colors=t["ink2"], labelsize=9, length=0)
    axes[0].set_yticks(range(len(rules)), rules, fontsize=9.5, color=t["ink"])
    axes[0].set_ylim(len(rules) - 0.5, -0.9)
    axes[1].set_xlabel(f"profit per day against the plain 0.6 spread on the same {d['days']:,} days "
                       "(bars: 95% interval)\nstd: how much daily profit swings; plain 0.6 is 39 to 42", color=t["ink2"], fontsize=9)
    fig.suptitle("Charging for the informed trader: each rule against a plain 0.6 spread",
                 x=0.01, ha="left", fontsize=12, color=t["ink"])
    fig.tight_layout()
    fig.savefig(path, facecolor=t["bg"], **save)
    plt.close(fig)
    print("saved", path)


draw(THEMES["light"], "assets/adverse.svg")
draw(THEMES["light"], "assets/adverse.png", dpi=150)
draw(THEMES["dark"], "assets/adverse-dark.png", dpi=150)
