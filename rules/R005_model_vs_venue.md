# R005: where the model and Kalshi disagree by 3 points or more, the model is closer to the result

Registered: 2026-12-29 (the clock is GitHub's push time for the commit that adds this file).
Kind: predictive. Every quote was saved before kickoff with the model's fair probability beside it.

Adapted from aliu2298/edge-machine's practice of scoring every probability source against the venue's own
midpoint, only where they differ by at least 3 points (credited in `docs/PROCESS.md`; no code copied).

## The idea, stated so it can fail

Every game-day run prices every open Kalshi contract and saves the quote with the model's fair probability
(`data/quotes/`). Picks are a few of those; the rest are a much larger test of the same numbers. If the model
knows something Kalshi does not, its probability is closer to what happened than Kalshi's midpoint where the
two disagree. It fails if Kalshi's midpoint is as close or closer.

The model leans on the sportsbooks' consensus (about 95% of its spread center), so this asks whether the books,
with a little of the ratings, price these games better than Kalshi does.

## What has already been seen

No saved quote has been scored against a result. Quotes were read only as prices: for the posted picks, the
"since posting" table and the Dec 28-29 dry runs.

## Data

- Every Kalshi row of every file in `data/quotes/2026/` (captures from 2026-12-23 on).
- For each market, the last capture before kickoff in which both its YES and its NO ask were quoted, and the
  YES ask plus the NO ask is at most $1.10 (a spread of 10 cents or less).
- Kalshi's probability: the YES midpoint, (YES ask + 1 - NO ask) / 2. The model's: the YES row's fair value.
- Result: Kalshi's own settlement of the market (`markets/{ticker}`, result yes or no). A market Kalshi has
  not settled is not counted.

## Definitions

- Disagree: the model's and Kalshi's probability differ by 0.03 or more.
- Log loss of a probability p on a result y: -(y ln p + (1 - y) ln(1 - p)), with p held inside [0.01, 0.99].
- A game is one outcome: its contracts (winner, every spread and total strike) move together.

## Deciding measure

For each game, the mean over its disagreeing contracts of (model's log loss minus Kalshi's log loss); then the
mean over games, with a 95% interval over games. Below zero means the model was closer.

Beside it: the same with Brier scores; the same over every contract (no 3-point filter); by market (winner,
margin, total); a calibration table by probability band.

## Forms carried to the confirm step

One: as defined above. The 3-point filter, the 10-cent spread limit and the last-capture rule are fixed here.

## Sample needed and verdict table

| Games with a disagreeing contract | 95% interval of the game-mean log-loss difference | Verdict |
|---|---|---|
| under 30 | (not read) | TOO FEW |
| 30 or more | entirely below 0 | SUPPORTED (the model closer) |
| 30 or more | entirely above 0 | REJECTED (Kalshi closer) |
| 30 or more | includes 0 | NO EDGE SHOWN |

Read once, after the 2026 title game, on every game captured from Dec 23 on. Until then the running figure is
shown as "running, not read". Leak control beside it: the model's probabilities shuffled across contracts of
the same market type must not beat Kalshi.

## Amendments

(none)
