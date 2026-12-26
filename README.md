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

To try quoting yourself, run `python play.py`. You set the spread, and how hard to sell off what you're holding, through a 20 round day, then see how you did against my 0.6 bot on the exact same day.

Or [play it in your browser](https://raulcr-cs.github.io/market-maker/). Nothing to install. You can also put the bot in your market there, where it fights you for the same trades.

- `python -m experiments.strategies` runs 7 strategies over the same 200 simulated days (`out/strategies.png`).
- `python -m experiments.spreads` compares six spreads over 10,000 days.
- `python -m experiments.widen` tests widening the spread after a big price move (`out/widen.png`).
- `python -m experiments.bursts` reruns that test with calm and wild stretches in the price.
- `python -m experiments.adapt` lets the bot set its spread from how jumpy the price has been (1,000 days).
- `python -m experiments.avellaneda_stoikov` tests the Avellaneda and Stoikov (2008) model against my spreads (1,000 days).
- `python -m experiments.adverse` makes the textbook spread pay for the trader who knows the real price.
- `python -m experiments.learn` lets the bot learn that charge by itself while it trades.
- `python -m experiments.feedback` checks if that charge pushes itself up.
- `python -m experiments.learn_spread` lets the bot tune its spread too.
- `python -m experiments.rival` puts two or more bots in one market.
- `python -m experiments.seed_blocks` checks how much a 150 day result moves from one block of days to the next.
- `python readme_numbers.py` prints every result quoted on this page, worked out from the saved files. The tests fail if one stops matching.
- The `chart_*.py` scripts redraw the charts from the saved results (needs Playwright).
- Tests: `python -m unittest discover -s tests -t .`

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/strategies-dark.png">
  <img alt="Profit after each of 200 simulated days for seven spread settings" src="assets/strategies.png" width="600">
</picture>

Over 200 simulated days, a tight 0.2 spread lost money on about 70% of days. Spreads from 0.6 to 1.0 did best, making 41 to 44 a day and losing money on 13 to 16% of days. Nudging both prices to sell off whatever the bot's holding cut the risk about 4 times. Full numbers are in FINDINGS.md.

Widening the spread for 20 steps after a big price jump, same 200 days:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/widen-dark.png">
  <img alt="Profit divided by risk for each base spread, with and without widening after a big move" src="assets/widen.png" width="600">
</picture>

I also let the bot set its spread from how jumpy the price has been. It only paid at the 1.0 spread with wild stretches (+4.4 a day, see FINDINGS.md).

With calm and wild stretches added to the price, tripling the spread after a jump kept profit at the 1.0 spread about the same and took the losing days from 26 to 22 out of 200. Over 1,000 days it was 104 to 96, so it barely helps:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/bursts-dark.png">
  <img alt="Profit divided by risk before and after widening, in a steady market and one with calm and wild stretches" src="assets/bursts.png" width="600">
</picture>

Then I tried the textbook model (Avellaneda and Stoikov, 2008). It lost to my plain 0.6 spread in all three markets, by 11 to 12 a day. Its spread averages about the same as mine, but it sells off what it's holding too hard. My 0.6 spread selling stock off 3 times harder loses about as much:

<img alt="Average profit per day for five quoting rules in three markets" src="assets/as.png" width="700">

The paper also has no trader who knows the real price, so I made the textbook spread pay for that trader. One version just adds a fixed amount. The other checks each trade a few steps later, sees how much it lost, and adds that to the spread. Tuned for profit, both caught up with the 0.6 spread, but their daily profit swung 18% to 37% more. Tuned to be steady, they swung less than 0.6 but made 6 to 9 a day less:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/adverse-dark.png">
  <img alt="Profit per day against a plain 0.6 spread for seven quoting rules in three markets" src="assets/adverse.png" width="700">
</picture>

Last, I let the bot work out how much to charge by itself. It charges a bit more for 50 steps, a bit less for 50, and moves toward whichever made more. One day isn't enough to learn anything, but bots that kept going day after day ended up charging 0.13 to 0.35 of what they'd lost, near the 0.25 that did best in tuning. On the 1,000 test days a fixed 0.25 was only worth 0 to 1.8 a day, and the bots that learned it didn't make even that. On the 0.6 spread the charge is worth 1.8 a day at most. I first tuned this on only 150 days, which can't tell apart settings closer than about 2.5 a day, so I redid it on 3,000. The same charge still came out on top:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/learn-dark.png">
  <img alt="How much of its losses the bot charges back, over 40 trading days, for bots starting at 0 and at 1.5, in three markets" src="assets/learn.png" width="700">
</picture>

Does the charge feed on itself? Yes. Charging makes the spread wider, so fewer random traders show up and more of the ones left know the real price. Each trade then loses more and the charge goes up again. On a 0.6 spread, charging the full loss more than doubled the loss per trade (0.19 to 0.41), and the spread ended up at 1.43 instead of about 1. It does stop climbing there, though.

Can it tune the spread too? Sort of. The best fixed spread is about 0.7 or 0.8, not 0.6, though anything from 0.6 to 0.8 is within about 3 a day of it. Taking small steps, bots that started at 0.3 and at 1.0 both ended up around 0.7 or 0.8. They never stop testing and drifting though, so they made 2 to 4 a day less than leaving it at 0.6. Tuning the spread and the charge together was worse, 7 to 11 a day less.

Then I put a second market maker in the same market, where each trader takes whichever price is better. Say your rival quotes 0.75. Quoting 0.75 too earns you about 23 a day, and quoting 0.6 earns about 45. So you undercut them, they undercut you back, and it goes on down to 0.3. There's almost nothing left to earn there, so jumping back up to 1.0 comes out about even. At 1.0 you only trade once the tight bot is holding so much that it has moved its price out of your way, about 10 trades a day against its 762. In all 4 markets I tried, no spread was the best answer to itself.

Then I let the bots learn their spreads with the same wider and tighter test as before. A bot alone settled around 0.72 and made about 40 a day. Two of them ended up around 0.40 and made about 2.5 a day each, so they never learned to keep their spreads wide together. With 3 or 4 bots they lost money, and so did 2 in the market with more informed traders:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/rival-dark.png">
  <img alt="The best spread to quote against each rival spread, and the spreads learned over 200 days by a bot alone and by two bots against each other" src="assets/rival.png" width="700">
</picture>

## Project layout
```
sim.py              the market and the bot: price, traders, quoting rules
play.py             a small game: you against the bot
web.py              the same game for the browser
index.html          the web page you play it on
experiments/        one script per question, run from this folder with python -m
chart_*.py          draw the README charts from saved results
readme_numbers.py   prints the results quoted here
results/            saved results (JSON), where the numbers on this page come from
tests/              unit tests, run on every push
assets/             banner and charts
FINDINGS.md         what each experiment found, in order
```
Everything else an experiment writes goes to out/, which isn't committed.

## Next steps
- [x] Put a second market maker in the same market.
- [ ] Let the learning bots see the rival's last spread, and check if they learn to keep prices high together.
- [ ] Let rivals set their own skew, since the wide bot only trades when the tight one skews out of the way.
