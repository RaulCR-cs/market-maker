# Mini market maker

A tiny simulation of what market makers (Optiver, IMC) do: quote a buy and sell price, earn the spread, avoid getting stuck holding too much.

```
pip install -r requirements.txt
python sim.py
```

Output: `out/pnl.png` (profit and inventory for 3 strategies).

`python experiment.py` runs 6 strategies over 200 simulated days each (`out/strategies.png`).
`python widen_experiment.py` tests widening the spread after a big price move (`out/widen.png`).

![Profit across 200 simulated days for each spread](docs/strategies.png)

Real result: over 200 simulated days, a tight 0.2 spread with skew lost money on 68% of days, while a 0.6 spread with inventory skew lost on only 9% (average profit 49.0). Leaning quotes against inventory cut risk about 5x. Full numbers: FINDINGS.md.

## Next steps
- [x] Add a strategy that widens the spread after a big move (only helps if the spread is too tight; see FINDINGS.md)
- [x] Run 200 seeds and compare average profit and risk (see FINDINGS.md)
- [ ] Write up one surprising result (week 8 post)
- [ ] Add calm and wild periods to the price (volatility bursts) and re-test widening
