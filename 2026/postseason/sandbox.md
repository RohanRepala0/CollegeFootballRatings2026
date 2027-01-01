# 2026 · Sandbox lanes

Paper picks that run beside the live rule, at the same Kalshi prices on the same games, frozen the first game-day run they appear (rule [R006](../../rules/R006_sandbox_lanes.md)). Nothing here is posted or bought. Every figure is **running, not read**: the lanes are read once, after the title game, and each reads TOO FEW until it has 30 graded picks on 10 games.

Updated Fri Jan 1, 8:42 AM ET. Picks: [sandbox.csv](sandbox.csv); closing prices: [closes.csv](closes.csv).

| Lane | Kind | Picks | Graded | Games | Record | Units | Return per pick | Score | Points past the number | Closing-line value | Closes |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| live (R001) | live | 19 | 15 | 11 | 7–8 | +2.22 | +14.8% | +0.45 | -8.7 ± 9.0 | -3.3¢ ± 5.8 | 15 |
| blend_bowls | rule | 12 | 8 | 6 | 3–5 | -0.24 | -3.0% | -0.05 | -7.9 ± 12.2 | -0.9¢ ± 3.1 | 8 |
| ev_positive | rule | 24 | 13 | 9 | 4–9 | -0.76 | -5.8% | -0.12 | -7.2 ± 8.8 | -1.0¢ ± 2.7 | 13 |
| favourite | baseline | 16 | 9 | 9 | 6–3 | +0.19 | +2.1% | +0.08 | +10.3 ± 13.4 | +0.9¢ ± 2.9 | 9 |
| underdog | baseline | 16 | 9 | 9 | 3–6 | -1.82 | -20.2% | -0.50 | -10.3 ± 13.4 | -1.9¢ ± 2.8 | 9 |

**Return per pick** is units won per unit risked at the ask plus Kalshi's taker fee. **Score** is that return over its standard error, counting a game once and never letting the error fall under a fair lane's at the same prices. **Closing-line value** is Kalshi's mid for our side in the minute before kickoff minus the ask paid (rule [R004](../../rules/R004_closing_line_value.md)).

## The promotion gate

A rule lane may be proposed for the live rule only when every check passes (R006). Passing makes it eligible; the owner decides, and the change is a dated amendment to R001. The live rule is shown against the same gate.

| Lane | return after fees above 0 | evidence test passed | closing-line value 0+ on 20+ closes | beats both baselines on its games | Evidence test is short of | q | Best-of-lanes p |
|---|---|---|---|---|---|---|---|
| live (R001) | ✅ | — | — | — | 30+ picks, both halves up, up without its best game, score 2+ | 0.55 | 0.62 |
| blend_bowls | — | — | — | — | 30+ picks, 10+ games, both halves up, up without its best game, score 2+ | 0.55 | 0.87 |
| ev_positive | — | — | — | — | 30+ picks, 10+ games, both halves up, up without its best game, score 2+ | 0.55 | 0.88 |

**q** is each lane's false-discovery q-value across the lanes read together (Benjamini-Hochberg); **best-of-lanes p** is how often the best lane of a sandbox where nobody has an edge (every pick winning at the chance its ask implies) scores as well.

Open picks by lane: live (R001) 4, blend_bowls 4, ev_positive 11, favourite 7, underdog 7.
