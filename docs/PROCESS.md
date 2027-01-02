# How the model runs, step by step

Descriptive: this document explains how the code and the process work now. It makes no claim that the model
wins. Last updated Dec 29, 2026, after the infrastructure upgrade modelled on aliu2298/edge-machine (credited
at the end).

The short version:

1. Twice on each game day, a scheduled run refreshes the data and checks it.
2. It prices every open Kalshi and Polymarket US contract and posts any pick that clears the rule.
3. Picks go out only on a kickoff ESPN confirms. They are frozen and pushed to GitHub before the game.
4. Later runs grade finished picks, read each pick's closing price, and keep paper "sandbox" lanes running
   beside the live rule.
5. Reviewers and an audit check all of it against sources this code does not control.

Ideas are written down as rules before the data that judges them is looked at.

## The game-day run

```mermaid
flowchart TB
    subgraph IN["1. Inputs, refreshed"]
        CFBD["CFBD: games, scores,<br/>sportsbook lines"]
        SP["SP+ sheet"]
        FEI["BCF Toys FEI"]
    end
    CHECK{"2. cfb check<br/>counts · twins · blanks"}
    subgraph PRICE["3. Price every open contract"]
        KAL["Kalshi: winner,<br/>spread and total ladders"]
        PM["Polymarket US:<br/>winner contracts"]
        MODEL["Model fair value<br/>market blend + margin<br/>and total distributions"]
    end
    KICK{"4. Kickoff check<br/>ESPN vs CFBD,<br/>15-minute tolerance"}
    POST["5. Post picks under R001<br/>kalshi.csv · polymarket.csv<br/>frozen once written"]
    QUOTES[("6. Every quote saved<br/>data/quotes/")]
    SANDBOX["7. Sandbox lanes (R006)<br/>sandbox.csv · sandbox.md"]
    CLOSE["8. Closing prices (R004)<br/>closes.csv"]
    GRADE["9. Grade finished picks<br/>final scores"]
    HEALTH["10. Health lights<br/>health.md"]
    REVIEW{"11. cfb review<br/>grades vs venue settlement"}
    AUDIT{"12. cfb audit<br/>leaks · push before kickoff ·<br/>rows unchanged · rules unedited"}
    PUSH["13. Commit and push<br/>GitHub's push time is<br/>the posting record"]

    CFBD --> CHECK
    SP --> CHECK
    FEI --> CHECK
    CHECK -- "an error: post nothing" --> PUSH
    CHECK --> MODEL
    MODEL --> KAL
    MODEL --> PM
    KAL --> KICK
    PM --> KICK
    KICK -- "held games: priced again next run" --> QUOTES
    KICK --> POST
    KAL --> QUOTES
    PM --> QUOTES
    KAL --> SANDBOX
    POST --> CLOSE
    SANDBOX --> CLOSE
    CLOSE --> GRADE
    GRADE --> HEALTH
    HEALTH --> REVIEW
    REVIEW --> AUDIT
    AUDIT --> PUSH
```

`scripts/gameday.sh 2026` runs every step in order. Scheduled tasks run it at 8:41 AM and 3:41 PM ET on game
days through the title game, then commit what changed under `2026/` and `data/quotes/` and push it.

## 1. Inputs

| Source | What it gives | How it is read |
|---|---|---|
| CollegeFootballData (CFBD) | games, kickoffs, final scores, sportsbook lines | `cfb backfill-cfbd --fresh`, cached |
| Bill Connelly's SP+ sheet | projected margins and totals | `cfb ingest-sp --download` |
| BCF Toys FEI | projected margins and totals | `cfb ingest-bcf --fresh` |
| Kalshi | every open college football market: winner, spread and total ladders, asks and depth | public API, no key |
| Polymarket US | winner contracts | public gateway API (gateway.polymarket.us), no key |
| ESPN scoreboard | an independent kickoff time for every game | public API, no key |

- Everything lands in one DuckDB file, `data/cfb.duckdb`. It is not in git; `scripts/rebuild_db.sh` rebuilds
  it from scratch on a new machine.
- Every projection carries the time it was published. A game only ever uses numbers dated before it kicked off.
- Team names from any source must map to a CFBD team, or the load fails. An unknown name is never guessed.

## 2. Data checks: `cfb check`

This runs before anything is priced:

- row counts per season;
- twin games (one game stored under two ids);
- blank scores or lines where they should exist.

An error stops the run, and nothing is posted.

## 3. The model

**Spreads.**
- The center is `M = alpha × market + (1 − alpha) × ratings`. The ratings blend is SP+ at 0.68 and FEI at
  0.32.
- alpha is 0.956, fit on 2021–2025 (`data/models/params.json`), so the market carries about 96% of the weight.
- A fitted margin distribution (`nfelo_mixture`, chosen by walk-forward cover log loss) turns the center into
  a probability for every spread.

**Totals.**
- The same blend with the latest consensus total, at the totals closing alpha (about 0.85).
- Example: Texas–Wake Forest's center of 45.5 is 0.854 × 44.75 (market) + 0.146 × 49.88 (ratings).

**Winner contracts.** These are priced from the sportsbooks' de-vigged moneylines (a consensus where two books
quote), not from the ratings.

**Non-playoff bowls.** Spreads and totals are priced from the market alone.
- R002 and R003 found no edge for SP+ and FEI against the close in those games
  ([report](../reports/bowl_ratings_2026-12-29.md)).
- Opt-outs and portal departures make season-long ratings stale there.
- Playoff games keep the blend (`src/cfbmodel/bowls.py`).

## 4. Pricing a contract

For each contract and side:

- **fair** is the model's probability.
- **cost** is the ask plus the taker fee:
  - Kalshi charges 0.07 × p × (1 − p) per contract;
  - Polymarket US's app charges 0.11 × p × (1 − p).
- **edge** = fair − ask.
- **EV** = fair / cost − 1, per $1 risked.

Contracts more than 10 points from the center are not priced, because the tails have not been checked.

## 5. The live rule (R001) and the kickoff check

[R001](../rules/R001_live_venue_picks.md) posts a pick when all of these hold:

- EV is at least +2% after the fee;
- the edge is at least 1.5 points, or 3 points on the underdog side of a margin contract (the distribution
  runs a little rich there);
- at least 50 contracts are offered at that price.

At most one margin pick (winner or spread) and one total pick per game.

**Kickoff check (new).** Before posting, every upcoming game's CFBD kickoff is checked against ESPN's
scoreboard (`src/cfbmodel/kickoffs.py`, written to `2026/postseason/kickoffs.csv`). A game gets no pick in
that run if ESPN:

- lists it more than 15 minutes from CFBD's time;
- does not list it; or
- has not set its time.

A held game is priced again in the next run. If ESPN is down, CFBD's time is used alone and the run says so.
On Dec 29 all 44 FBS postseason games were on ESPN under their CFBD ids, and one, already played, differed by
10 minutes. This is a dated amendment to R001.

The run also lists Kalshi events that match no game; it never guesses a match. Games with no Kalshi market are
listed too.

## 6. Posting and freezing

- A pick is appended to `2026/postseason/kalshi.csv` or `polymarket.csv` with its price, fair value, EV and
  `posted_at` stamp.
- It is never changed or re-picked. Later runs only fill in the result.
- The run is committed and pushed. GitHub's push time, a clock this repository does not control, is the
  posting record.
- `cfb audit` checks that every live pick reached GitHub before kickoff.
- History is never rewritten: no rebase, no force-push.
- Backtest weeks (run after the games, with a model fit on earlier seasons) are labelled backtest
  everywhere and never presented as live.

## 7. Quotes saved

Every priced contract, picked or not, is saved with the model's fair value beside it
(`data/quotes/2026/<time>.csv.gz`). These files are the raw material for R005 and the gap study, and they
survive a database rebuild (`cfb load-quotes`).

## 8. Closing prices and closing-line value (R004, new)

`src/cfbmodel/closes.py` reads each pick's closing price after kickoff:

- **Kalshi:** the market's last 1-minute candle ending at or before kickoff, and within 10 minutes of it. The
  close for our side is the mid of that candle's bid and ask.
- **Polymarket US:** our own last quote in the hour before kickoff, if any; otherwise "no close".

Closes are written once to `2026/postseason/closes.csv`.

**CLV = close − ask paid, in cents.** It converges much faster than win-loss, because it does not wait on the
result.
- The Kalshi table on the postseason page shows each pick's close and CLV.
- [R004](../rules/R004_closing_line_value.md) reads the mean once, after the title game. It needs 30 picks
  with a close on 10 games; until then it reads TOO FEW.
- The close reader was checked against our own saved quotes for the same minutes, and they agree.

## 9. Grading and the review

- Picks are graded on CFBD final scores, at the price posted, 1 unit risked.
- `cfb review` recomputes every headline record from the pick rows and regrades every pick from the score.
- It also checks each venue pick against the venue's own settlement: Kalshi's result and the number it
  settled on, and Polymarket US's resolution.
- A grade that disagrees is an error. A grade the venue has not settled is UNKNOWN, never a pass.

## 10. Sandbox lanes and the promotion gate (R006, new)

Paper lanes run beside the live rule on the same games, at the same Kalshi prices. Each lane's pick is frozen
the first run it appears (`2026/postseason/sandbox.csv`, read on [sandbox.md](../2026/postseason/sandbox.md)).
Nothing in the sandbox is posted or bought.

| Lane | Kind | What it picks |
|---|---|---|
| live (R001) | live | the posted picks, read the same way for comparison |
| blend_bowls | rule | R001 with the ratings blend kept in non-playoff bowls (what the live rule did before R002/R003) |
| ev_positive | rule | the best positive-EV contract per game and family, depth 50 or more, no edge minimum |
| favourite | baseline | the model's favourite to win, every game with a moneyline |
| underdog | baseline | the model's underdog to win, every game with a moneyline |

The two baselines are blind: no model edge, the same contests. A lane that cannot beat picking the favourite
or the underdog at the same prices has shown nothing.

**Per lane, the page shows:**
- record and units;
- return per pick after fees;
- points past the number (the deciding measure);
- closing-line value;
- a **score**: the mean return over its standard error. The error is the largest of:
  - the plain error;
  - the error with each game counted once (a game's contracts move together);
  - the error a fair lane would have at the same prices. This floor keeps a few lucky long shots from looking
    precise.

**The promotion gate.** A rule lane is eligible for the live rule only when every check passes:

1. return after fees above 0;
2. the evidence test:
   - 30+ graded picks on 10+ games;
   - both halves of the season up (games in kickoff order);
   - still up without its single best game;
   - a score of 2 or more;
3. closing-line value 0 or more on 20+ closes;
4. better than both baselines on its own games.

Passing makes a lane eligible; the owner decides, and the change is a dated R001 amendment.

Beside the gate, the page shows:
- each lane's false-discovery q-value across the lanes (Benjamini-Hochberg);
- a best-of-lanes p: how often the best lane of a sandbox with no edge, where every pick wins at the chance its
  ask implies, scores as well.

Both guard against picking the luckiest of several lanes.

How many picks a real edge needs to show (`evidence.picks_needed`): a +10% return per pick, with the spread
of a typical contract's payout (sd 0.87), needs about 612 picks for a score of 2 with 80% power. A bowl season
will not get there; that is why every lane reads TOO FEW, and why CLV matters.

## 11. The model against Kalshi's midpoint (R005, new)

[R005](../rules/R005_model_vs_venue.md) uses every saved quote, not just the picks:

- For each Kalshi market it takes the last pre-kickoff capture with both asks quoted and a spread of 10 cents
  or less.
- It compares the model's probability with Kalshi's midpoint, but only where they differ by 3 points or more.
- Both are scored against Kalshi's own settlement, by log loss, with a game counted once.

`cfb venue-score` shows counts only until the read. The read (`--read`) is refused while any FBS postseason
game is unplayed. On Dec 29, 84 markets on 16 games disagreed by 3 points or more; 35 of those, on 5 games,
had settled. That is TOO FEW (30 games needed). Because the model leans about 96% on the books, this mostly
asks whether the books price these games better than Kalshi.

## 12. Health lights (new)

`health.md` is written at the end of each run; `cfb health` prints it. Each line is OK, WARN, FAULT, or BLOCKED
(the check could not run, never shown as OK).

| Check | FAULT or WARN when |
|---|---|
| final scores in | a game is 5+ hours past kickoff with no score (FAULT) |
| each input fresh | CFBD lines, SP+, FEI, Kalshi or Polymarket US quotes are over 12 hours old with games to come (WARN) |
| a run before every game day | no quote was saved in the 24 hours before a game day's first kickoff (WARN for the last 3 days; older gaps are listed as history) |
| kickoffs confirmed by ESPN | a game is held, or ESPN was unreachable (WARN) |
| finished picks graded | a pick on a finished game has no grade (FAULT) |
| closing price read | a started pick has no close row yet (WARN; the next run reads it) |

A gap in the record (a missed run) is shown, never refilled.

## 13. The audit, the ledger check and CI

`cfb audit` runs after every game-day run:

1. one row per real game;
2. projections stamped before kickoff, and every live pick stamped and pushed to GitHub before kickoff;
3. the walk-forward split (the live model is fit on earlier seasons only);
4. rolling stats from prior games only (the live model has none);
5. no input knows the result: each input against what the close missed, with a shuffled-input control;
6. **new:** every live pick, sandbox pick and close keeps the frozen fields of the commit that first held it;
7. **new:** every rule file's text above "## Amendments" is unchanged since it was registered.

Checks 6 and 7 read only git history (`cfb ledger-check`), so they also run in CI. Backtest rows rebuilt by a
walk-forward re-run are listed as info, not as an error.

**CI** (`.github/workflows/tests.yml`) runs on every pull request:
- the test suite on Python 3.11;
- a syntax-and-names lint;
- the ledger check.

It is read-only: no secrets, no network calls in the tests, no database.

## 14. Rules, verdicts and the trials ledger

The working rules are in [CLAUDE.md](../CLAUDE.md), adapted from Kitty Research Lab's Agent School (MIT).

- **Rules before data.** An idea goes in `rules/` and is pushed before any outcome it will be judged on is
  looked at. A later change is a dated amendment below "## Amendments"; `cfb audit` now catches an edit above
  that line.
- **One deciding measure.** For spreads, totals and venue contracts it is points past the number. Win-loss and
  units sit beside it.
- **A yardstick for luck.** Every result shows how often a bettor with no edge, at the same prices, does as
  well.
- **Explore, then confirm once.** Too few is a verdict (TOO FEW).
- **Labels.** Every claim is labelled VERIFIED, PARTIAL, UNVERIFIED, BLOCKED or SUPERSEDED.
- **Trials ledger.** Every test, failed ones included, is a line in [reports/trials.csv](../reports/trials.csv).

| Rule | Question | State |
|---|---|---|
| R001 | do live venue picks beat the price paid? | running; needs 1,000 picks |
| R002, R003 | do SP+/FEI beat the close in non-playoff bowls? | read: NO EDGE SHOWN, so those bowls are market-only |
| R004 | do picks beat Kalshi's close? | running, read after the title game |
| R005 | is the model closer than Kalshi's midpoint where they disagree? | running, read after the title game |
| R006 | does any sandbox lane pass the promotion gate? | running, read after the title game |

## 15. News leads

Opt-outs, portal departures, injuries and coaching changes are logged as dated, attributed, read-only leads
in [2026/postseason/leads.md](../2026/postseason/leads.md) (the `bowl-news-leads` skill). A lead never changes
a pick. Using news in the model would need its own rule first.

## Where everything lives

| Path | What |
|---|---|
| `2026/postseason/README.md` | the postseason page: CFP, signals, Kalshi picks with close and CLV, open picks since posting |
| `2026/postseason/kalshi.csv`, `polymarket.csv`, `bets.csv`, `futures.csv` | posted picks, frozen |
| `2026/postseason/sandbox.csv`, `sandbox.md` | paper lanes and the promotion gate |
| `2026/postseason/closes.csv` | closing prices, written once |
| `2026/postseason/kickoffs.csv`, `health.md` | the latest kickoff check and health lights |
| `2026/postseason/venues.md`, `playoff.md`, `dashboard.html` | venue shopping, playoff fair odds, the odds board |
| `data/quotes/2026/` | every quote of every run |
| `data/settlements/kalshi_2026.csv` | Kalshi settlements of the markets we quoted (R005) |
| `rules/`, `reports/trials.csv` | registered rules, every test run |
| `src/cfbmodel/` | `kalshi.py`, `polymarket.py` (pricing, posting); `kickoffs.py`, `closes.py`, `sandbox.py`, `evidence.py`, `venue_score.py`, `health.py`, `ledger_check.py` (new); `review.py`, `audit.py` (checks) |

## Commands

```bash
scripts/gameday.sh 2026          # the whole run, in order
uv run cfb gameday --season 2026 # price, check kickoffs, post, sandbox, closes, grade, health
uv run cfb health --season 2026  # print and rewrite health.md
uv run cfb venue-score --season 2026   # R005 counts (no outcome until the read)
uv run cfb ledger-check          # git only: frozen rows unchanged, rules unedited (CI runs this)
uv run cfb review --season 2026  # the record recomputed, grades against the venues
uv run cfb audit --season 2026   # leaks, timing, ledger
```

## What came from aliu2298/edge-machine, and what did not

[aliu2298/edge-machine](https://github.com/aliu2298/edge-machine) runs many sports lanes on prediction markets
with a sandbox → production promotion process. Its repository has no license, so only ideas were adopted. All
the code here is this repository's own.

**Adopted, adapted to college football and this repository's rules:**
- the sandbox beside production, with promotion only by the owner;
- the promotion gate and its evidence test;
- a score with a fair-lane floor on its error;
- false-discovery control across lanes and a best-of-lanes null;
- blind favourite and underdog baselines on the same contests;
- closing-line value against the venue's own close;
- scoring a source against the venue's midpoint only where they differ by 3 points;
- power arithmetic;
- verified start times before publishing;
- unmatched names listed, never guessed;
- health lights and feed-gap detection;
- append-only ledgers and fingerprinted rules;
- read-only tests on every pull request.

**Not adopted:**
- an always-on server and bots;
- automatic trading (bets here are placed by hand);
- the resting-order fill simulator (picks here buy at the ask and hold; edge-machine's own report found
  buy-and-hold prices honest);
- a public web site;
- its other sports' lanes.

Its retired college football lane ("underdog, +50% sell", −7.1% on 158 bets) was not carried over.
