# R003: in bowl games, the ratings know nothing the closing total does not

Registered: 2026-12-29 (the clock is GitHub's push time for the commit that adds this file).
Kind: predictive. Every input is the latest number published before kickoff; the outcome is the final score.

## The idea, stated so it can fail

The same idea as R002, for totals. Opt-outs and portal departures change how many points a bowl game
produces (a backup quarterback, missing defensive starters), the market prices them, and the season-long
SP+ and FEI projected totals cannot. When the ratings disagree with the closing total in a bowl, they
should be no better than the close.

It fails if the side the ratings favour clears the closing total by more than chance.

## What has already been seen

- `reports/bowl_history_2026.md`, 2022-2025 bowls and playoff games under the live rules: totals at the
  early number 18 signals, 12-6, +4.91 units, +2.62 points of line value; totals at the closing number
  12 signals, 5-6-1, -1.45 units. A subset of these games under a different rule; disclosed, not counted.
- The 2026 Kalshi totals graded so far (three picks, listed in `reports/review_2026-12-28.md`).
- On 2026-12-29, before writing this file: the ratings-close total gap for every 2021-2025 bowl in the
  sample (no final scores) and for Tuesday's three unplayed 2026 bowls (Houston-Oregon: ratings 54.2 to
  57.2, close 60.25).

## Data

The games of R002. Ratings total: the mean of the SP+ and BCF Toys FEI projected totals, the latest
published strictly before kickoff (one source alone if the other is missing). Closing total: the median
of CFBD's books' closing totals (`consensus_total("close")`). Early number: the SP+ sheet's early total.

## Definitions

- Gap = ratings total - closing total. A game is a pick when |gap| is at least 2.0 points.
- The ratings side: Over if gap > 0, Under if gap < 0.
- Points past the number: Over, the final total minus the closing total; Under, the closing total minus
  the final total.

## Deciding measure

The mean points past the closing total for the ratings side, with a 95% interval. Beside it: win-loss
and units at -110, the luck yardstick (20,000 random-side runs), a shuffled control, the same rule on
2021-2025 regular-season games, and the early-to-close move towards the ratings side, all as in R002.

## Forms carried to the confirm step

One, run once on 2021-2025. 2026 bowls are added beside the verdict once played.

## Sample needed and verdict table

Counted from the gaps alone: 123 picks (2021: 21, 2022: 29, 2023: 29, 2024: 21, 2025: 23). A game's total
misses the close by about 16 points (SD), so the standard error is about 1.4 points and only an effect of about
4 points can show at 80% power. Minimum 100 picks.

| Picks | 95% interval of mean points past the closing total | Verdict | Action, fixed now |
|---|---|---|---|
| under 100 | (not read) | TOO FEW | none |
| 100 or more | entirely above 0 | REJECTED: the ratings still help in bowls | keep the totals blend as it is |
| 100 or more | includes 0 | NO EDGE SHOWN for the ratings in bowls | price non-playoff bowl totals from the market alone |
| 100 or more | entirely below 0 | SUPPORTED: the ratings hurt in bowls | price non-playoff bowl totals from the market alone |

The reason for acting on NO EDGE SHOWN is R002's. Posted picks are never changed; a change is a dated
amendment to R001, and picks after it are counted separately.

## Amendments

2026-12-29, result (run once, `reports/bowl_ratings_2026-12-29.md`): 123 picks, mean points past the closing
total +0.43 ± 2.93, 61-61-1, -5.55 units at -110, luck 39%. Verdict: NO EDGE SHOWN. Action taken as fixed
above: non-playoff bowl totals priced from the market alone, from the commit that records this. Beside,
not decisive: from the early number to the close, bowl totals moved 1.21 ± 0.62 points towards the
ratings; testing that would be a new rule on unseen games. Departure: the shuffled control's bar was
corrected after the first run (reporting only; deciding numbers identical).
