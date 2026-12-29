# R001: picks posted by the live venue rule beat the price paid

Registered: 2026-12-28 (the clock is GitHub's push time for the commit that adds this file).
Kind: predictive. Each pick is priced and posted before kickoff and judged afterwards.

## The idea, stated so it can fail

Contracts that the live rule posts on Kalshi and Polymarket US clear their number by more than chance:
on average a posted pick finishes past its number (the strike of a spread or total, zero for a winner).
It fails if, over enough graded picks, the average is not above zero.

## What has already been seen

Every pick graded before this file's push: 5 Kalshi picks (1-4, -2.19 units, -9.6 points past the number
on average), and the 2026 books-vs-Polymarket gap study (reports/gaps_2026-12-25.md, two tries). None of
these counts towards the verdict. The confirm sample is every pick posted after this file's push.

## Data

`2026/postseason/kalshi.csv` and `polymarket.csv`, and the same files in later seasons, as written by
`cfb gameday`. A pick counts if `cfb audit` finds it pushed to GitHub before kickoff and `cfb review`
finds its grade matching the venue's own settlement. A pick that fails either is listed, not counted.

## Definitions

- The live rule: as coded in `src/cfbmodel/kalshi.py` and `polymarket.py` at the commit that registers
  this file (EV of at least +2% per $1 after the venue's fee, a probability edge of at least 1.5 points,
  3 points for underdog-side margin contracts, at least 50 contracts at the price, strikes within 10
  points of the model's centre, at most one margin and one total pick per game).
- Points past the number: for a team contract, the team's final margin minus the strike when the pick is
  YES, the strike minus that margin when NO; for a total, the final total minus the strike (YES) or the
  strike minus the total (NO). `cfb review` computes it.

## Deciding measure

The mean points past the number over graded confirm picks, with a 95% interval (1.96 standard errors).
Win-loss and units are reported beside it.

## Forms carried to the confirm step

One: the live rule as coded above. A change to the rule's thresholds starts a new rule file.

## Sample needed and verdict table

A margin's standard deviation is about 15 points, so 1,000 picks give a standard error near 0.5 points
and detect an average of about 1.3 points with 80% power. A bowl season gives a few dozen picks: this rule
will read TOO FEW for several seasons, and that is the expected answer, not a failure.

| Graded confirm picks | 95% interval of mean points past the number | Verdict |
|---|---|---|
| under 1,000 | (not read) | TOO FEW |
| 1,000 or more | entirely above 0, and units above 0 | SUPPORTED |
| 1,000 or more | entirely below 0 | REJECTED |
| 1,000 or more | includes 0 | NO EDGE SHOWN |

Beside it: the luck yardstick from `cfb review`. Closing-price value (the venue's last price before
kickoff against the price paid) is a faster secondary measure to add once closing prices are recorded;
it does not decide this rule.

## Amendments

2026-12-29: after R002 and R003 (NO EDGE SHOWN for the ratings in non-playoff bowl games), the live rule
prices non-playoff bowl spreads and totals from the market alone, with the ratings weight at zero
(`src/cfbmodel/bowls.py`). Thresholds, fees and the one-pick-per-family limit are unchanged. Picks posted
before and after the commit that records this amendment are two forms of the rule and will be read
separately when R001 reaches its sample.
