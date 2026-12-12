"""Draws assets/strategies.png and assets/widen.png (plus -dark versions) from the saved results.

  python -m experiments.strategies            # writes out/strategies.json
  python -m experiments.widen      # writes out/widen.json
  python -m experiments.bursts      # writes out/bursts.json
  python chart_market_maker.py    # writes the PNGs into assets/

The charts are plain SVG built from the numbers; Playwright (pip install playwright,
then `playwright install chromium`) turns them into PNGs, 400px wide at 3x.
"""
import json
import pathlib

import numpy as np

THEMES = {
    "light": dict(surface="#ffffff", ink="#191919", ink2="#666666", grid="#e7e7e7", base="#c2c2c2",
                  series="#257de0", muted="#737373"),
    "dark": dict(surface="#191919", ink="#efefef", ink2="#9c9c9c", grid="#303030", base="#474747",
                 series="#338ced", muted="#8c8c8c"),
}
W, LEFT, RIGHT = 400, 16, 384
FONT = "font-family=\"'Segoe UI', system-ui, -apple-system, sans-serif\""


def text(x, y, s, t, size=11.5, color="ink2", weight=None, anchor=None, halo=False):
    extra = f' font-weight="{weight}"' if weight else ""
    extra += f' text-anchor="{anchor}"' if anchor else ""
    if halo:
        extra += f' stroke="{t["surface"]}" stroke-width="4" paint-order="stroke"'
    return f'<text x="{x:.2f}" y="{y}" font-size="{size}" fill="{t[color]}"{extra}>{s}</text>'


def minus(v):
    return str(v).replace("-", "−")


def header(t, title, lines):
    out = [text(LEFT, 24, title, t, size=15, color="ink", weight=600)]
    out += [text(LEFT, 43 + 16 * i, s, t) for i, s in enumerate(lines)]
    return out


def wrap(t, body, h):
    return "\n".join([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" {FONT}>',
                      f'<rect width="{W}" height="{h}" fill="{t["surface"]}"/>', *body, "</svg>"])


# ---------- strategies: spread of final profit over 200 days ----------

STRAT_LABELS = {
    "0.2, no skew": "Spread 0.2, no skew",
    "0.2 + skew": "Spread 0.2 with skew",
    "0.4 + skew": "Spread 0.4 with skew",
    "0.6 + skew": "Spread 0.6 with skew",
    "1.0 + skew": "Spread 1.0 with skew",
    "1.5 + skew": "Spread 1.5 with skew",
}


def strategies_svg(data, t):
    xmin, xmax = -400, 300
    x = lambda v: LEFT + (v - xmin) / (xmax - xmin) * (RIGHT - LEFT)
    top, row = 92, 46
    rows = list(data["results"].items())
    bottom = top + row * len(rows) - 12
    out = header(t, "Market maker: profit after each simulated day",
                 [f"{data['days']} days of {data['steps']:,} steps for each strategy.",
                  "Skew means leaning prices against the stock you hold."])
    for v in range(xmin, xmax + 1, 100):
        if v:
            out.append(f'<line x1="{x(v):.2f}" x2="{x(v):.2f}" y1="{top - 14}" y2="{bottom}" stroke="{t["grid"]}"/>')
        out.append(text(x(v), bottom + 16, minus(v), t, size=11, anchor="middle"))
    out.append(f'<line x1="{x(0):.2f}" x2="{x(0):.2f}" y1="{top - 14}" y2="{bottom}" stroke="{t["base"]}"/>')
    for i, (name, finals) in enumerate(rows):
        f = np.array(finals)
        p5, p25, p50, p75, p95 = np.percentile(f, [5, 25, 50, 75, 95])
        y0 = top + i * row
        cy = y0 + 15
        out.append(text(LEFT, y0, STRAT_LABELS.get(name, name), t, size=12, color="ink", halo=True))
        out.append(text(RIGHT, y0, f"lost money on {np.mean(f < 0):.0%} of days", t, size=11, anchor="end", halo=True))
        out.append(f'<line x1="{x(p5):.2f}" x2="{x(p95):.2f}" y1="{cy}" y2="{cy}" stroke="{t["series"]}" stroke-width="2" stroke-linecap="round"/>')
        out.append(f'<rect x="{x(p25):.2f}" y="{cy - 7}" width="{x(p75) - x(p25):.2f}" height="14" rx="4" fill="{t["series"]}"/>')
        out.append(f'<line x1="{x(p50):.2f}" x2="{x(p50):.2f}" y1="{cy - 7}" y2="{cy + 7}" stroke="{t["surface"]}" stroke-width="2"/>')
    out.append(text(LEFT, bottom + 36, "Final profit for the day. The thick bar holds the middle half of the", t, size=11))
    out.append(text(LEFT, bottom + 51, "days, the thin line 90% of them, and the gap marks the median.", t, size=11))
    return wrap(t, out, bottom + 62)


# ---------- widen: profit/risk with and without widening ----------

VARIANTS = [  # (key suffix, label)
    ("plain", "Same spread all the time"),
    ("x2 after >0.5", "Double it after a jump over 0.5"),
    ("x3 after >0.5", "Triple it after a jump over 0.5"),
    ("x2 after >0.3", "Double it after a jump over 0.3"),
    ("x3 after >0.3", "Triple it after a jump over 0.3"),
]


def widen_svg(data, t):
    res = data["results"]
    xmax = 1.6
    LAB = 190                                   # bars start here; names sit to the left
    x = lambda v: LAB + v / xmax * (RIGHT - 28 - LAB)
    out = header(t, "Market maker: widening the spread after a big move",
                 [f"Average profit divided by its standard deviation, {data['days']} days each.",
                  "Higher is better. Widening lasts 20 steps."])
    y = 86
    bar, pitch = 14, 21
    ticks_y0 = y
    rows_svg = []
    for base in ("0.4", "0.6", "1.0"):
        rows_svg.append(text(LEFT, y + 8, f"Base spread {base}", t, size=12, color="ink", weight=600, halo=True))
        y += 16
        for key, label in VARIANTS:
            v = res[f"{base} {key}"]
            score = v["mean"] / v["std"]
            fill = t["muted"] if key == "plain" else t["series"]
            w = x(score) - LAB
            rows_svg.append(text(LAB - 8, y + bar - 3, label, t, size=11, color="ink", anchor="end"))
            rows_svg.append(f'<path d="M{LAB},{y} H{LAB + w - 4:.2f} A4,4 0 0 1 {LAB + w:.2f},{y + 4} V{y + bar - 4} '
                            f'A4,4 0 0 1 {LAB + w - 4:.2f},{y + bar} H{LAB} Z" fill="{fill}"/>')
            rows_svg.append(text(LAB + w + 5, y + bar - 3, f"{score:.2f}", t, size=11, color="ink"))
            y += pitch
        y += 12
    bottom = y - 12
    for v in (0.5, 1.0, 1.5):
        out.append(f'<line x1="{x(v):.2f}" x2="{x(v):.2f}" y1="{ticks_y0}" y2="{bottom}" stroke="{t["grid"]}"/>')
        out.append(text(x(v), bottom + 16, f"{v:.1f}", t, size=11, anchor="middle"))
    out.append(text(x(0), bottom + 16, "0", t, size=11, anchor="middle"))
    out += rows_svg
    out.append(f'<line x1="{LAB}" x2="{LAB}" y1="{ticks_y0}" y2="{bottom}" stroke="{t["base"]}"/>')
    out.append(text(LEFT, bottom + 36, "Gray bars never widen. A jump is a move in the estimated price.", t, size=11))
    return wrap(t, out, bottom + 46)


# ---------- bursts: does tripling the spread after a jump help, steady vs calm-and-wild ----------

def bursts_svg(data, t):
    m = data["markets"]
    xmin, xmax = 0.3, 1.8
    LAB = 150
    x = lambda v: LAB + (v - xmin) / (xmax - xmin) * (RIGHT - 30 - LAB)
    pr = lambda r: r["mean"] / r["std"]
    out = header(t, "Widening the spread when markets get wild",
                 ["Profit divided by risk, 200 days each, before and after tripling",
                  "the spread for 20 steps after a price jump over 0.5."])
    ly = 80
    out += [f'<circle cx="{LEFT + 5}" cy="{ly - 4}" r="4.5" fill="{t["muted"]}"/>',
            text(LEFT + 14, ly, "Never widen", t),
            f'<circle cx="{LEFT + 105}" cy="{ly - 4}" r="4.5" fill="{t["series"]}"/>',
            text(LEFT + 114, ly, "Triple after a jump", t)]
    y = 106
    top = y
    rows = []
    for base in ("0.4", "0.6", "1.0"):
        rows.append(text(LEFT, y + 4, f"Base spread {base}", t, size=12, color="ink", weight=600, halo=True))
        y += 20
        for market, label in (("steady", "Steady market"), ("bursts", "Calm and wild")):
            a, b = pr(m[market][f"{base} plain"]), pr(m[market][f"{base} x3 after >0.5"])
            rows.append(text(LAB - 10, y + 4, label, t, size=11, color="ink", anchor="end"))
            rows.append(f'<line x1="{x(a):.2f}" x2="{x(b):.2f}" y1="{y}" y2="{y}" stroke="{t["base"]}" stroke-width="2"/>')
            rows.append(f'<circle cx="{x(a):.2f}" cy="{y}" r="4.5" fill="{t["muted"]}" stroke="{t["surface"]}" stroke-width="2"/>')
            rows.append(f'<circle cx="{x(b):.2f}" cy="{y}" r="4.5" fill="{t["series"]}" stroke="{t["surface"]}" stroke-width="2"/>')
            lx, anchor = (x(b) + 9, None) if b >= a else (x(b) - 9, "end")
            rows.append(text(lx, y + 4, f"{b:.2f}", t, size=11, color="ink", weight=600, anchor=anchor))
            y += 22
        y += 10
    bottom = y - 14
    for v in (0.5, 1.0, 1.5):
        out.append(f'<line x1="{x(v):.2f}" x2="{x(v):.2f}" y1="{top + 10}" y2="{bottom}" stroke="{t["grid"]}"/>')
        out.append(text(x(v), bottom + 16, f"{v:.1f}", t, size=11, anchor="middle"))
    out += rows
    out.append(text(LEFT, bottom + 36, "Higher is better. Both markets have the same average volatility.", t, size=11))
    out.append(text(LEFT, bottom + 51, "Wild stretches move 4x as much per step and fill about 20% of the day.", t, size=11))
    return wrap(t, out, bottom + 62)


def render(svgs):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        for path, s in svgs.items():
            page = b.new_page(viewport={"width": W, "height": 300}, device_scale_factor=3)
            page.set_content(f"<!doctype html><meta charset='utf-8'><style>body{{margin:0}}svg{{display:block}}</style>{s}")
            page.locator("svg").screenshot(path=path)
            print("saved", path)
        b.close()


def main():
    assets = pathlib.Path("assets"); assets.mkdir(exist_ok=True)
    strat = json.loads(pathlib.Path("out/strategies.json").read_text())
    widen = json.loads(pathlib.Path("out/widen.json").read_text())
    bursts = json.loads(pathlib.Path("out/bursts.json").read_text())
    svgs = {}
    for mode, t in THEMES.items():
        sfx = "" if mode == "light" else "-dark"
        svgs[f"assets/strategies{sfx}.png"] = strategies_svg(strat, t)
        svgs[f"assets/widen{sfx}.png"] = widen_svg(widen, t)
        svgs[f"assets/bursts{sfx}.png"] = bursts_svg(bursts, t)
    render(svgs)


if __name__ == "__main__":
    main()
