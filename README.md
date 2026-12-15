# Mini market maker

[![tests](https://github.com/RaulCR-cs/market-maker/actions/workflows/tests.yml/badge.svg)](https://github.com/RaulCR-cs/market-maker/actions/workflows/tests.yml)

![Banner](assets/banner.png)

Side note: I made the banner above in Blender, from this project's own numbers. No AI images.

A small simulation of what market makers like Optiver and IMC do: quote a buy price and a sell price, earn the spread, and avoid getting stuck holding too much.

```
pip install -r requirements.txt
python sim.py
```

That writes `out/pnl.png`: profit and inventory for 3 strategies.

- `python -m experiments.strategies` runs 6 strategies over 200 simulated days each (`out/strategies.png`).
- `python -m experiments.widen` tests widening the spread after a big price move (`out/widen.png`).
- `python -m experiments.bursts` reruns that test with calm and wild stretches in the price.
- `python -m experiments.adapt` lets the bot measure volatility itself and set its spread from it (1,000 days).
- `python -m experiments.avellaneda_stoikov` tests the Avellaneda and Stoikov (2008) model against my spreads (1,000 days).
- `python -m experiments.adverse` charges the textbook spread for the informed trader, either a fixed amount or a cost the bot measures from its own fills.
- `python -m experiments.learn` lets the bot pick its own markout multiple with an A/B test while it trades, within a day and carried over 40 days.
- `python -m experiments.seed_blocks` checks how much a 150 day result moves from one block of days to the next.
- `python chart_market_maker.py` redraws the charts from the saved results (needs Playwright). `python chart_as.py` draws `assets/as.png` and `python chart_adverse.py` draws `assets/adverse.png` and `python chart_learn.py` draws `assets/learn.png`.
- Tests: `python -m unittest discover -s tests -t .`

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/strategies-dark.png">
  <img alt="Profit after each of 200 simulated days for six spread settings" src="assets/strategies.png" width="600">
</picture>

Over 200 simulated days, a tight 0.2 spread with skew lost money on 68% of days. A 0.6 spread with inventory skew lost on only 9%, with an average profit of 49.0. Leaning quotes against inventory cut risk about 5x. Full numbers are in FINDINGS.md.

Widening the spread for 20 steps after a big price jump, same 200 days:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/widen-dark.png">
  <img alt="Profit divided by risk for each base spread, with and without widening after a big move" src="assets/widen.png" width="600">
</picture>

With calm and wild stretches added to the price, tripling the spread after a jump kept profit at the 1.0 spread about the same and cut the losing days from 22 to 11 out of 200. A rerun over 1,000 days shrank that to 116 to 93:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/bursts-dark.png">
  <img alt="Profit divided by risk before and after widening, in a steady market and one with calm and wild stretches" src="assets/bursts.png" width="600">
</picture>

Then I tried the standard textbook model, Avellaneda and Stoikov (2008). It lost to my plain 0.6 spread in all three markets, by 7 to 11 a day over 1,000 days. Its spread only pays for inventory risk, and here the bigger cost is the informed trader, which the paper's model doesn't include:

<img alt="Average profit per day for four quoting rules in three markets" src="assets/as.png" width="700">

So I made the textbook spread pay for the informed trader. One version adds a fixed amount. The other has the bot check each fill a few steps later, measure how far the price moved against it, and charge that cost back into its spread. Tuned for profit, both caught up with the 0.6 spread (+2.4 to +2.9 a day in the steady market, within noise elsewhere), but their daily profit swung 23% to 46% more. Tuned for steadiness, they had the fewest losing days of any rule on these 1,000 days, 77 in the steady market:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/adverse-dark.png">
  <img alt="Profit per day against a plain 0.6 spread for seven quoting rules in three markets" src="assets/adverse.png" width="700">
</picture>

Last, I let the bot pick that markout multiple by itself. It quotes 50 steps with the multiple a bit higher, 50 with it a bit lower, and moves toward whichever made more. One day is only 19 votes, too few to learn from. Bots that keep their multiple overnight got there from both sides, from x1.5 down to about x0.3 and from x0 up to about x0.2, close to the x0.25 that did best on the tuning days. But on the 1,000 test days x0.25 on the 0.6 spread was worth +0.9, -0.8 and +1.4 a day, all noise. Checking why, I found that 150 tuning days can't separate settings closer than about 7 a day, which is why tuned rules in this project keep looking better than they are:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/learn-dark.png">
  <img alt="Markout multiple over 40 trading days for bots starting at 0 and at 1.5, in three markets" src="assets/learn.png" width="700">
</picture>

## Project layout
```
sim.py           the market and the bot: price, traders, quoting rules
experiments/     one script per question, run from this folder with python -m
chart_*.py       draw the README charts from saved results
results/         small saved results (JSON)
tests/           unit tests, run on every push
assets/          banner and charts
FINDINGS.md      what each experiment found, in order
```
Experiment output goes to out/, which isn't committed.

## Next steps
- [x] Add a strategy that widens the spread after a big move. It only helps when the spread is too tight (see FINDINGS.md).
- [x] Run 200 seeds and compare average profit and risk (see FINDINGS.md)
- [x] Add calm and wild periods to the price and re-test widening. With wild stretches, tripling the spread after a jump halved the losing days at the 1.0 spread (see FINDINGS.md).
- [x] Let the bot measure recent volatility itself and set its spread from it. It only paid at the 1.0 spread with wild stretches (+4.8 a day, see FINDINGS.md).
- [x] Make the informed trader show up more during wild stretches. Widen only had the fewest losing days there.
- [x] Test the Avellaneda and Stoikov model. It lost, because it has no informed trader.
- [x] Add an adverse selection term to the textbook spread and see if it catches up. Tuned for profit it does, but its daily profit swings 23% to 46% more (see FINDINGS.md).
- [x] Let the bot pick its own markout multiple as it trades. Kept overnight it finds the right area from either side in about 30 days, but on the 0.6 spread that area is worth about nothing (see FINDINGS.md).
- [ ] Stop the markout charge from feeding on itself on a fixed spread (cap it, or count only fills the noise traders would have taken). Judging the multiple by profit already kept it low.
- [ ] Retune the earlier winners with a paired test on more days, since 150 tuning days can't tell settings apart by less than about 7 a day
- [ ] Let the learner tune the spread itself, not just the markout charge, and see if it finds 0.6 from 0.3 or 1.0
