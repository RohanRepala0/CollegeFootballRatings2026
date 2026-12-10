# 2026 CFB Model

Weekly ratings and signals from SP+ and BCF Toys FEI projections blended with the betting market. Each week folder holds that week's signals (README.md, bets.csv) and the model's ratings for every game (ratings.md, ratings.csv).

## Record

| | Signals | Record |
|---|---:|---|
| Live, posted before kickoff | 9 | 7–2, +4.36 units |
| Backtest, out-of-sample | 102 | 51–50–1, -3.64 units |
| Real bets logged (`cfb log-bet`) | 0 | none logged yet |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/cumulative-dark.png">
  <img alt="2026 cumulative units" src="charts/cumulative-light.png">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/weekly-dark.png">
  <img alt="2026 weekly units" src="charts/weekly-light.png">
</picture>

Live signals are frozen when posted and graded at the price shown. Backtest weeks apply the same rules with a model fit on seasons before 2026 only, so it never saw those games. Closing-number signals are graded at the median line across books.

## Weeks

| Week | Signals | Record | Status |
|---|---:|---|---|
| [Week 1](week-01/) | 6 | 3–3, -0.27 units | backtest |
| [Week 2](week-02/) | 11 | 9–2, +6.18 units | backtest |
| [Week 3](week-03/) | 8 | 4–4, -0.36 units | backtest |
| [Week 4](week-04/) | 8 | 5–3, +1.55 units | backtest |
| [Week 5](week-05/) | 4 | 2–2, -0.18 units | backtest |
| [Week 6](week-06/) | 7 | 2–5, -3.18 units | backtest |
| [Week 7](week-07/) | 4 | 3–1, +1.73 units | live |
| [Week 8](week-08/) | 5 | 4–1, +2.64 units | live |
| [Week 9](week-09/) | 9 | 2–6–1, -4.18 units | backtest |
| [Week 10](week-10/) | 11 | 5–6, -1.45 units | backtest |
| [Week 11](week-11/) | 12 | 8–4, +3.27 units | backtest |
| [Week 12](week-12/) | 13 | 7–6, +0.36 units | backtest |
| [Week 13](week-13/) | 12 | 3–9, -6.27 units | backtest |
| [Week 14](week-14/) | 1 | 1–0, +0.91 units | backtest |

## Full season by rule, Weeks 1–14

Every final week scored the same way, walk-forward: distributions, source weights and market weights fit on seasons before 2026 only, and only projections published before each kickoff. All bets 1 unit at −110. Line value is how far the closing number moved toward the bet (early-number rules only; closing-number bets have none by definition).

| Rule | Signals | Record | Win % | Units | ROI | Line value |
|---|---:|---|---:|---:|---:|---:|
| Totals, early number (headline) | 83 | 45–38 | 54.2% | +2.91 | +3.5% (±10.5%) | +0.89 pts |
| Totals, closing number | 20 | 9–11 | 45.0% | -2.82 | -14.1% (±21.8%) | — |
| Spreads, closing number | 9 | 5–3–1 | 62.5% | +1.55 | +17.2% | — |
| Spreads, early number | 2 | 0–2 | 0.0% | -2.00 | -100.0% | +1.38 pts |

Check: for the live weeks (7, 8), this walk-forward run picks exactly the games and sides that were posted before kickoff.


## Backtest, 2022–2025

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="charts/backtest-dark.png">
  <img alt="Totals at the early number, 2022–2025" src="charts/backtest-light.png">
</picture>

The headline rule over 2022–2025, each season scored by a model fit only on earlier seasons: 337 signals, 178–154–5 (53.6%), +7.8 units, ROI +2.3%. The closing total moved toward the signal by +0.70 points on average (+0.67 after the usual early-to-close drift).


## Rules

- **Totals, early number** (headline): bet the over or under at the O/U printed in SP+'s weekly sheet when the expected value at −110 is at least +2%.
- **Spreads, your book now**: bet a side at FanDuel, DraftKings or Fanatics when it clears +2% EV. The spread market already prices SP+ and FEI, so these are rare.
- Backtest weeks also include the closing-number rules.
- How it works, with diagrams: [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md). Backtests and caveats: the repository README and `reports/`.
