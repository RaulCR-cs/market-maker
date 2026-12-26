# Findings (Dec 10 to 23, 2026)

I reran everything on Dec 22 after finding a bug. Changing the spread also changed the random draws, so two rules on "the same day" were getting different prices. Now each day's prices and traders are drawn first and every rule gets exactly the same day. All the numbers below are from the rerun.

Setup: 200 simulated days per strategy, 2,000 steps each. Fake traders show up less when the spread is wide, and one trader who knows the real price picks off any quote that's wrong.

| Spread | Inventory skew | Avg profit | Daily swing | Profit / risk | Losing days | Avg max inventory |
|---|---|---|---|---|---|---|
| 0.2 | no | -21.5 | 188.3 | -0.11 | 50.0% | 41.2 |
| 0.2 | yes | -23.5 | 48.8 | -0.48 | 69.5% | 14.1 |
| 0.4 | yes | 23.4 | 45.3 | 0.52 | 27.0% | 12.7 |
| 0.6 | yes | 41.4 | 43.7 | 0.95 | 15.5% | 11.7 |
| 0.8 | yes | 43.8 | 40.4 | 1.08 | 13.0% | 10.6 |
| 1.0 | yes | 40.5 | 36.4 | 1.11 | 13.5% | 9.6 |
| 1.5 | yes | 24.8 | 29.6 | 0.84 | 17.5% | 7.4 |

1. Nudging both prices to sell off what the bot's holding cut the risk about 4 times (the daily swing went from 188 to 49). Without it the worst day lost 818.
2. Too tight loses, because the trader who knows the price picks you off and everyone else doesn't pay enough to cover it.
3. Too wide earns less, since fewer traders turn up, but it doesn't lose. A 1.5 spread still made 24.8 a day.
4. The sweet spot was a spread of 0.6 to 1.0. On 10,000 days 0.8 came out best, 3.0 a day ahead of 0.6 and about 3.5 ahead of 1.0 (`experiments/spreads.py`).

These are toy numbers from a made-up market. The trade-off is real, the exact values aren't.

## Widening the spread after a big move (Dec 11, 2026)

When the bot's price guess jumps a lot in one step (usually because it just got picked off), double or triple the spread for 20 steps. Same 200 days. Script: `experiments/widen.py`.

| Base spread | Plain: avg profit (profit/risk) | Best widening variant | Its avg profit (profit/risk) |
|---|---|---|---|
| 0.4 | 23.4 (0.52) | x2 after a jump > 0.3 | 32.7 (0.76) |
| 0.6 | 41.4 (0.95) | x2 after a jump > 0.5 | 40.5 (0.97) |
| 1.0 | 40.5 (1.11) | x2 after a jump > 0.5 | 34.5 (0.98) |

It only helped when the spread was already too tight (+9.3 a day at 0.4). At 0.6 the best version made no real difference, and at 1.0 every version cost at least 6 a day. Plain 0.6 still made more than every version of it.

## Calm and wild stretches (Dec 11, 2026)

The price now switches between calm stretches (step 0.1) and wild ones (0.4), wild about 20% of the day. Same average risk as the steady market. Script: `experiments/bursts.py`.

| Base spread | Market | Plain: avg profit (profit/risk), losing days | Triple after a jump > 0.5 | Same-day difference (give or take) |
|---|---|---|---|---|
| 0.4 | steady | 23.4 (0.52), 27.0% | 25.7 (0.59), 25.0% | +2.3 (0.9) |
| 0.4 | calm and wild | 35.4 (0.75), 18.5% | 38.2 (0.83), 17.5% | +2.8 (1.2) |
| 0.6 | steady | 41.4 (0.95), 15.5% | 37.1 (0.91), 18.5% | -4.3 (1.0) |
| 0.6 | calm and wild | 47.9 (1.10), 11.0% | 47.1 (1.12), 10.5% | -0.8 (1.1) |
| 1.0 | steady | 40.5 (1.11), 13.5% | 32.4 (0.93), 17.5% | -8.1 (0.9) |
| 1.0 | calm and wild | 39.5 (0.99), 13.0% | 40.9 (1.14), 11.0% | +1.4 (1.0) |

- At the 1.0 spread with wild stretches, tripling kept profit about the same and took the losing days from 26 to 22 out of 200.
- The same rule cost 8.1 a day in the steady market, so it depends on how the price moves.
- At the tight 0.4 spread widening helped by 2 to 9 a day. At 0.6 it cost up to 4.3 in the steady market and did nothing much in the wild one.

26 against 22 is a small gap, and the bot can't tell a wild stretch from one big bad trade.

## Letting the bot set its own spread (Dec 12, 2026)

The bot keeps a short and a long average of how much its price guess moves, and scales its spread by how jumpy things are right now (between 0.5x and 3x, or 1x and 3x for "widen only"). Tested on 1,000 days. Script: `experiments/adapt.py`.

| Base spread | Market | Plain | Adaptive | Widen only | Triple after a jump > 0.5 |
|---|---|---|---|---|---|
| 0.6 | steady | 45.1 | -5.7 (give or take 0.5) | +0.4 (give or take 0.3) | -3.9 (give or take 0.4) |
| 0.6 | calm and wild | 51.7 | -6.3 (give or take 0.6) | +1.1 (give or take 0.4) | +0.5 (give or take 0.5) |
| 1.0 | steady | 44.8 | -1.6 (give or take 0.6) | -3.2 (give or take 0.3) | -7.2 (give or take 0.4) |
| 1.0 | calm and wild | 44.2 | +4.4 (give or take 0.7) | -1.2 (give or take 0.4) | -0.4 (give or take 0.5) |

(Plain is profit per day, the rest is the change against plain on the same days.)

- It did widen at the right times, 1.33x in wild stretches and 0.82x in calm ones.
- It only paid at the 1.0 spread with wild stretches: +4.4 a day, losing days 104 down to 84.
- At 0.6 it cost about 6 a day, since going narrower than 0.6 just gets you picked off more.
- Over 1,000 days tripling after a jump only took the losing days from 104 to 96.

The settings for these rules were picked before the bug was fixed, and I didn't pick them again.

## The Avellaneda and Stoikov model (Dec 12, 2026)

This is the standard textbook model ("High-frequency trading in a limit order book", 2008). It nudges its prices to sell off what it's holding and sets the spread from a formula. I tuned it on 3,000 practice days and tested it on 1,000 new ones in three markets. The third market has the trader who knows the price show up twice as often when it's wild, since news brings them out. Script: `experiments/avellaneda_stoikov.py`.

| Market | Fixed 0.6 | Fixed 1.0 | Widen only 1.0 | 0.6, sells stock off 3x harder | Avellaneda-Stoikov |
|---|---|---|---|---|---|
| steady | 45.1 (11.5% losing) | 44.8 (8.6%) | 41.6 (9.4%) | 35.1 (7.8%) | 33.0 (14.7%) |
| calm and wild | 51.7 (10.3%) | 44.2 (10.4%) | 43.0 (10.1%) | 42.1 (7.7%) | 40.1 (13.2%) |
| calm and wild, more informed traders when wild | 40.8 (14.3%) | 37.7 (13.5%) | 39.1 (11.3%) | 31.8 (12.4%) | 30.1 (17.2%) |

It lost to plain 0.6 in all three markets, by 12.1, 11.6 and 10.8 a day. I used to say its spread was too tight, but that was wrong. Its spread averages 0.61 to 0.62, about the same as mine. What costs it is how hard it sells off what it's holding. My 0.6 spread selling stock off 3 times harder loses 9 to 10 a day too, though that one has steadier days.

I picked 0.6 and 1.0 back on Dec 10 using days 0 to 199, which are inside these 1,000 days, so they get a small head start, but nowhere near enough to explain a gap this big.

## Making the textbook spread pay for getting picked off (Dec 12, 2026)

The paper has no trader who knows the real price, so I tried two ways to charge for that:
- constant: add a fixed amount to the spread.
- markout: the bot checks each trade 5 or 20 steps later, sees how far the price went against it, and adds a multiple of that average cost to the spread. It learns the cost from its own trades.

I also tried the markout charge on a plain fixed spread. Settings picked on 3,000 practice days, once for best profit for the risk and once for most profit, then tested on the same 1,000 days. Script: `experiments/adverse.py`.

Change in profit per day against plain 0.6 (margin of error in brackets), then how much daily profit swings:

| Rule (settings) | Steady | Calm and wild | More informed traders when wild |
|---|---|---|---|
| plain 0.6 (avg profit, daily swing) | 45.1, 40 | 51.7, 42 | 40.8, 42 |
| textbook (gamma 0.1, tau 100) | -12.1 (0.7), 31 | -11.6 (0.8), 35 | -10.8 (0.9), 33 |
| textbook + constant 0.2 (gamma 1.0) | -5.9 (0.7), 29 | -8.5 (0.9), 33 | -5.6 (0.9), 31 |
| textbook + markout (gamma 1.0, 5 steps, x0.5) | -6.5 (0.7), 29 | -9.3 (0.9), 33 | -6.4 (0.9), 31 |
| textbook + constant 0.1, most profit (gamma 0.2) | +2.5 (0.8), 55 | +1.7 (1.0), 57 | +1.0 (0.9), 51 |
| textbook + markout, most profit (gamma 0.2, 5 steps, x0.5) | +2.9 (0.9), 55 | +0.2 (1.1), 56 | +1.9 (1.0), 50 |
| fixed 0.4 + markout (20 steps, x0.5) | -2.4 (0.4), 39 | -3.0 (0.5), 43 | -2.1 (0.5), 42 |

(The four rows with a charge on the textbook model use tau 10, so they sell stock off more gently than the plain textbook row.)

- Tuned for profit, the textbook model catches up with 0.6 and beats it by a little, but its daily profit swings 18% to 37% more and it has more losing days.
- Tuned for steadiness, both fixes swing less than 0.6 but make 6 to 9 a day less.
- Tuned for steadiness, the fixed amount did a bit better than the learned charge, but you have to pick it yourself. Tuned for profit, neither one wins in every market.
- On a plain 0.4 spread the charge helped a lot (26.4 to 42.7 a day in the steady market), but it still made 2 to 3 a day less than just using 0.6.

## Letting the bot pick the charge itself (Dec 15, 2026)

The bot now keeps testing while it trades (`learn=True` in sim.py). 50 steps charging a bit more, 50 a bit less, then it moves toward whichever made more, between 0 and 2. It goes by profit, so a charge that scares traders off counts against itself. All on top of the plain 0.6 spread. Script: `experiments/learn.py`.

Tuning on 3,000 practice days, calm and wild market:

| Multiple | 0 (plain 0.6) | 0.25 | 0.5 | 0.75 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|
| Profit per day | 52.1 | 53.1 | 50.4 | 43.9 | 35.5 | 23.8 |

Test on days 0 to 999, change in profit per day against plain 0.6 (margin of error in brackets). The overnight bots are 25 bots trading 40 days in a row each.

| Rule | Steady | Calm and wild | More informed traders when wild |
|---|---|---|---|
| plain 0.6 (avg profit) | 45.1 | 51.7 | 40.8 |
| 0.6 + markout x0.25 | +1.8 (0.4) | 0.0 (0.4) | +1.7 (0.4) |
| learns each day from x0.5, step 0.1 | 0.0 (0.6) | -2.9 (0.6) | -1.8 (0.6) |
| keeps it overnight from x0, step 0.1, days 21 to 40 | -2.6 (1.0) | -6.2 (1.0) | -4.6 (1.0) |
| keeps it overnight from x0, step 0.02, days 21 to 40 | +0.2 (0.7) | -2.1 (0.5) | -0.2 (0.6) |
| keeps it overnight from x1.5, step 0.02, days 21 to 40 | -0.9 (0.9) | -5.5 (0.9) | -4.9 (1.0) |

- The tests point the right way. By day 40 the bots with a small step were charging 0.13 to 0.35 times the measured cost, near the 0.25 that did best in tuning.
- One day isn't enough. A day only fits 19 tests, so a bot that starts fresh each day ends about where it started, and it made up to 2.9 a day less than plain 0.6.
- Bots that started at 1.5 took all 40 days to get down near the ones that started at 0.
- A big step (0.1) swings around too much and cost 2.6 to 6.2 a day.
- The prize is small anyway. A charge of 0.25 was worth +1.8, 0.0 and +1.7 a day on the test days, and no version of the learner earned that much.

How far can 150 days be trusted? I compared 0.25 with plain 0.6 on nine blocks of 150 days (`experiments/seed_blocks.py`) and the gain went anywhere from -1.9 to +2.0. So 150 days can't tell two settings apart if they're closer than about 2.5 a day. Before the bug was fixed the same check went from -8.0 to +6.1, and most of that was just different days. Since Dec 23 the tuning uses 3,000 days.

Each test checks a trade against the bot's own guess 20 steps later, which undersells what the trades really cost. The block length and step sizes were picked by feel, not tuned.

## Does the charge push itself up? (Dec 23, 2026)

The charge widens the spread. A wider spread turns away random traders, so more of the trades left are with the one who knows the real price. That could raise the loss per trade and push the charge up again. To check, each day was run with and without the charge (3,000 days, 0.6 spread). Script: `experiments/feedback.py`.

Loss per trade / spread the bot ended up quoting / profit per day:

| share of the loss charged | steady | calm and wild | wild brings informed |
|---|---|---|---|
| none | 0.19 / 0.60 / 44 | 0.16 / 0.60 / 52 | 0.19 / 0.60 / 41 |
| 0.25 | 0.22 / 0.71 / 46 | 0.19 / 0.69 / 53 | 0.23 / 0.72 / 43 |
| 0.5 | 0.26 / 0.86 / 45 | 0.23 / 0.83 / 50 | 0.30 / 0.90 / 41 |
| 1.0 | 0.41 / 1.43 / 31 | 0.37 / 1.34 / 36 | 0.48 / 1.57 / 27 |
| 1.5 | 0.52 / 2.15 / 17 | 0.47 / 2.00 / 24 | 0.58 / 2.33 / 17 |

- It does. Charging the full loss more than doubled the loss per trade, and the spread went far past what the plain loss would give.
- Up to the full loss it climbs early in the day and then levels off. At 1.5 times it was still creeping up after four days' worth of steps.
- A small charge of 0.25 barely feeds on itself and is still the best or about tied.

## Letting the bot tune the spread too (Dec 23, 2026)

Same test as the charge: a bit wider for 50 steps, a bit tighter for 50, move toward whichever made more. When it tunes both, they take turns. 25 bots ran 200 days in a row each. Script: `experiments/learn_spread.py`.

First, the best fixed spread (profit per day, 3,000 days):

| spread | steady | calm and wild | wild brings informed |
|---|---|---|---|
| 0.3 | 5 | 21 | 3 |
| 0.4 | 25 | 38 | 22 |
| 0.5 | 37 | 48 | 34 |
| 0.6 | 44 | 52 | 40 |
| 0.7 | 47 | 53 | 42 |
| 0.8 | 47 | 51 | 42 |
| 1.0 | 43 | 45 | 38 |
| 1.2 | 37 | 37 | 31 |

Then the learners. Small steps only. Spread at day 200, with profit per day against a fixed 0.6 over days 101 to 200:

| tunes | steady | calm and wild | wild brings informed |
|---|---|---|---|
| spread, from 0.3 | 0.79 (-1.5) | 0.68 (-3.7) | 0.67 (-3.1) |
| spread, from 1.0 | 0.80 (-1.8) | 0.67 (-4.0) | 0.67 (-3.6) |
| spread and charge, from 0.3 | 0.50 (-7.9) | 0.49 (-9.3) | 0.46 (-7.5) |
| spread and charge, from 1.0 | 0.50 (-8.3) | 0.48 (-9.0) | 0.47 (-7.3) |

- The best fixed spread is 0.7, not the 0.6 I'd been using, but 0.6 to 0.8 are all within about 3 a day.
- With small steps it gets into that range from either side. Bots still end up apart from each other, because they never stop testing.
- All of them made less than just leaving it at 0.6. With steps 2.5 times bigger they wandered more and lost about 8 to 11 a day.
- Tuning both is worst. The spread drops to about 0.5 and the charge makes up for it, and testing two things costs more.

## A second market maker (Dec 26, 2026)

Two or more bots now quote around the same price guess in the same market. A random trader takes the best price on offer, and the informed trader takes the price that's most wrong. All bots skew at 0.05. With one bot it matches the old simulation exactly. Script: `experiments/rival.py`.

For each rival spread I found the spread that earned the most on 1,000 tuning days, then checked it on 1,000 new ones. Steady market, profit per day on the new days:

| rival quotes | if I copy them | my best answer | what it earns |
|---|---|---|---|
| 0.3 | 0.9 | 1.0 | 1.2 |
| 0.4 | 10.7 | 0.35 | 19.4 |
| 0.6 | 21.2 | 0.5 | 37.1 |
| 0.75 | 22.8 | 0.6 | 44.7 |
| 1.0 | 21.6 | 0.75 | 47.1 |

If two bots take turns giving their best answer, starting at 0.7, this is what they quote:

| market | spreads, one move at a time |
|---|---|
| steady | 0.7, 0.6, 0.5, 0.45, 0.4, 0.35, 0.3, 1.0, 0.75, 0.6 |
| calm and wild | 0.7, 0.55, 0.45, 0.4, 0.35, 0.3, 0.25, 1.2, 0.7 |
| wild brings informed | 0.7, 0.6, 0.5, 0.45, 0.4, 0.35, 0.3, 1.2, 0.75, 0.6 |
| steady, informed takes every wrong price | 0.7, 0.55, 0.45, 0.4, 0.35, 1.2, 0.75, 0.6, 0.45 |

Then the learners, with the same wider and tighter test as above, started at 0.3 and at 1.2. 25 runs of 200 days each. Spread and profit per bot per day over days 101 to 200, averaged over the two starts:

| bots in the market | steady | calm and wild | wild brings informed |
|---|---|---|---|
| 1 | 0.72 (40) | 0.64 (47) | 0.66 (37) |
| 2 | 0.40 (2.5) | 0.33 (2.9) | 0.35 (-4.2) |
| 3 | 0.45 (-1.7) | 0.32 (-3.8) | 0.35 (-8.0) |
| 4 | 0.55 (-1.8) | 0.39 (-4.0) | 0.41 (-7.5) |

- No spread on the grid is the best answer to itself, in any of the 4 markets, so there's nowhere for two bots to settle.
- On the new days the best answer beat copying at every rival spread from 0.35 up, in all 4. Below that the gap is often within noise, because neither choice earns much.
- A bot at 1.0 next to one at 0.3 gets about 10 trades a day, against 762 for the tight one. All of those came when the tight bot was holding 7 or more units and had skewed its price past the wide one.
- The learners don't hold their spreads up together. Two bots that both start at 1.2 are down to about 0.40 by day 40.
- From the formula (not measured here), a step has a random trade 12% of the time at a 0.7 spread and 22% at 0.4, so random traders get a better deal when the bots fight.

Caveats: the grid stops at 1.2, so the jumps to 1.2 might go further with more choices. The learners judge each trade by their own price guess 20 steps later, which misses some of what the informed trader takes, and they pay for never stopping their tests. It's a toy market, and I picked the settings by feel.
