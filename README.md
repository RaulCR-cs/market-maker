# Mini market maker

A small simulation of what market makers like Optiver and IMC do: quote a buy price and a sell price, earn the spread, and avoid getting stuck holding too much.

```
pip install -r requirements.txt
python sim.py
```

That writes `out/pnl.png`: profit and inventory for 3 strategies.

- `python experiment.py` runs 6 strategies over 200 simulated days each (`out/strategies.png`).
- `python widen_experiment.py` tests widening the spread after a big price move (`out/widen.png`).

![Profit across 200 simulated days for each spread](docs/strategies.png)

Over 200 simulated days, a tight 0.2 spread with skew lost money on 68% of days. A 0.6 spread with inventory skew lost on only 9%, with an average profit of 49.0. Leaning quotes against inventory cut risk about 5x. Full numbers are in FINDINGS.md.

## Next steps
- [x] Add a strategy that widens the spread after a big move. It only helps when the spread is too tight (see FINDINGS.md).
- [x] Run 200 seeds and compare average profit and risk (see FINDINGS.md)
- [ ] Add calm and wild periods to the price (volatility bursts) and re-test widening
