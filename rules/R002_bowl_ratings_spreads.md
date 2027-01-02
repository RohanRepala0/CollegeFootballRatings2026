# R002: in bowl games, the ratings know nothing the closing spread does not

Registered: 2026-12-29 (the clock is GitHub's push time for the commit that adds this file).
Kind: predictive. Every input is the latest number published before kickoff; the outcome is the final score.

## The idea, stated so it can fail

SP+ and FEI rate a team's whole season. Before a bowl game, players opt out for the draft, leave in the
transfer portal, and coordinators leave; the market prices that news and the ratings cannot. So in bowl
games, when the ratings disagree with the closing spread, the ratings should be no better than the close,
and the live model should not lean on them there.

It fails if, in bowl games, the side the ratings favour clears the closing number by more than chance:
then the ratings still know something in bowls and should stay in the blend.

## What has already been seen

- `reports/bowl_history_2026.md`: the live rules replayed on 2022-2025 bowls and playoff games. Spreads
  at the closing number: 17 signals, 10-7, +2.09 units. Spreads at the early number: 2 signals, 0-2.
  Those signals are a subset of the games below, chosen by a different rule (the blend's edge), so this
  test is not blind to them. They are disclosed here and do not count for or against this rule.
- The 2026 audit's residual correlations pool bowls into whole seasons (all under the leak bar). Nothing
  bowl-specific was computed.
- On 2026-12-29, before writing this file: the gap between the ratings and the close for every 2021-2025
  bowl in the sample (no final scores), to count the sample; and the same for Tuesday's three 2026 bowls,
  which are unplayed.

## Data

- Games: FBS vs FBS postseason games, seasons 2021-2025, at a neutral site, that are not College Football
  Playoff games. A playoff game is one whose CFBD note contains "playoff" or "national championship", or
  starts with "CFP". The 5 non-neutral non-playoff bowls are left out, so no home-field number is needed.
  Twin games (`cfb audit` check 1) are removed.
- Ratings margin: the mean of the SP+ and BCF Toys FEI projected home margins (`source_matrix`), using
  for each source the latest projection published strictly before kickoff (`point_in_time_projections`).
  If one source is missing, the other alone.
- Closing spread: the median across CFBD's retail books' closing lines (`retail_consensus("close")`),
  as a home margin.
- Early number: the SP+ sheet's early line (`early_line`), as a home margin.

## Definitions

- Gap = ratings margin - closing margin. A game is a pick when |gap| is at least 2.0 points.
- The ratings side: home if gap > 0, away if gap < 0.
- Points past the number: home side, final home margin minus the closing margin; away side, the closing
  margin minus the final home margin. Zero is a push.

## Deciding measure

The mean points past the closing number for the ratings side over every pick, with a 95% interval
(1.96 standard errors). Beside it, never in its place: win-loss and units at -110; the luck yardstick
(the share of 20,000 runs taking a random side in each pick whose mean is at least ours); a shuffled
control (the ratings shuffled across games must come out near zero); the same rule on 2021-2025 FBS
regular-season games, for comparison; and the early-to-close move: in games where the ratings differ
from the early number by at least 2 points, the average points the close moved towards the ratings side
(negative means the market moved away from the ratings after the early number, as opt-out news would do).

## Forms carried to the confirm step

One: the definitions above, run once on 2021-2025. No other threshold, source mix or season split is
tried. The 2026 bowls are added beside the verdict once played (about 27 picks: TOO FEW on their own).

## Sample needed and verdict table

Counted from the gaps alone before any outcome was read: 127 picks (2021: 23, 2022: 30, 2023: 26,
2024: 23, 2025: 25). The close misses a game's margin by about 15 points (SD), so the standard error is about
1.3 points and only a large effect (about 3.7 points at 80% power) can show. Minimum 100 picks.

| Picks | 95% interval of mean points past the closing number | Verdict | Action, fixed now |
|---|---|---|---|
| under 100 | (not read) | TOO FEW | none |
| 100 or more | entirely above 0 | REJECTED: the ratings still help in bowls | keep the blend as it is |
| 100 or more | includes 0 | NO EDGE SHOWN for the ratings in bowls | price non-playoff bowl spreads from the market alone |
| 100 or more | entirely below 0 | SUPPORTED: the ratings hurt in bowls | price non-playoff bowl spreads from the market alone |

The action on NO EDGE SHOWN is deliberate and set before the data: in bowl games there is a specific,
named reason (opt-outs) to doubt season-long ratings, so the burden of proof is on them. Priced from the
market alone, the model cannot post a pick that rests on a stale rating; if the ratings did help a little,
the cost is a few lost picks. Picks already posted are never changed. The change, if any, is a dated
amendment to R001, and picks after it are counted separately.

## Amendments

2026-12-29, result (run once, `reports/bowl_ratings_2026-12-29.md`): 127 picks, mean points past the closing
spread -1.59 ± 2.68, 56-69-2, -18.09 units at -110, luck 88%. Verdict: NO EDGE SHOWN. Action taken as
fixed above: non-playoff bowl spreads priced from the market alone (`src/cfbmodel/bowls.py`), from the
commit that records this. Departure: the shuffled control's bar was corrected after the first run
(reporting only; the deciding numbers were identical on the second run).
