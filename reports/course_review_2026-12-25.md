# What we took from the sports-modeling course (2026-12-25)

Source: [WalrusQuant/sports-modeling-course](https://github.com/WalrusQuant/sports-modeling-course). It has nine
lessons on team ratings:

1. Ratings and win chance.
2. Elo updates.
3. Home edge and rest.
4. Bayesian shrinkage.
5. Margin and total from points.
6. Player ratings.
7. Season simulation.
8. Calibration and log loss.
9. Grading against the de-vigged closing moneyline.

Most of it is already in this model in a stronger form:

- point-in-time, walk-forward backtests;
- margin and total distributions chosen by cover log loss;
- line value (CLV) net of drift.

We tested the four ideas that were missing. Every test is walk-forward, and nothing was tuned on the seasons it is
scored on.

## 1. Grading win chances against the moneyline (lessons 8–9): adopted

`cfb grade` writes `reports/grading_<date>.md`. It covers 3,638 FBS games from 2022–2026, using CFBD closing
moneylines (now stored in `lines.ml_home` / `ml_away`). The moneylines are de-vigged per book (multiplicatively)
and the median taken across books.

| Forecast | Log loss | Gap to moneyline |
|---|---:|---:|
| De-vigged closing moneyline | 0.5382 | — |
| Closing spread through our margin distribution | 0.5382 | +0.0001 |
| Our model (sources blended with the spread) | 0.5386 | +0.0004 ± 0.0009 |
| SP+ and BCF alone | 0.5520 | +0.0139 |
| Home-win rate | 0.6821 | +0.1439 |
| Coin flip | 0.6931 | +0.1550 |

- **Overall:** our spread-to-win conversion is as accurate as the moneyline, and the model does not beat it.
- **Stacking:** fitting the moneyline and the model together on earlier seasons does not reliably beat the moneyline
  alone.
- **By spread:** the conversion overstates underdogs of 3–10.5 points. Those dogs won 36.6% (3–7) and 26.3% (7–10.5).
  The spread-implied chances were 38.1% and 28.0%; the moneyline said 36.9% and 26.9%.

**Change:** Kalshi winner contracts are now priced off the books' de-vigged moneyline (DraftKings, else the
median book). CFBD's other books can lag on upcoming games.

The four moneyline picks posted Dec 22 were priced the old way. None of them clears the bar against DraftKings'
moneyline. They stay in the record as posted, with a note on the postseason page.

## 2. Offense/defense points rating with shrinkage (lessons 4–5): kept as research, not in production

`cfbmodel.sources.points`. It makes the course's points model opponent-adjusted, which a college schedule needs.
Each game gives two least-squares rows (home and away points), with a ridge pull toward last season. The prior is
worth `prior_games` games and is shrunk by `regress`. It was tuned on 2017–2021 only: 8 games and 0.4, best for
totals.

Out of sample (2022–2026, 3,506 FBS games), error in total points:

| Forecast | Total RMSE |
|---|---:|
| Closing total | 15.59 |
| SP+ sheet's early O/U | 15.70 |
| **Points model** | **15.92** |
| SP+ | 16.01 |
| BCF Toys | 16.66 |

- **Accuracy:** it is the most accurate of our three sources on totals.
- **Weight in the blend:** with it added, the fitted weights give it 61–71% of the sources, and the combined
  forecast improves (16.04 → 15.93).
- **Betting rule:** the headline rule (totals at the early number) did not improve.

| Totals at the early number, 2022–2026 | Signals | Record | Units | Closing line toward the bet |
|---|---:|---|---:|---:|
| Current (SP+, BCF) | 422 | 224–193–5 | +10.64 | +0.73 pts |
| With the points model | 356 | 180–173–3 | −9.36 | +0.82 pts |

Line value is slightly better and the record is worse. Both differences are inside the noise: one standard error
on about 400 bets is roughly ±20 units. The line-movement regression gives the points model no significant weight
once SP+ and BCF are in (+0.014 ± 0.013). With no clear gain, it stays out of the production blend.

## 3. Rest, byes and short weeks (lesson 3): no change

This covers 8,318 FBS games, 2014–2026. Rest is the days since a team's previous game; a bye is 13 or more days,
a short week 5 or fewer.

| Effect | Estimate (points) |
|---|---:|
| Bye edge on the final margin | +0.03 ± 0.56 |
| Bye edge on the closing spread | −0.36 ± 0.37 |
| Margin minus closing spread | +0.39 ± 0.42 |
| Margin minus SP+ (2021+) | +1.30 ± 0.62 |

- **The market:** it prices rest. The residual against the close is not significant.
- **SP+:** it may underrate teams coming off a bye. The effect is borderline, and the market already has it.
- **Short weeks:** almost never one-sided (29 games), too few to measure.
- **Totals:** no rest effect on totals either.

## 4. Simulation (lesson 7): not done yet

A Monte Carlo of the College Football Playoff bracket (title odds) would need the bracket's pairings and a rating
for every hypothetical matchup. That is a natural next step.

## What this says about the process

- **Spreads and moneylines:** the model sits on top of the market. Every check (CLV, the alpha fits, this grading)
  says the sources add little to the closing spread or the moneyline.
- **Totals at the early number:** this is the one place with a consistent signal, the closing total moving toward
  the bet.
- **Prediction markets:** edges against the books mostly come from where the model's distribution and the books
  disagree. They need the cross-check now built in for moneylines.
