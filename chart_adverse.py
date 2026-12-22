"""draws assets/adverse.png (plus svg and dark) from results/adverse.json: what each rule made a day over plain 0.6

  python -m experiments.adverse
  python chart_adverse.py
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
            color = t["gold"] if "markout" in r else t["wine"]
            ax.errorbar(row["vs_fixed_06"], i, xerr=1.96 * row["se"], fmt="o", color=color, ms=7, capsize=3, lw=1.5)
            ax.text(row["vs_fixed_06"], i - 0.3, f"{row['vs_fixed_06']:+.1f}, swing {row['std']:.0f}".replace("-", "−"),
                    ha="center", fontsize=9, color=t["ink2"])
        ax.set_title(TITLES.get(m, m), fontsize=11, color=t["ink"], loc="left")
        ax.set_xlim(lo - 4, max(hi, 0) + 4)
        ax.grid(axis="x", color=t["grid"], lw=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color(t["ink2"])
        ax.tick_params(colors=t["ink2"], labelsize=9, length=0)
    axes[0].set_yticks(range(len(rules)), rules, fontsize=9.5, color=t["ink"])
    axes[0].set_ylim(len(rules) - 0.5, -0.9)
    axes[1].set_xlabel(f"profit per day against the plain 0.6 spread on the same {d['days']:,} days "
                       "(bars: 95% interval)\nswing: how much daily profit moves; plain 0.6 is 40 to 42", color=t["ink2"], fontsize=9)
    fig.suptitle("Charging for the informed trader: each rule against a plain 0.6 spread",
                 x=0.01, ha="left", fontsize=12, color=t["ink"])
    fig.tight_layout()
    fig.savefig(path, facecolor=t["bg"], **save)
    plt.close(fig)
    print("saved", path)


draw(THEMES["light"], "assets/adverse.svg", metadata=dict.fromkeys(["Creator", "Date", "Format", "Type"]))
draw(THEMES["light"], "assets/adverse.png", dpi=150)
draw(THEMES["dark"], "assets/adverse-dark.png", dpi=150)
