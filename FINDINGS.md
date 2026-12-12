# Findings (run on Dec 10, 2026)

Setup: 200 simulated days per strategy, 2,000 steps each. Fake traders show up less often when the spread is wide. An informed trader picks off quotes that are wrong.

| Spread | Inventory skew | Avg profit | Risk (std) | Profit / risk | Losing days | Avg max inventory |
|---|---|---|---|---|---|---|
| 0.2 | no | -13.2 | 201.9 | -0.07 | 43.0% | 40.7 |
| 0.2 | yes | -21.0 | 42.9 | -0.49 | 68.0% | 13.9 |
| 0.4 | yes | 28.3 | 40.5 | 0.70 | 20.0% | 12.7 |
| 0.6 | yes | 49.0 | 37.8 | 1.30 | 9.0% | 11.6 |
| 1.0 | yes | 45.5 | 33.6 | 1.35 | 7.0% | 9.6 |
| 1.5 | yes | 28.0 | 28.2 | 0.99 | 13.5% | 7.0 |

What it shows:
1. Leaning quotes against inventory (skew) cut risk about 5x (std 202 to 43). Without it, one bad run lost over 1,000.
2. Too tight a spread loses. The informed trader picks off the quotes, and trades with everyone else don't earn enough to cover it.
3. Too wide also loses: traders stop showing up.
4. The sweet spot here was a spread of 0.6 to 1.0.

Caveat: these are toy numbers from a made-up market. The lesson (the trade-off) is real; the exact values aren't.

Chart: `assets/strategies.png`.

## Widening the spread after a big move (Dec 11, 2026)

Idea: when our price estimate jumps a lot in one step (usually because the informed trader just hit us), double or triple the spread for the next 20 steps. Same 200 days, skew 0.05. Script: `experiments/widen.py`, chart: `assets/widen.png`.

| Base spread | Plain: avg profit (profit/risk) | Best widening variant | Its avg profit (profit/risk) |
|---|---|---|---|
| 0.4 | 28.3 (0.70) | x2 after a jump > 0.3 | 34.8 (0.85) |
| 0.6 | 49.0 (1.30) | x2 after a jump > 0.5 | 48.7 (1.23) |
| 1.0 | 45.5 (1.35) | x2 after a jump > 0.5 | 44.0 (1.43) |

Same-day comparison (each widening run vs the plain run on the same seed):
- 0.4, x2 after > 0.3: +6.6 profit per day, standard error 3.0. Probably real, but small.
- 0.6, x2 after > 0.5: -0.3 (se 1.8). No difference.
- 1.0, x2 after > 0.5: -1.5 (se 1.8). No difference. Risk dropped a little (std 33.6 to 30.9).
- Triggering too often (jump > 0.3 fires about 63 times a day) or widening x3 made the good spreads worse: 1.0 x3 after > 0.3 fell to 25.3 profit and 19.5% losing days.

What it shows: widening after a move only helped when the base spread was already too tight. It patches a bad setting. The plain 0.6 spread (49.0) still beat every widening variant, and widening also scares off the noise traders who pay the spread.

Caveat: in this sim the price never has calm and wild periods. It moves the same amount every step, and widening should matter more in a market with real volatility bursts, so that's the next test.

## Calm and wild stretches (Dec 11, 2026)

The price now switches between calm stretches (step size 0.1) and wild ones (0.4). A wild stretch starts with chance 1/200 each step and ends with chance 1/50, so it lasts about 50 steps and covers 20% of the day. The average variance per step matches the steady market (0.0401 vs 0.04 over 400,000 steps), so the two markets are equally risky on average. Script: `experiments/bursts.py`, chart: `assets/bursts.png`. Same 200 days and skew 0.05, and each widening run is compared with the plain run on the same seed.

| Base spread | Market | Plain: avg profit (profit/risk), losing days | Triple after a jump > 0.5 | Same-day difference (se) |
|---|---|---|---|---|
| 0.4 | steady | 28.3 (0.70), 20.0% | 30.3 (0.70), 23.0% | +2.0 (2.1) |
| 0.4 | calm and wild | 37.1 (0.85), 15.5% | 42.5 (1.12), 13.5% | +5.4 (2.8) |
| 0.6 | steady | 49.0 (1.30), 9.0% | 44.7 (1.16), 10.5% | -4.3 (2.0) |
| 0.6 | calm and wild | 54.1 (1.17), 10.0% | 50.6 (1.12), 10.5% | -3.5 (3.7) |
| 1.0 | steady | 45.5 (1.35), 7.0% | 40.5 (1.27), 10.0% | -5.0 (1.8) |
| 1.0 | calm and wild | 48.8 (1.40), 11.0% | 48.4 (1.64), 5.5% | -0.4 (2.4) |

What it shows:
1. At the 1.0 spread with wild stretches, tripling kept profit about the same (-0.4 a day, se 2.4) and cut risk: std went from 34.8 to 29.6 and losing days from 22 to 11 out of 200. Its profit/risk of 1.64 is the best score in either market.
2. The same rule cost 5.0 a day at the 1.0 spread in the steady market, so whether widening pays depends on how the price moves.
3. At the tight 0.4 spread every widening rule helped by about 5 to 8 a day (x2 after > 0.3: +8.4, se 3.5).
4. At 0.6 widening cost a little in both markets, within noise.

Caveat: 22 vs 11 losing days is a small count, so the risk drop needs a bigger run to confirm. The bot also can't tell a wild stretch from one big informed trade, since all it sees is its own estimate jumping.


## Letting the bot measure volatility itself (Dec 12, 2026)

Single jumps are a noisy signal, so the bot now keeps two running averages of how much its own price estimate moves: a fast one (about 14 steps of memory) and a slow one (about 350 steps). It multiplies its spread by the square root of fast over slow, kept between 0.5x and 3x ("adaptive"), or between 1x and 3x ("widen only"). The settings were picked on seeds 5000 to 5149, then tested on 1,000 new days (seeds 0 to 999), each compared with the plain spread on the same seed. Script: `experiments/adapt.py`.

| Base spread | Market | Plain | Adaptive | Widen only | Triple after a jump > 0.5 |
|---|---|---|---|---|---|
| 0.6 | steady | 46.3 | -5.0 (se 1.2) | +0.2 (se 0.8) | -5.1 (se 0.9) |
| 0.6 | calm and wild | 52.3 | -6.5 (se 1.6) | +0.1 (se 1.3) | -0.4 (se 1.4) |
| 1.0 | steady | 45.4 | -1.2 (se 1.2) | -3.1 (se 0.8) | -8.2 (se 0.9) |
| 1.0 | calm and wild | 44.7 | +4.8 (se 1.5) | -1.2 (se 1.1) | -1.0 (se 1.1) |

(Plain is average profit per day; the other columns are the change against plain on the same days.)

What it shows:
1. The adaptive rule did widen at the right times: in the calm and wild market it quoted 1.33x its base spread during wild stretches and 0.82x during calm ones.
2. It only paid at the 1.0 spread with wild stretches: +4.8 a day (se 1.5), and losing days fell from 116 to 88 out of 1,000. That base spread is a little too wide for calm stretches, so narrowing there wins back noise traders.
3. At 0.6 it cost 5 to 6.5 a day. Narrowing below 0.6 lets the informed trader pick off more quotes.
4. With 1,000 days the earlier result for tripling after a jump at 1.0 (losing days 22 to 11 out of 200) shrinks to 116 to 93 out of 1,000. Still fewer losing days, just not half as many.

## The Avellaneda and Stoikov model (Dec 12, 2026)

Avellaneda and Stoikov (2008), "High-frequency trading in a limit order book", is the standard model for this problem. The bot leans its mid against inventory by gamma x variance x horizon and quotes a spread of gamma x variance x horizon + (2 / gamma) ln(1 + gamma / k). Here k = 4 comes straight from the sim (noise traders arrive at a rate of exp(-4 x distance from the mid) per side), the variance is the bot's own running estimate, and the horizon is a fixed window instead of a countdown to the close. Gamma and the window were picked on seeds 5000 to 5149 (best: gamma 0.5, window 10 steps), then tested on 1,000 new days in three markets. Script: `experiments/avellaneda_stoikov.py`, chart: `assets/as.png`.

The third market adds something the earlier tests didn't have: the informed trader shows up twice as often (0.30 a step instead of 0.15) during wild stretches, since news brings informed traders out.

| Market | Fixed 0.6 | Fixed 1.0 | Widen only 1.0 | Avellaneda-Stoikov |
|---|---|---|---|---|
| steady | 46.3 (12.0% losing) | 45.4 (10.1%) | 42.3 (10.8%) | 39.1 (15.7%) |
| calm and wild | 52.3 (9.6%) | 44.7 (11.6%) | 43.5 (11.4%) | 44.0 (14.5%) |
| calm and wild, more informed traders when wild | 41.8 (13.5%) | 37.8 (13.5%) | 39.6 (12.2%) | 31.0 (19.7%) |

What it shows:
1. The textbook model lost to the plain 0.6 spread in all three markets, by 7.2, 8.3 and 10.7 a day (se 1.1 to 1.4).
2. The paper's model has no informed trader, so its spread only pays for the risk of holding inventory. In this sim the informed trader is the bigger cost, and the formula quotes too tight. It does worst in the market with the most informed trading.
3. When informed traders come out with the volatility, every rule earns less and the wider rules close the gap on 0.6. Fixed 1.0 went from 7.6 a day behind to 4.0, and widen only 1.0 from 8.8 behind to 2.2 (se 1.7). Widen only also had the fewest losing days there, 122 of 1,000.

Caveat: I picked the 0.6 and 1.0 spreads on Dec 10 by looking at seeds 0 to 199, and those days are inside the 1,000 used here, which gives them a small head start. The gap to the textbook model is much bigger than that would explain.

## Charging the textbook spread for the informed trader (Dec 12, 2026)

The textbook model lost because its spread only pays for holding inventory. I tried two ways to make it pay for the informed trader too:
- constant: add a fixed amount to the spread.
- markout: the bot checks each of its fills 5 or 20 steps later and measures how far its price estimate moved against it (down after it bought, up after it sold). It keeps a running average of that cost per fill and adds a multiple of twice that average to the spread. Nobody tells it how many informed traders there are. It learns the cost from its own trades.

I also put the markout charge on top of a plain fixed spread. Every setting was picked on seeds 5000 to 5149 in the calm and wild market, once by best profit / risk (how the textbook model was tuned last time) and once by most profit, then tested on the same 1,000 days in the three markets. Script: `experiments/adverse.py`, results: `results/adverse.json`, chart: `assets/adverse.png`.

Change in profit per day against the plain 0.6 spread on the same days (se in brackets), with the std of daily profit after it:

| Rule (settings) | Steady | Calm and wild | More informed traders when wild |
|---|---|---|---|
| plain 0.6 (avg profit, std) | 46.3, 39 | 52.3, 42 | 41.8, 42 |
| textbook (gamma 0.5) | -7.2 (1.1), 41 | -8.3 (1.4), 43 | -10.7 (1.4), 40 |
| textbook + constant 0.2 (gamma 1.0) | -5.0 (1.2), 28 | -10.3 (1.5), 34 | -8.0 (1.5), 32 |
| textbook + markout (gamma 1.0, 5 steps, x0.5) | -5.1 (1.1), 28 | -9.4 (1.4), 32 | -7.0 (1.4), 30 |
| textbook + constant 0.2, most profit (gamma 0.2) | +2.9 (1.7), 57 | -2.2 (2.0), 59 | -0.5 (1.8), 51 |
| textbook + markout, most profit (gamma 0.2, 20 steps, x0.5) | +2.4 (1.7), 57 | -2.0 (1.9), 59 | -1.0 (1.8), 51 |
| fixed 0.4 + markout (20 steps, x0.25) | -10.5 (1.2), 42 | -7.3 (1.5), 42 | -9.5 (1.5), 43 |

What it shows:
1. Tuned for profit, the textbook model catches up. Both versions land within two standard errors of the plain 0.6 spread in all three markets, from +2.9 a day (se 1.7) in the steady one to -2.2 (se 2.0) in the calm and wild one. The catch is risk: daily profit swings 23% to 46% more (std 57 against 39 in the steady market), and losing days go up (161 and 152 against 120 out of 1,000 in the steady market).
2. Tuned for profit / risk, both fixes give the steadiest rule I've tested. In the steady market std fell to 28 and losing days to 77 out of 1,000 for markout and 79 for the constant, against 101 for the 1.0 spread, the fewest of any rule on these 1,000 days. They still earn 5 to 10 a day less than 0.6.
3. The learned markout charge did as well as the best hand-picked constant, never clearly better. Its edge is that it doesn't need the constant. With the steadier settings (seeds 0 to 99), it measured a cost per fill of 0.248 in calm stretches and 0.294 in wild ones when informed traders came out with the volatility, against 0.189 and 0.215 when they didn't.
4. On a plain fixed spread the markout charge made things worse in every market (-7.3 to -10.5 a day). Widening loses noise traders, so more of the fills left come from the informed trader, the measured cost goes up and the spread widens again. In a quick check on seeds 5000 to 5059 with a 0.6 base, charging the full cost (x1) pushed the measured cost per fill at the end of the day from 0.18 to 0.56, and profit fell from 40.0 to 29.9.
5. Overfitting is real here. The most profitable textbook + markout setting made 64.9 a day on the tuning days, 13 more than plain 0.6 on those days (51.9), and only -2.0 on the test days in the same market.

Caveat: the bot measures the cost with its own estimate, which only catches up with the true price slowly, so the charge understates how much a fill really cost. That may be why it needed a multiple below 1 (x0.5) to work well. Each fix was tuned in the calm and wild market only.
