# 2026 · Sandbox lanes

Paper picks that run beside the live rule, at the same Kalshi prices on the same games, frozen the first game-day run they appear (rule [R006](../../rules/R006_sandbox_lanes.md)). Nothing here is posted or bought. Every figure is **running, not read**: the lanes are read once, after the title game, and each reads TOO FEW until it has 30 graded picks on 10 games.

Updated Tue Dec 29, 3:42 PM ET. Picks: [sandbox.csv](sandbox.csv); closing prices: [closes.csv](closes.csv).

| Lane | Kind | Picks | Graded | Games | Record | Units | Return per pick | Score | Points past the number | Closing-line value | Closes |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| live (R001) | live | 19 | 7 | 5 | 2–5 | -2.00 | -28.6% | -0.61 | -8.9 ± 11.0 | -4.1¢ ± 10.4 | 7 |
| blend_bowls | rule | 8 | 0 | 0 | 0–0 | +0.00 | — | — | — | — | 0 |
| ev_positive | rule | 18 | 0 | 0 | 0–0 | +0.00 | — | — | — | — | 0 |
| favourite | baseline | 15 | 0 | 0 | 0–0 | +0.00 | — | — | — | — | 0 |
| underdog | baseline | 15 | 0 | 0 | 0–0 | +0.00 | — | — | — | — | 0 |

**Return per pick** is units won per unit risked at the ask plus Kalshi's taker fee. **Score** is that return over its standard error, counting a game once and never letting the error fall under a fair lane's at the same prices. **Closing-line value** is Kalshi's mid for our side in the minute before kickoff minus the ask paid (rule [R004](../../rules/R004_closing_line_value.md)).

## The promotion gate

A rule lane may be proposed for the live rule only when every check passes (R006). Passing makes it eligible; the owner decides, and the change is a dated amendment to R001. The live rule is shown against the same gate.

| Lane | return after fees above 0 | evidence test passed | closing-line value 0+ on 20+ closes | beats both baselines on its games | Evidence test is short of | q | Best-of-lanes p |
|---|---|---|---|---|---|---|---|
| live (R001) | — | — | — | — | 30+ picks, 10+ games, both halves up, up without its best game, score 2+ | 0.71 | 0.64 |
| blend_bowls | — | — | — | — | no graded picks | — | — |
| ev_positive | — | — | — | — | no graded picks | — | — |

**q** is each lane's false-discovery q-value across the lanes read together (Benjamini-Hochberg); **best-of-lanes p** is how often the best lane of a sandbox where nobody has an edge (every pick winning at the chance its ask implies) scores as well.

Open picks by lane: live (R001) 12, blend_bowls 8, ev_positive 18, favourite 15, underdog 15.
