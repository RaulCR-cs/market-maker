# Mini market maker

![Banner](assets/banner.png)

Side note: I made the banner above in Blender, from this project's own numbers. No AI images.

A small simulation of what market makers like Optiver and IMC do: quote a buy price and a sell price, earn the spread, and avoid getting stuck holding too much.

```
pip install -r requirements.txt
python sim.py
```

That writes `out/pnl.png`: profit and inventory for 3 strategies.

- `python experiment.py` runs 6 strategies over 200 simulated days each (`out/strategies.png`).
- `python widen_experiment.py` tests widening the spread after a big price move (`out/widen.png`).
- `python burst_experiment.py` reruns that test with calm and wild stretches in the price.
- `python chart_market_maker.py` redraws the two charts below from the saved results (needs Playwright).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/strategies-dark.png">
  <img alt="Profit after each of 200 simulated days for six spread settings" src="docs/strategies.png" width="600">
</picture>

Over 200 simulated days, a tight 0.2 spread with skew lost money on 68% of days. A 0.6 spread with inventory skew lost on only 9%, with an average profit of 49.0. Leaning quotes against inventory cut risk about 5x. Full numbers are in FINDINGS.md.

Widening the spread for 20 steps after a big price jump, same 200 days:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/widen-dark.png">
  <img alt="Profit divided by risk for each base spread, with and without widening after a big move" src="docs/widen.png" width="600">
</picture>

With calm and wild stretches added to the price, tripling the spread after a jump kept profit at the 1.0 spread about the same and cut the losing days from 22 to 11 out of 200:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/bursts-dark.png">
  <img alt="Profit divided by risk before and after widening, in a steady market and one with calm and wild stretches" src="docs/bursts.png" width="600">
</picture>

## Next steps
- [x] Add a strategy that widens the spread after a big move. It only helps when the spread is too tight (see FINDINGS.md).
- [x] Run 200 seeds and compare average profit and risk (see FINDINGS.md)
- [x] Add calm and wild periods to the price and re-test widening. With wild stretches, tripling the spread after a jump halved the losing days at the 1.0 spread (see FINDINGS.md).
- [ ] Let the bot measure recent volatility itself and set its spread from it, instead of only reacting to single jumps
- [ ] Make the informed trader faster during wild stretches and see if widening still pays
