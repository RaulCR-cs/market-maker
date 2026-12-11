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

Chart: `docs/strategies.png`.

## Widening the spread after a big move (Dec 11, 2026)

Idea: when our price estimate jumps a lot in one step (usually because the informed trader just hit us), double or triple the spread for the next 20 steps. Same 200 days, skew 0.05. Script: `widen_experiment.py`, chart: `docs/widen.png`.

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

The price now switches between calm stretches (step size 0.1) and wild ones (0.4). A wild stretch starts with chance 1/200 each step and ends with chance 1/50, so it lasts about 50 steps and covers 20% of the day. The average variance per step matches the steady market (0.0401 vs 0.04 over 400,000 steps), so the two markets are equally risky on average. Script: `burst_experiment.py`, chart: `docs/bursts.png`. Same 200 days and skew 0.05, and each widening run is compared with the plain run on the same seed.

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

