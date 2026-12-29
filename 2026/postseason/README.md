# 2026 · Postseason

Bowls and the College Football Playoff. Games that had not kicked off when they were first written here are **live** (posted before kickoff); games that had already started are **backtest** (same rules, model fit on seasons before 2026). Rows are frozen once written; new games are added as their matchups are set.

## College Football Playoff

Model = SP+ (and BCF Toys FEI when posted) blended with the betting market. Win % is the favorite's chance to win outright. A pick is listed only when it clears the +2% EV bar; otherwise the model agrees with the market.

| Round | Kickoff | Game | Line | Model | Win % | O/U → model total | Pick | Result |
|---|---|---|---|---|---:|---|---|---|
| First round | Fri Dec 18, 8:00 PM ET | Indiana at BYU | BYU −1.5 | BYU by 1.4 | 52% BYU | 43.5 → 44.3 | — | Indiana 21, BYU 31 |
| First round | Sat Dec 19, 12:00 PM ET | Iowa at Tennessee | Tennessee −3.5 | Tennessee by 3.6 | 61% Tennessee | 36.5 → 37.6 | **Over 36.5** (backtest, EV +5.6%) | Iowa 25, Tennessee 24 · ✅ |
| First round | Sat Dec 19, 3:30 PM ET | Boise State at Texas | Texas −19.5 | Texas by 18.9 | 88% Texas | 51.5 → 52.0 | — | Boise State 18, Texas 44 |
| First round | Sat Dec 19, 7:30 PM ET | Texas Tech at Miami | Miami −8.5 | Miami by 8.5 | 72% Miami | 64.5 → 63.3 | — | Texas Tech 33, Miami 35 |
| Quarterfinal · Vrbo Fiesta Bowl | Wed Dec 30, 7:30 PM ET | Miami vs Utah | Miami −1 | Miami by 0.9 | 51% Miami | 59.5 → 59.6 | — | pending |
| Quarterfinal · Goodyear Cotton Bowl Classic | Fri Jan 1, 12:00 PM ET | Iowa vs Notre Dame | Notre Dame −9.5 | Notre Dame by 9.1 | 74% Notre Dame | 43.5 → 44.5 | **Over 43.5** (live, EV +3.0%) | pending |
| Quarterfinal · Chick-fil-A Peach Bowl | Fri Jan 1, 4:00 PM ET | BYU vs Georgia | Georgia −17.5 | Georgia by 17.2 | 86% Georgia | 49.5 → 49.6 | — | pending |
| Quarterfinal · Rose Bowl | Fri Jan 1, 8:00 PM ET | Texas vs Wake Forest | Texas −3 | Texas by 3.1 | 58% Texas | 51.5 → 51.3 | — | pending |

Fair odds for every round, every possible title game and the title, next to Kalshi's futures: [playoff.md](playoff.md), with an interactive odds-and-edges board in [dashboard.html](dashboard.html) and posted futures in [futures.csv](futures.csv) (`cfb bracket`). Each winner price shopped across Kalshi and Polymarket US: [venues.md](venues.md), with Polymarket US picks in [polymarket.csv](polymarket.csv) (`cfb venues`). Paper lanes at the same Kalshi prices, read with the promotion gate: [sandbox.md](sandbox.md). Closing prices: [closes.csv](closes.csv). Each run's checks: [health.md](health.md) and [kickoffs.csv](kickoffs.csv) (a pick is posted only on a kickoff ESPN confirms). How every step works: [docs/PROCESS.md](../../docs/PROCESS.md).

## Signals

1 unit each. Totals at −110 at the O/U in SP+'s postseason sheet (posted by Dec 10); spreads at the listed book's current number. **Now** is the best current number at your books (DraftKings via CFBD) when the row was written and the same bet's EV there: the record grades every signal at its listed number, but below +2% the early-number edge was already gone.

| Kickoff | Game | Bowl | Bet | Rule | EV | Now | Status | Result |
|---|---|---|---|---|---:|---|---|---|
| Sat Dec 19, 12:00 PM ET | Iowa at Tennessee | First round | **Over 36.5** | Totals, early number | +5.6% | — | backtest | ✅ W (+0.91) · Iowa 25, Tennessee 24 |
| Wed Dec 23, 7:30 PM ET | Stanford vs Oregon State | San Diego County Credit Union Poinsettia Bowl | **Under 65.5** | Totals, early number | +2.6% | DraftKings 64.5 · -2.7% | live | ❌ L (-1.00) · Stanford 50, Oregon State 35 |
| Sat Dec 26, 12:00 PM ET | Virginia vs Northwestern | Bad Boy Mowers Pinstripe Bowl | **Over 42.5** | Totals, early number | +3.7% | DraftKings 42.5 · -0.1% | live | ❌ L (-1.00) · Virginia 14, Northwestern 20 |
| Mon Dec 28, 2:00 PM ET | Army vs Virginia Tech | Freedom Mortgage Military Bowl | **Over 50.5** | Totals, early number | +3.5% | DraftKings 49.5 · -1.4% | live | ✅ W (+0.91) · Army 34, Virginia Tech 18 |
| Wed Dec 30, 11:30 AM ET | Louisville vs Auburn | TaxSlayer Gator Bowl | **Louisville +7.5 (draftkings (CFBD line))** | Spreads, your book now | +3.9% | DraftKings 7.5 · +3.9% | live | pending |
| Fri Jan 1, 12:00 PM ET | Iowa vs Notre Dame | Quarterfinal · Goodyear Cotton Bowl Classic | **Over 43.5** | Totals, early number | +3.0% | DraftKings 43.5 · +0.1% | live | pending |
| Sat Jan 2, 7:30 PM ET | Iowa State vs LSU | AutoZone Liberty Bowl | **LSU −7 (draftkings (CFBD line))** | Spreads, your book now | +2.3% | DraftKings -7 · +2.3% | live | pending |

**Live:** 1–2, -1.09 units. **Backtest:** 1–0, +0.91 units.

## Kalshi picks

Contracts on Kalshi whose ask is below the model's probability by at least 1.5 points and +2% EV after Kalshi's taker fee (0.07 × p × (1 − p) per contract), with at least 50 contracts offered at that price; at most one margin and one total pick per game. The model is the sportsbook consensus blended with the sources, so an edge here mostly means Kalshi prices the game differently from the books. Graded at the price posted, 1 unit risked per pick. Not backtested on Kalshi's own price history.

| Kickoff | Game | Bet | Kalshi contract | Ask | Model | EV | Posted | Close | CLV | Result |
|---|---|---|---|---:|---:|---:|---|---:|---:|---|
| Tue Dec 22, 8:30 PM ET | Arizona State vs Washington | **Arizona State to win** | NO on 'Washington' | 23¢ | 26.3% | +8.6% | Tue Dec 22, 7:10 PM ET | 23.5¢ | +0.5¢ | ❌ L (-1.00) · Arizona State 23, Washington 41 |
| Wed Dec 23, 7:30 PM ET | Stanford vs Oregon State | **Under 54.5** | NO on 'Over 54.5 points' | 26¢ | 30.0% | +9.8% | Tue Dec 22, 7:10 PM ET | 22.5¢ | -3.5¢ | ❌ L (-1.00) · Stanford 50, Oregon State 35 |
| Sat Dec 26, 12:00 PM ET | Virginia vs Northwestern | **Over 43.5** | YES on 'Over 43.5 points' | 45¢ | 50.0% | +6.9% | Thu Dec 24, 10:57 PM ET | 61.5¢ | +16.5¢ | ❌ L (-1.00) · Virginia 14, Northwestern 20 |
| Sat Dec 26, 12:00 PM ET | Virginia vs Northwestern | **Northwestern -11.5** | YES on 'Northwestern wins by over 11.5 points' | 21¢ | 24.1% | +8.7% | Thu Dec 24, 10:57 PM ET | 18.0¢ | -3.0¢ | ❌ L (-1.00) · Virginia 14, Northwestern 20 |
| Sat Dec 26, 5:30 PM ET | Marshall vs Central Michigan | **Over 49.5** | YES on 'Over 49.5 points' | 34¢ | 37.2% | +4.7% | Sat Dec 26, 8:42 AM ET | 32.5¢ | -1.5¢ | ✅ W (+1.81) · Marshall 41, Central Michigan 24 |
| Mon Dec 28, 2:00 PM ET | Army vs Virginia Tech | **Virginia Tech to win** | YES on 'Virginia Tech' | 53¢ | 56.7% | +3.5% | Sat Dec 26, 8:42 AM ET | 37.5¢ | -15.5¢ | ❌ L (-1.00) · Army 34, Virginia Tech 18 |
| Mon Dec 28, 2:00 PM ET | Army vs Virginia Tech | **Over 50.5** | YES on 'Over 50.5 points' | 44¢ | 48.4% | +5.8% | Sat Dec 26, 8:42 AM ET | 21.5¢ | -22.5¢ | ✅ W (+1.19) · Army 34, Virginia Tech 18 |
| Tue Dec 29, 9:00 PM ET | Houston vs Oregon | **Under 56.5** | NO on 'Over 56.5 points' | 41¢ | 45.4% | +6.4% | Sat Dec 26, 3:41 PM ET | — | — | pending |
| Tue Dec 29, 9:00 PM ET | Houston vs Oregon | **Oregon -6.5** | YES on 'Oregon wins by over 6.5 points' | 39¢ | 43.3% | +6.6% | Sun Dec 27, 8:42 AM ET | — | — | pending |
| Wed Dec 30, 11:30 AM ET | Louisville vs Auburn | **Louisville to win** | NO on 'Auburn' | 29¢ | 31.9% | +5.0% | Tue Dec 22, 7:13 PM ET | — | — | pending |
| Wed Dec 30, 3:00 PM ET | Penn State vs Kentucky | **Penn State to win** | NO on 'Kentucky' | 41¢ | 44.9% | +5.2% | Tue Dec 22, 7:10 PM ET | — | — | pending |
| Wed Dec 30, 7:30 PM ET | Miami vs Utah | **Under 54.5** | NO on 'Over 54.5 points' | 35¢ | 38.5% | +5.3% | Sat Dec 26, 8:42 AM ET | — | — | pending |
| Wed Dec 30, 7:30 PM ET | Miami vs Utah | **Miami -6.5** | YES on 'Miami (FL) wins by over 6.5 points' | 32¢ | 35.3% | +5.2% | Mon Dec 28, 8:42 AM ET | — | — | pending |
| Thu Dec 31, 2:00 PM ET | SMU vs UCLA | **SMU to win** | NO on 'UCLA' | 27¢ | 31.9% | +12.4% | Mon Dec 28, 3:42 PM ET | — | — | pending |
| Thu Dec 31, 3:45 PM ET | USC vs Ole Miss | **Under 61.5** | NO on 'Over 61.5 points' | 41¢ | 48.3% | +13.2% | Sat Dec 26, 3:41 PM ET | — | — | pending |
| Fri Jan 1, 12:00 PM ET | Iowa vs Notre Dame | **Over 42.5** | YES on 'Over 42.5 points' | 50¢ | 54.7% | +5.8% | Tue Dec 22, 7:10 PM ET | — | — | pending |
| Fri Jan 1, 8:00 PM ET | Texas vs Wake Forest | **Wake Forest -2.5** | YES on 'Wake Forest wins by over 2.5 points' | 35¢ | 40.4% | +10.4% | Sun Dec 27, 8:42 AM ET | — | — | pending |
| Fri Jan 1, 8:00 PM ET | Texas vs Wake Forest | **Over 51.5** | YES on 'Over 51.5 points' | 30¢ | 35.0% | +11.4% | Tue Dec 29, 8:42 AM ET | — | — | pending |
| Sat Jan 2, 12:00 PM ET | Oklahoma vs Wisconsin | **Wisconsin to win** | YES on 'Wisconsin' | 41¢ | 44.8% | +4.9% | Tue Dec 22, 7:10 PM ET | — | — | pending |

**Kalshi picks:** 2–5, -2.00 units

**Closing-line value** (rule [R004](../../rules/R004_closing_line_value.md); running, not read: TOO FEW until 30 picks with a close on 10 games): 7 picks on 5 games, mean -4.1¢ ± 10.4¢; 2 of 7 beat the close. **Close** is Kalshi's mid for our side in the minute before kickoff; **CLV** is the close minus the ask paid. Paper lanes run beside these picks at the same prices: [sandbox.md](sandbox.md).

Re-check (Dec 25): the 4 moneyline picks above were priced off the spread through the model's margin distribution. Graded walk-forward 2022–2026, that conversion overstates 3–10.5 point underdogs by about 1.5 points, and against DraftKings' de-vigged moneyline none of these clears the bar. Winner contracts are now priced off the books' moneyline. These stay in the record as posted.

## Open venue picks since posting

Each open pick next to the venue's latest quote for the same contract, saved by the run that wrote this page. A posted pick is never changed: this only shows whether the market has moved since. **Check news** marks a fair value down 5 points or more, the size of move an opt-out or injury makes; see [leads.md](leads.md). Since Dec 29 non-playoff bowl spreads and totals are priced from the market alone (rules R002 and R003), so on those part of a change can be the method, not news.

| Kickoff | Game | Venue | Bet | Posted: ask · fair | Latest: ask · fair | Fair since posting | |
|---|---|---|---|---:|---:|---:|---|
| Tue Dec 29, 9:00 PM ET | Houston vs Oregon | Kalshi | **Under 56.5** | 41¢ · 45.4% | 40¢ · 41.8% | -3.6 pts |  |
| Tue Dec 29, 9:00 PM ET | Houston vs Oregon | Kalshi | **Oregon -6.5** | 39¢ · 43.3% | 48¢ · 46.3% | +2.9 pts |  |
| Wed Dec 30, 11:30 AM ET | Louisville vs Auburn | Kalshi | **Louisville to win** | 29¢ · 31.9% | 20¢ · 19.2% | -12.8 pts | **Check news** |
| Wed Dec 30, 3:00 PM ET | Penn State vs Kentucky | Kalshi | **Penn State to win** | 41¢ · 44.9% | 40¢ · 38.6% | -6.3 pts | **Check news** |
| Wed Dec 30, 7:30 PM ET | Miami vs Utah | Kalshi | **Under 54.5** | 35¢ · 38.5% | 31¢ · 33.1% | -5.4 pts | **Check news** |
| Wed Dec 30, 7:30 PM ET | Miami vs Utah | Kalshi | **Miami -6.5** | 32¢ · 35.3% | 33¢ · 33.8% | -1.5 pts |  |
| Thu Dec 31, 2:00 PM ET | SMU vs UCLA | Kalshi | **SMU to win** | 27¢ · 31.9% | 26¢ · 30.9% | -1.0 pts |  |
| Thu Dec 31, 2:00 PM ET | SMU vs UCLA | Polymarket US | **SMU to win** | 27¢ · 31.9% | 26¢ · 30.9% | -1.0 pts |  |
| Thu Dec 31, 3:45 PM ET | USC vs Ole Miss | Kalshi | **Under 61.5** | 41¢ · 48.3% | 35¢ · 39.0% | -9.4 pts | **Check news** |
| Fri Jan 1, 12:00 PM ET | Iowa vs Notre Dame | Kalshi | **Over 42.5** | 50¢ · 54.7% | 54¢ · 54.1% | -0.6 pts |  |
| Fri Jan 1, 8:00 PM ET | Texas vs Wake Forest | Kalshi | **Wake Forest -2.5** | 35¢ · 40.4% | 36¢ · 37.6% | -2.8 pts |  |
| Fri Jan 1, 8:00 PM ET | Texas vs Wake Forest | Kalshi | **Over 51.5** | 30¢ · 35.0% | 27¢ · 32.6% | -2.5 pts |  |
| Sat Jan 2, 12:00 PM ET | Oklahoma vs Wisconsin | Kalshi | **Wisconsin to win** | 41¢ · 44.8% | 45¢ · 44.6% | -0.1 pts |  |

## The same rules in past bowls and playoffs, 2022–2025

Walk-forward: each season's bowls scored by a model fit only on earlier seasons. Small samples: read them as a sanity check, not as an edge.

| Rule | Signals | Record | Units | Line value |
|---|---:|---|---:|---:|
| Totals, early number (headline) | 18 | 12–6 | +4.91 | +2.62 pts |
| Totals, closing number | 12 | 5–6–1 | -1.45 | — |
| Spreads, closing number | 17 | 10–7 | +2.09 | — |
| Spreads, early number | 2 | 0–2 | -2.00 | -1.00 pts |

## Ratings

Every postseason game's line, model line and win probability: [ratings.md](ratings.md) · [ratings.csv](ratings.csv) (44 games).
