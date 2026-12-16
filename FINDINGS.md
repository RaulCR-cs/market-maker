# Findings (run on Dec 10, 2026)

Setup: 200 simulated days per strategy, 2,000 steps each. Fake traders show up less when the spread is wide, and one trader who knows the real price picks off any quote that's wrong.

| Spread | Inventory skew | Avg profit | Risk (std) | Profit / risk | Losing days | Avg max inventory |
|---|---|---|---|---|---|---|
| 0.2 | no | -13.2 | 201.9 | -0.07 | 43.0% | 40.7 |
| 0.2 | yes | -21.0 | 42.9 | -0.49 | 68.0% | 13.9 |
| 0.4 | yes | 28.3 | 40.5 | 0.70 | 20.0% | 12.7 |
| 0.6 | yes | 49.0 | 37.8 | 1.30 | 9.0% | 11.6 |
| 1.0 | yes | 45.5 | 33.6 | 1.35 | 7.0% | 9.6 |
| 1.5 | yes | 28.0 | 28.2 | 0.99 | 13.5% | 7.0 |

1. Nudging both prices to sell off what the bot's holding cut the risk about 5 times (the daily swing went from 202 to 43). Without it one bad day lost over 1,000.
2. Too tight loses, because the trader who knows the price picks you off and everyone else doesn't pay enough to cover it.
3. Too wide also loses, traders stop turning up.
4. The sweet spot was a spread of 0.6 to 1.0.

These are toy numbers from a made-up market. The trade-off is real, the exact values aren't.

## Widening the spread after a big move (Dec 11, 2026)

When the bot's price guess jumps a lot in one step (usually because it just got picked off), double or triple the spread for 20 steps. Same 200 days. Script: `experiments/widen.py`.

| Base spread | Plain: avg profit (profit/risk) | Best widening variant | Its avg profit (profit/risk) |
|---|---|---|---|
| 0.4 | 28.3 (0.70) | x2 after a jump > 0.3 | 34.8 (0.85) |
| 0.6 | 49.0 (1.30) | x2 after a jump > 0.5 | 48.7 (1.23) |
| 1.0 | 45.5 (1.35) | x2 after a jump > 0.5 | 44.0 (1.43) |

It only helped when the spread was already too tight (+6.6 a day at 0.4). At 0.6 and 1.0 it made no difference, and widening too often or tripling made things worse. Plain 0.6 still beat every version of it.

## Calm and wild stretches (Dec 11, 2026)

The price now switches between calm stretches (step 0.1) and wild ones (0.4), wild about 20% of the day. Same average risk as the steady market. Script: `experiments/bursts.py`.

| Base spread | Market | Plain: avg profit (profit/risk), losing days | Triple after a jump > 0.5 | Same-day difference (se) |
|---|---|---|---|---|
| 0.4 | steady | 28.3 (0.70), 20.0% | 30.3 (0.70), 23.0% | +2.0 (2.1) |
| 0.4 | calm and wild | 37.1 (0.85), 15.5% | 42.5 (1.12), 13.5% | +5.4 (2.8) |
| 0.6 | steady | 49.0 (1.30), 9.0% | 44.7 (1.16), 10.5% | -4.3 (2.0) |
| 0.6 | calm and wild | 54.1 (1.17), 10.0% | 50.6 (1.12), 10.5% | -3.5 (3.7) |
| 1.0 | steady | 45.5 (1.35), 7.0% | 40.5 (1.27), 10.0% | -5.0 (1.8) |
| 1.0 | calm and wild | 48.8 (1.40), 11.0% | 48.4 (1.64), 5.5% | -0.4 (2.4) |

- At the 1.0 spread with wild stretches, tripling kept profit the same and cut the losing days from 22 to 11 out of 200. Best score in either market.
- The same rule cost 5.0 a day in the steady market, so it depends on how the price moves.
- At the tight 0.4 spread widening helped by about 5 to 8 a day. At 0.6 it cost a little.

22 vs 11 is a small count though, and the bot can't tell a wild stretch from one big bad trade.

## Letting the bot set its own spread (Dec 12, 2026)

The bot keeps a short and a long average of how much its price guess moves, and scales its spread by how jumpy things are right now (between 0.5x and 3x, or 1x and 3x for "widen only"). Picked on simulated days 5000 to 5149, tested on 1,000 new days. Script: `experiments/adapt.py`.

| Base spread | Market | Plain | Adaptive | Widen only | Triple after a jump > 0.5 |
|---|---|---|---|---|---|
| 0.6 | steady | 46.3 | -5.0 (se 1.2) | +0.2 (se 0.8) | -5.1 (se 0.9) |
| 0.6 | calm and wild | 52.3 | -6.5 (se 1.6) | +0.1 (se 1.3) | -0.4 (se 1.4) |
| 1.0 | steady | 45.4 | -1.2 (se 1.2) | -3.1 (se 0.8) | -8.2 (se 0.9) |
| 1.0 | calm and wild | 44.7 | +4.8 (se 1.5) | -1.2 (se 1.1) | -1.0 (se 1.1) |

(Plain is profit per day, the rest is the change against plain on the same days.)

- It did widen at the right times, 1.33x in wild stretches and 0.82x in calm ones.
- It only paid at the 1.0 spread with wild stretches: +4.8 a day, losing days 116 down to 88.
- At 0.6 it cost 5 to 6.5 a day, since going narrower than 0.6 just gets you picked off more.
- Over 1,000 days the earlier 22 to 11 losing days result shrank to 116 to 93.

## The Avellaneda and Stoikov model (Dec 12, 2026)

This is the standard textbook model ("High-frequency trading in a limit order book", 2008). It nudges its prices to sell off what it's holding and sets the spread from a formula. I tuned it on days 5000 to 5149 and tested on 1,000 days in three markets. The third market has the trader who knows the price show up twice as often when it's wild, since news brings them out. Script: `experiments/avellaneda_stoikov.py`.

| Market | Fixed 0.6 | Fixed 1.0 | Widen only 1.0 | Avellaneda-Stoikov |
|---|---|---|---|---|
| steady | 46.3 (12.0% losing) | 45.4 (10.1%) | 42.3 (10.8%) | 39.1 (15.7%) |
| calm and wild | 52.3 (9.6%) | 44.7 (11.6%) | 43.5 (11.4%) | 44.0 (14.5%) |
| calm and wild, more informed traders when wild | 41.8 (13.5%) | 37.8 (13.5%) | 39.6 (12.2%) | 31.0 (19.7%) |

It lost to plain 0.6 in all three markets, by 7.2, 8.3 and 10.7 a day. The paper has no trader who knows the real price, so its spread only covers the risk of holding stock and comes out too tight. It did worst in the market with the most of those traders.

I picked 0.6 and 1.0 back on Dec 10 using days 0 to 199, which are inside these 1,000 days, so they get a small head start, but nowhere near enough to explain a gap this big.

## Making the textbook spread pay for getting picked off (Dec 12, 2026)

Two fixes:
- constant: add a fixed amount to the spread.
- markout: the bot checks each trade 5 or 20 steps later, sees how far the price went against it, and adds a multiple of that average cost to the spread. It learns the cost from its own trades.

I also tried the markout charge on a plain fixed spread. Settings picked on days 5000 to 5149, once for best profit for the risk and once for most profit, then tested on the same 1,000 days. Script: `experiments/adverse.py`.

Change in profit per day against plain 0.6 (margin of error in brackets), then how much daily profit swings:

| Rule (settings) | Steady | Calm and wild | More informed traders when wild |
|---|---|---|---|
| plain 0.6 (avg profit, std) | 46.3, 39 | 52.3, 42 | 41.8, 42 |
| textbook (gamma 0.5) | -7.2 (1.1), 41 | -8.3 (1.4), 43 | -10.7 (1.4), 40 |
| textbook + constant 0.2 (gamma 1.0) | -5.0 (1.2), 28 | -10.3 (1.5), 34 | -8.0 (1.5), 32 |
| textbook + markout (gamma 1.0, 5 steps, x0.5) | -5.1 (1.1), 28 | -9.4 (1.4), 32 | -7.0 (1.4), 30 |
| textbook + constant 0.2, most profit (gamma 0.2) | +2.9 (1.7), 57 | -2.2 (2.0), 59 | -0.5 (1.8), 51 |
| textbook + markout, most profit (gamma 0.2, 20 steps, x0.5) | +2.4 (1.7), 57 | -2.0 (1.9), 59 | -1.0 (1.8), 51 |
| fixed 0.4 + markout (20 steps, x0.25) | -10.5 (1.2), 42 | -7.3 (1.5), 42 | -9.5 (1.5), 43 |

- Tuned for profit, the textbook model catches up with 0.6, but its daily profit swings 23% to 46% more and it has more losing days.
- Tuned for steadiness, both fixes are the steadiest thing I've tested (77 and 79 losing days out of 1,000 in the steady market), but they make 5 to 10 a day less.
- The learned charge did as well as the best fixed amount, and you don't have to pick the amount.
- On a plain fixed spread the charge made everything worse. Widening scares off the normal traders, so more of your trades are bad ones, the measured cost goes up and the spread widens again.
- The most profitable setting made 13 a day more than 0.6 on the tuning days and -2.0 on the test days, so it only looked good on the days it was tuned on.

## Letting the bot pick the charge itself (Dec 15, 2026)

The bot now keeps testing while it trades (`learn=True` in sim.py). 50 steps charging a bit more, 50 a bit less, then it moves toward whichever made more, between 0 and 2. It goes by profit, so a charge that scares traders off counts against itself. All on top of the plain 0.6 spread. Script: `experiments/learn.py`.

Tuning, days 5000 to 5149, calm and wild market:

| Multiple | 0 (plain 0.6) | 0.25 | 0.5 | 0.75 | 1.0 | 1.5 |
|---|---|---|---|---|---|---|
| Profit per day | 51.9 | 58.0 | 54.6 | 44.4 | 31.8 | 23.8 |

Test on days 0 to 999, change in profit per day against plain 0.6 (margin of error in brackets). The overnight bots are 25 bots trading 40 days in a row each.

| Rule | Steady | Calm and wild | More informed traders when wild |
|---|---|---|---|
| plain 0.6 (avg profit) | 46.3 | 52.3 | 41.8 |
| 0.6 + markout x0.25 | +0.9 (1.2) | -0.8 (1.4) | +1.4 (1.5) |
| learns each day from x0.5, step 0.1 | -1.0 (1.3) | -5.1 (1.5) | -5.2 (1.6) |
| keeps it overnight from x0, step 0.1, days 21 to 40 | -4.9 (1.9) | -11.2 (2.3) | -4.7 (2.1) |
| keeps it overnight from x0, step 0.02, days 21 to 40 | -1.4 (1.5) | +0.3 (1.9) | -0.7 (1.9) |
| keeps it overnight from x1.5, step 0.02, days 21 to 40 | -3.6 (1.9) | -2.4 (2.0) | -2.9 (2.1) |

- The tests point the right way. The charge settles a bit below 0.5 times the measured cost, near where profit peaked in tuning.
- One day isn't enough. A day only fits 19 tests, so a bot that starts fresh each day ends about where it started, and the testing itself costs 1.0 to 5.2 a day.
- Keeping it overnight with a small step, bots got close from both sides (1.5 down to about 0.3, 0 up to about 0.2) in about 30 days.
- A big step (0.1) swings around too much and cost 4.7 to 11.2 a day.
- Going by profit stopped the charge feeding on itself.
- The prize is small anyway. A charge of 0.25 was worth +0.9, -0.8 and +1.4 a day on the test days, all noise.

Why tuning keeps lying: 0.25 made +6.1 a day over 0.6 on the tuning days, then nothing in testing. I reran that on nine blocks of 150 days (`experiments/seed_blocks.py`) and the gain went anywhere from -8.0 to +6.1. The tuning block was the luckiest one. So 150 days can't tell two settings apart unless they're about 7 a day different, and future tuning needs more days.

Each test checks a trade against the bot's own guess 20 steps later, which undersells what the trades really cost. The block length and step sizes were picked by feel, not tuned.
