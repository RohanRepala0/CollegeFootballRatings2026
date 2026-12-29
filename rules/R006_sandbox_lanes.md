# R006: sandbox lanes, paper picks that run beside the live rule

Registered: 2026-12-29 (the clock is GitHub's push time for the commit that adds this file).
Kind: predictive. Every lane's picks are frozen before kickoff from the same prices the live rule saw.

Adapted from aliu2298/edge-machine's Sandbox and Production split, its blind baselines and its promotion gate
(credited in `docs/PROCESS.md`; no code copied).

## The idea, stated so it can fail

The live rule (R001) is one way to turn the model into picks. Other ways can be measured on the same games,
at the same prices, at no cost, by writing down what they would have bought. A lane earns a place in the live
rule only on its own forward record, and only by clearing a gate fixed here. Each lane's idea fails if its
record does not beat its prices (deciding measure below), or does not beat backing a side blindly.

## What has already been seen

Nothing these lanes would pick has been graded. The live rule's own record (R001) and the bowl studies
(R002, R003) are known; the `blend_bowls` lane is the live rule's form before R002 and R003, whose picks
posted before Dec 29 are part of R001's record. Its sandbox record starts with this file.

## Data

Every `cfb gameday` run prices every open Kalshi contract once (`kalshi.price_open_contracts`). The lanes read
that run's prices, and `blend_bowls` a second pricing of the same Kalshi events. A lane's pick is frozen the
first run it appears, in `<season>/postseason/sandbox.csv`, and graded on the final score as the live picks
are. Nothing is posted, bought or shown as a pick.

## Definitions

Lanes, one margin-family pick (winner or spread) and one total pick per game at most, best EV first:

| Lane | Kind | What it would buy |
|---|---|---|
| `blend_bowls` | rule | the live thresholds (EV +2% after fee, edge 1.5 points, 3 for underdog-side margin contracts, 50 contracts at the ask) with the ratings kept in non-playoff bowl centers, as before Dec 29 |
| `ev_positive` | rule | any contract with EV above 0 after the fee and 50 contracts at the ask, inside the strikes the live rule prices |
| `favourite` | baseline | YES on the winner contract of the books' moneyline favourite |
| `underdog` | baseline | YES on the winner contract of the books' moneyline underdog |

Baselines are benchmarks. They are never promoted.

- Return: units per 1 unit risked, at the ask plus Kalshi's taker fee, as the live picks are graded.
- Points past the number: as in R001.
- A game is one outcome.
- Score: mean return over its standard error, where the error is the largest of the plain one, the one that
  clusters picks by game, and the one a fair lane at the same prices would have (each pick's win payout,
  averaged over the lane's wins). Without that floor a lane of favourites that has not lost yet scores
  absurdly high.

## Deciding measure

Per lane, as in R001: mean points past the number with a 95% interval. Beside it: return, score, closing-line
value (R004's close), and the record of both baselines on the same games.

## The promotion gate

A rule lane may be proposed for the live rule only when, on its own graded sandbox picks:

1. its return after fees is above 0;
2. it passes the evidence test: 30 or more graded picks on 10 or more games, up in both the earlier and the
   later half of its games, still up without its single best game, and a score of 2 or more;
3. its mean closing-line value is 0 or more over 20 or more closes;
4. it beats both baselines on the games where it picks.

Passing makes a lane eligible, nothing more. The owner decides; the change is a dated amendment to R001, and
the picks before and after it are read separately. Lanes are also read together: the report gives each lane's
false-discovery q-value across all lanes (Benjamini-Hochberg) and how often the best lane of a sandbox with
every game's result flipped at random scores as well.

## Forms carried to the confirm step

The four lanes above, fixed here. A new lane, or a change to one, is a dated amendment that starts that lane's
record again.

## Sample needed and verdict table

| Graded picks in the lane | 95% interval of mean points past the number | Verdict |
|---|---|---|
| under 30, or under 10 games | (not read) | TOO FEW |
| 30 or more | entirely above 0 | SUPPORTED |
| 30 or more | entirely below 0 | REJECTED |
| 30 or more | includes 0 | NO EDGE SHOWN |

The lanes run every game-day run and are read once, after the 2026 title game. Before that the sandbox page
shows running figures labelled "running, not read".

## Amendments

(none)
