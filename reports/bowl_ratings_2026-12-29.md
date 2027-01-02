# R002 and R003: the ratings against the close in bowl games

Predictive test, run once as registered in `rules/R002_bowl_ratings_spreads.md` and `rules/R003_bowl_ratings_totals.md`. Non-playoff, neutral-site FBS bowls 2021-2025; a pick is the side SP+ and FEI favour when they differ from the close by 2 points or more. Script: `scripts/research/r002_r003_bowl_ratings.py`.

## R002 spreads

**Verdict: NO EDGE SHOWN for the ratings in bowls.** Action fixed in the rule file: price non-playoff bowl games from the market alone.

| Sample | Picks | Points past the closing number (95%) | Record | Units at -110 | Luck did as well |
|---|---:|---:|---|---:|---:|
| Bowls 2021-2025 (deciding) | 127 | -1.59 ± 2.68 | 56-69-2 | -18.09 | 88% |
| Bowls 2021 | 23 | -0.64 ± 7.39 | 9-14 | -5.82 | 56% |
| Bowls 2022 | 30 | -3.13 ± 4.99 | 14-15-1 | -2.27 | 89% |
| Bowls 2023 | 26 | -2.53 ± 6.89 | 12-14 | -3.09 | 76% |
| Bowls 2024 | 23 | +0.93 ± 5.40 | 12-11 | -0.09 | 37% |
| Bowls 2025 | 25 | -1.97 ± 5.61 | 9-15-1 | -6.82 | 76% |
| Regular season 2021-2025 (beside) | 2171 | +0.09 ± 0.64 | 1039-1090-42 | -145.45 | 40% |
| Bowls 2026 so far (beside; TOO FEW alone) | 17 | -2.24 ± 8.57 | 8-9 | -1.73 | 69% |

- Shuffled control: ratings shuffled across bowl games 200 times, mean points past the number -0.24 (SD 0.92 across shuffles): ok (bar: the deciding measure's own 95% range, ±2.68; the shuffles share one set of games, so their spread alone understates it).
- Weight the close's miss puts on the ratings gap (all games, no threshold): bowls -0.387 ± 0.394 (n 177); regular season +0.019 ± 0.128 (n 3725).
- Early number to close, where the ratings differ from the early number by 2+: the close moved +0.30 ± 0.63 points towards the ratings in bowls (n 115; away 37%, towards 56%); regular season +0.15 ± 0.07 (n 2074; away 36%, towards 44%).

## R003 totals

**Verdict: NO EDGE SHOWN for the ratings in bowls.** Action fixed in the rule file: price non-playoff bowl games from the market alone.

| Sample | Picks | Points past the closing number (95%) | Record | Units at -110 | Luck did as well |
|---|---:|---:|---|---:|---:|
| Bowls 2021-2025 (deciding) | 123 | +0.43 ± 2.93 | 61-61-1 | -5.55 | 39% |
| Bowls 2021 | 21 | -1.32 ± 8.66 | 9-12 | -3.82 | 61% |
| Bowls 2022 | 29 | +2.98 ± 5.89 | 15-13-1 | +0.64 | 16% |
| Bowls 2023 | 29 | +1.59 ± 5.55 | 18-11 | +5.36 | 30% |
| Bowls 2024 | 21 | -0.07 ± 6.12 | 10-11 | -1.91 | 51% |
| Bowls 2025 | 23 | -2.17 ± 7.26 | 9-14 | -5.82 | 72% |
| Regular season 2021-2025 (beside) | 2347 | +0.59 ± 0.63 | 1206-1113-28 | -16.64 | 3% |
| Bowls 2026 so far (beside; TOO FEW alone) | 10 | -0.68 ± 10.06 | 6-4 | +1.45 | 55% |

- Shuffled control: ratings shuffled across bowl games 200 times, mean points past the number +0.20 (SD 0.95 across shuffles): ok (bar: the deciding measure's own 95% range, ±2.93; the shuffles share one set of games, so their spread alone understates it).
- Weight the close's miss puts on the ratings gap (all games, no threshold): bowls +0.094 ± 0.521 (n 177); regular season +0.103 ± 0.115 (n 3725).
- Early number to close, where the ratings differ from the early number by 2+: the close moved +1.21 ± 0.62 points towards the ratings in bowls (n 111; away 41%, towards 54%); regular season +0.49 ± 0.08 (n 2302; away 33%, towards 53%).

## Reading it

- **R002, spreads (VERIFIED, computed above):** in 127 bowl picks the side SP+ and FEI favoured finished
  1.59 points short of the closing spread on average (±2.68), 56-69-2; a bettor taking random sides does as
  well 88% of the time. NO EDGE SHOWN, so non-playoff bowl spreads are now priced from the market alone.
  Beside it, the weight the close's miss puts on the ratings gap is -0.39 ± 0.39 in bowls against
  +0.02 ± 0.13 in the regular season: if anything the ratings point the wrong way in bowls, as stale
  ratings would, but that is not beyond chance (UNVERIFIED as an effect).
- **R003, totals (VERIFIED):** +0.43 ± 2.93 over 123 picks, 61-61-1; luck does as well 39% of the time.
  NO EDGE SHOWN, so non-playoff bowl totals are now priced from the market alone.
- **One beside measure points the other way for totals (VERIFIED, not decisive):** from the early number to
  the close, bowl totals moved 1.21 ± 0.62 points towards the ratings (54% of games towards, 41% away),
  against 0.49 ± 0.08 in the regular season. The ratings' total may hold value against an early bowl
  number, before the news arrives, while showing none at the close. Under the house rules that is a new
  idea, not a reason to reverse R003: it needs its own rule file and data not yet seen (the rest of the
  2026 bowls and 2027).
- **Size of the change:** the live spread blend already gave the ratings 4.4% of the weight (beta 0.044),
  so bowl spread centers barely move. The totals blend gave them 14.6% (closing alpha 0.854); for
  Houston-Oregon the total center moves from about 59.7 to 60.25. Playoff games and the regular season are
  unchanged. Picks already posted are never changed.
- **Timing:** every projection used was published strictly before kickoff (`point_in_time_projections`);
  the stamps are inferred from the schedule, and `cfb audit` check 5 (no input knows the result) is clean
  for every season.
- **Departure from the first run:** the shuffled control's bar was the spread across shuffles alone, which
  ignores that every shuffle uses the same games, and flagged CHECK at -0.24 and +0.20. The bar was
  corrected to the deciding measure's own 95% range and the script run again: every deciding number was
  identical, and both controls are well inside it. Both runs are logged in `reports/trials.csv`.
