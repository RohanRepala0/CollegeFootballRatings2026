# R004: posted venue picks beat the venue's closing price

Registered: 2026-12-29 (the clock is GitHub's push time for the commit that adds this file).
Kind: predictive. Each pick is priced and posted before kickoff; its closing price is read afterwards.

Adapted from aliu2298/edge-machine's closing-line read (credited in `docs/PROCESS.md`; no code copied).

## The idea, stated so it can fail

If the live rule finds prices that are too low, the venue's own price should move towards its picks before
kickoff: the price of the side we bought, at the close, is above the price we paid. A win-loss record needs
thousands of picks to show a small edge; the closing price moves with the information, not the result, so it
reads in tens. It fails if, over enough picks, the close is not above the price paid on average.

This is a beside measure for R001 (as R001's own text says), not a replacement: a rule can beat the close and
lose money, and the reverse.

## What has already been seen

One close, while testing the data source on 2026-12-29: Army vs Virginia Tech, Virginia Tech to win, posted at
53¢; Kalshi's market stood at 38-39¢ in the minute before kickoff. It counts like any other pick. No other
closing price of a posted pick has been read.

## Data

- Picks: every live pick in `<season>/postseason/kalshi.csv` (2026 and later) that `cfb audit` finds pushed
  to GitHub before kickoff. Polymarket US picks are read the same way where a close exists (below).
- Kickoff: the game's CFBD start time, checked against ESPN where the kickoff check has run.
- Kalshi close: Kalshi's public 1-minute candlesticks for the pick's own market
  (`series/{series}/markets/{ticker}/candlesticks`). The close is the last candle that ends at or before
  kickoff and no more than 10 minutes before it. YES mid = (YES bid close + YES ask close) / 2; the close of
  a NO pick is 1 minus the YES mid. No such candle, or a missing bid or ask: no close (listed, not counted).
- Polymarket US close: our own saved quote for the same market and side, if one was taken in the 60 minutes
  before kickoff (its ask, less half the market's spread where both sides were quoted); otherwise no close.
- Closes are written once, after kickoff, to `<season>/postseason/closes.csv` and never changed.

## Definitions

- Closing-line value (CLV) of a pick: its close minus the ask it was posted at, in cents per $1 contract.
- A game is one outcome: two picks on the same game (or the same pick on two venues) are not independent.

## Deciding measure

Mean CLV over picks with a close, with a 95% interval of 1.96 standard errors, where the standard error is the
larger of the plain one and the one that clusters picks by game.

Beside it: the share of picks that beat the close; CLV against the closing ask (could the price still be had at
kickoff); CLV by market (winner, margin, total); and the record (R001's measure, win-loss, units).

## Forms carried to the confirm step

One: the live rule as posted, every pick counted. No subset (by market, venue or price) decides it.

## Sample needed and verdict table

A pick's CLV spreads by about 8 cents; 30 closes on 10 or more games pin the mean to about ±3 cents.

| Picks with a close | 95% interval of mean CLV | Verdict |
|---|---|---|
| under 30, or under 10 games | (not read) | TOO FEW |
| 30 or more, 10+ games | entirely above 0 | SUPPORTED |
| 30 or more, 10+ games | entirely below 0 | REJECTED |
| 30 or more, 10+ games | includes 0 | NO EDGE SHOWN |

The verdict is read once, after the 2026 title game. Until then the running figure is shown as TOO FEW or as
"running, not read". Luck yardstick beside it: a random side at the same prices has an expected CLV of minus
the half-spread.

## Amendments

(none)
