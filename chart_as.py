"""draws assets/as.png from results/as.json: average profit per day for each rule in each market

  python -m experiments.avellaneda_stoikov
  python chart_as.py
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BG, PANEL, INK, INK2, WINE, GOLD, GRID = "#efdfe3", "#f6ecee", "#240a13", "#5e2d3a", "#a3324f", "#a07820", "#e0c6cd"

d = json.load(open("results/as.json"))
markets = list(d["markets"])
rules = list(d["markets"][markets[0]])
labels = [r.replace(" (gamma", "\n(gamma") for r in rules]

fig, axes = plt.subplots(1, 3, figsize=(11, 3.6), sharey=True, facecolor=BG)
for ax, m in zip(axes, markets):
    rows = d["markets"][m]
    ax.set_facecolor(PANEL)
    for i, r in enumerate(rules):
        row = rows[r]
        se = 1.96 * row["std"] / d["days"] ** 0.5
        color = GOLD if r.startswith("Avellaneda") else WINE
        ax.errorbar(row["mean"], i, xerr=se, fmt="o", color=color, ms=7, capsize=3, lw=1.5)
        ax.text(row["mean"], i - 0.28, f"{row['mean']:.1f}", ha="center", fontsize=9, color=INK2)
    ax.set_title({"wild brings informed traders": "calm and wild, more informed\ntraders when wild"}.get(m, m),
                 fontsize=11, color=INK, loc="left")
    ax.set_xlim(25, 60)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=9, length=0)
axes[0].set_yticks(range(len(rules)), labels, fontsize=9, color=INK)
axes[0].set_ylim(len(rules) - 0.5, -0.8)
axes[1].set_xlabel(f"average profit per day over {d['days']:,} simulated days (bars: 95% interval of the average)", color=INK2, fontsize=9)
fig.suptitle("Average profit per day for each quoting rule, in three markets", x=0.01, ha="left", fontsize=12, color=INK)
fig.tight_layout()
fig.savefig("assets/as.png", dpi=150, facecolor=BG)
print("saved assets/as.png")
