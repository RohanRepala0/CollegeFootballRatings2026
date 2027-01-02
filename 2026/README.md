# 2026 CFB Model

Weekly ratings and signals from SP+ and BCF Toys FEI projections blended with the betting market. Each week folder holds that week's signals (README.md, bets.csv) and the model's ratings for every game (ratings.md, ratings.csv).

## Record

| | Signals | Record | Points past the number | Luck did as well |
|---|---:|---|---:|---:|
| Live, posted before kickoff | 15 | 9–5, +3.18 units | +1.9 ± 8.5 | 21% |
| Backtest, out-of-sample | 106 | 52–53–1, -5.73 units | -0.6 ± 3.2 | 58% |
| Kalshi picks, live ([postseason](postseason/)) | 20 | 8–9, +2.15 units | -7.2 ± 8.3 | 29% |
| Polymarket US picks, live ([postseason](postseason/)) | 2 | 0–2, -2.00 units | -23.0 ± 13.7 | 100% |
| Real bets logged (`cfb log-bet`) | 0 | none logged yet | | |

Points past the number: the average points each graded pick cleared (+) or missed (-) its line by, with a 95% range; steadier than a win-loss record on a small sample. Luck did as well: how often a bettor with no edge, buying the same picks at the same prices, made at least as many units (20,000 runs); under 5% would be hard to put down to luck. Both are recomputed by `cfb review`, which also checks every venue pick against the venue's own settlement.

## Season status

Regular season: Weeks 1–15 are final and every week has a folder (775 FBS-vs-FBS games rated and graded).
Postseason: 39 of 45 bowl and playoff games played; see [postseason/](postseason/).
Still to play: 6 bowl and playoff games (Jan 2 – Jan 16). Each is graded once it is played. The full-season record below is the regular season; bowls and the playoff are tracked in their own folder.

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
| [Week 1](week-01/) | 7 | 3–4, -1.27 units | backtest |
| [Week 2](week-02/) | 11 | 9–2, +6.18 units | backtest |
| [Week 3](week-03/) | 8 | 4–4, -0.36 units | backtest |
| [Week 4](week-04/) | 8 | 5–3, +1.55 units | backtest |
| [Week 5](week-05/) | 5 | 3–2, +0.73 units | backtest |
| [Week 6](week-06/) | 6 | 1–5, -4.09 units | backtest |
| [Week 7](week-07/) | 4 | 3–1, +1.73 units | live |
| [Week 8](week-08/) | 5 | 4–1, +2.64 units | live |
| [Week 9](week-09/) | 9 | 1–7–1, -6.09 units | backtest |
| [Week 10](week-10/) | 13 | 6–7, -1.55 units | backtest |
| [Week 11](week-11/) | 10 | 6–4, +1.45 units | backtest |
| [Week 12](week-12/) | 13 | 7–6, +0.36 units | backtest |
| [Week 13](week-13/) | 12 | 3–9, -6.27 units | backtest |
| [Week 14](week-14/) | 1 | 1–0, +0.91 units | backtest |
| [Week 15](week-15/) | 2 | 2–0, +1.82 units | backtest |
| [Postseason](postseason/) (bowls, playoff) | 7 | 3–3, -0.27 units | live + backtest |

## Full season by rule, Weeks 1–15

Every final week scored the same way, walk-forward: distributions, source weights and market weights fit on seasons before 2026 only, and only projections published before each kickoff. All bets 1 unit at −110. Line value is how far the closing number moved toward the bet (early-number rules only; closing-number bets have none by definition).

| Rule | Signals | Record | Win % | Units | ROI | Line value |
|---|---:|---|---:|---:|---:|---:|
| Totals, early number (headline) | 85 | 46–39 | 54.1% | +2.82 | +3.3% (±10.4%) | +0.89 pts |
| Totals, closing number | 26 | 13–13 | 50.0% | -1.18 | -4.5% (±19.1%) | — |
| Spreads, closing number | 5 | 1–3–1 | 25.0% | -2.09 | -41.8% | — |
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
