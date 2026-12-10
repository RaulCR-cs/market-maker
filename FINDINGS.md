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
1. Leaning your quotes against your inventory (skew) cut risk about 5x (std 202 to 43). Without it, one bad run lost over 1,000.
2. Too tight a spread loses: the informed trader picks you off and you don't earn enough from everyone else.
3. Too wide also loses: traders stop showing up.
4. The sweet spot here was a spread of 0.6 to 1.0.

Caveat: these are toy numbers from a made-up market. The lesson (the trade-off) is real; the exact values aren't.

Chart: `out/strategies.png`. Post idea (week 8): "Tight spreads felt smart. They lost money 43% of the time."

## Widening the spread after a big move (Dec 11, 2026)

Idea: when our price estimate jumps a lot in one step (usually because the informed trader just hit us), double or triple the spread for the next 20 steps. Same 200 days, skew 0.05. Script: `widen_experiment.py`, chart: `out/widen.png`.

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

What it shows: widening after a move only helped when the base spread was already too tight. It patches a bad setting; it doesn't beat picking the right spread. The plain 0.6 spread (49.0) still beat every widening variant. Widening also scares off the noise traders who pay you.

Caveat: in this sim the price never has calm and wild periods, it moves the same amount every step. Widening should matter more in a market with real volatility bursts. That's the next test.
