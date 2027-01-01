# 2026 · Sandbox lanes

Paper picks that run beside the live rule, at the same Kalshi prices on the same games, frozen the first game-day run they appear (rule [R006](../../rules/R006_sandbox_lanes.md)). Nothing here is posted or bought. Every figure is **running, not read**: the lanes are read once, after the title game, and each reads TOO FEW until it has 30 graded picks on 10 games.

Updated Fri Jan 1, 3:43 PM ET. Picks: [sandbox.csv](sandbox.csv); closing prices: [closes.csv](closes.csv).

| Lane | Kind | Picks | Graded | Games | Record | Units | Return per pick | Score | Points past the number | Closing-line value | Closes |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| live (R001) | live | 20 | 16 | 12 | 8–8 | +3.15 | +19.7% | +0.63 | -7.4 ± 8.8 | -2.7¢ ± 5.6 | 16 |
| blend_bowls | rule | 14 | 8 | 6 | 3–5 | -0.24 | -3.0% | -0.05 | -7.9 ± 12.2 | -0.9¢ ± 3.1 | 8 |
| ev_positive | rule | 25 | 15 | 10 | 5–10 | +0.90 | +6.0% | +0.14 | -6.8 ± 7.7 | -0.8¢ ± 2.4 | 15 |
| favourite | baseline | 16 | 10 | 10 | 7–3 | +0.45 | +4.5% | +0.19 | +10.6 ± 12.0 | +0.9¢ ± 2.6 | 10 |
| underdog | baseline | 16 | 10 | 10 | 3–7 | -2.82 | -28.2% | -0.75 | -10.6 ± 12.0 | -1.9¢ ± 2.5 | 10 |

**Return per pick** is units won per unit risked at the ask plus Kalshi's taker fee. **Score** is that return over its standard error, counting a game once and never letting the error fall under a fair lane's at the same prices. **Closing-line value** is Kalshi's mid for our side in the minute before kickoff minus the ask paid (rule [R004](../../rules/R004_closing_line_value.md)).

## The promotion gate

A rule lane may be proposed for the live rule only when every check passes (R006). Passing makes it eligible; the owner decides, and the change is a dated amendment to R001. The live rule is shown against the same gate.

| Lane | return after fees above 0 | evidence test passed | closing-line value 0+ on 20+ closes | beats both baselines on its games | Evidence test is short of | q | Best-of-lanes p |
|---|---|---|---|---|---|---|---|
| live (R001) | ✅ | — | — | — | 30+ picks, score 2+ | 0.52 | 0.51 |
| blend_bowls | — | — | — | — | 30+ picks, 10+ games, both halves up, up without its best game, score 2+ | 0.52 | 0.85 |
| ev_positive | ✅ | — | — | ✅ | 30+ picks, both halves up, up without its best game, score 2+ | 0.52 | 0.76 |

**q** is each lane's false-discovery q-value across the lanes read together (Benjamini-Hochberg); **best-of-lanes p** is how often the best lane of a sandbox where nobody has an edge (every pick winning at the chance its ask implies) scores as well.

Open picks by lane: live (R001) 4, blend_bowls 6, ev_positive 10, favourite 6, underdog 6.
