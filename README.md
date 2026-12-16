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
- `python -m experiments.adapt` lets the bot set its spread from how jumpy the price has been (1,000 days).
- `python -m experiments.avellaneda_stoikov` tests the Avellaneda and Stoikov (2008) model against my spreads (1,000 days).
- `python -m experiments.adverse` makes the textbook spread pay for the trader who knows the real price.
- `python -m experiments.learn` lets the bot learn that charge by itself while it trades.
- `python -m experiments.seed_blocks` checks how much a 150 day result moves from one block of days to the next.
- The `chart_*.py` scripts redraw the charts from the saved results (needs Playwright).
- Tests: `python -m unittest discover -s tests -t .`

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/strategies-dark.png">
  <img alt="Profit after each of 200 simulated days for six spread settings" src="assets/strategies.png" width="600">
</picture>

Over 200 simulated days, a tight 0.2 spread lost money on 68% of days and a 0.6 spread on only 9%, making 49.0 on average. Nudging both prices to sell off whatever the bot's holding cut the risk about 5 times. Full numbers are in FINDINGS.md.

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

Then I tried the textbook model (Avellaneda and Stoikov, 2008). It lost to my plain 0.6 spread in all three markets, by 7 to 11 a day. The paper doesn't have a trader who knows the real price, and in this sim that trader is the bigger cost:

<img alt="Average profit per day for four quoting rules in three markets" src="assets/as.png" width="700">

So I made the textbook spread pay for that trader. One version just adds a fixed amount. The other checks each trade a few steps later, sees how much it lost, and adds that to the spread. Tuned for profit, both caught up with the 0.6 spread, but their daily profit swung 23% to 46% more. Tuned to be steady, they had the fewest losing days of any rule (77 out of 1,000 in the steady market):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/adverse-dark.png">
  <img alt="Profit per day against a plain 0.6 spread for seven quoting rules in three markets" src="assets/adverse.png" width="700">
</picture>

Last, I let the bot work out how much to charge by itself. It charges a bit more for 50 steps, a bit less for 50, and moves toward whichever made more. One day isn't enough to learn anything, but bots that kept going day after day settled on charging about a quarter of what they'd lost, the same as the best setting from tuning. Then on the 1,000 test days that setting was worth basically nothing (+0.9, -0.8 and +1.4 a day). I checked why: 150 tuning days can't tell apart settings closer than about 7 a day, so every tuned rule in here probably looks better than it is:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/learn-dark.png">
  <img alt="How much of its losses the bot charges back, over 40 trading days, for bots starting at 0 and at 1.5, in three markets" src="assets/learn.png" width="700">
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
- [x] Run 200 simulated days and compare average profit and risk (see FINDINGS.md)
- [x] Add calm and wild periods to the price and re-test widening. With wild stretches, tripling the spread after a jump halved the losing days at the 1.0 spread (see FINDINGS.md).
- [x] Let the bot set its spread from how jumpy the price has been. It only paid at the 1.0 spread with wild stretches (+4.8 a day, see FINDINGS.md).
- [x] Make the trader who knows the real price show up more during wild stretches. Widening had the fewest losing days there.
- [x] Test the Avellaneda and Stoikov model. It lost, because it has no trader who knows the real price.
- [x] Make the textbook spread pay for trades with that trader. Tuned for profit it catches up, but its daily profit swings 23% to 46% more (see FINDINGS.md).
- [x] Let the bot learn that charge as it trades. It gets close in about 30 days, but on the 0.6 spread it's worth about nothing (see FINDINGS.md).
- [ ] Stop that charge from pushing itself higher on a fixed spread
- [ ] Retune the earlier winners on more days
- [ ] Let the learner tune the spread too and see if it finds 0.6 starting from 0.3 or 1.0
