# 2026 · Sandbox lanes

Paper picks that run beside the live rule, at the same Kalshi prices on the same games, frozen the first game-day run they appear (rule [R006](../../rules/R006_sandbox_lanes.md)). Nothing here is posted or bought. Every figure is **running, not read**: the lanes are read once, after the title game, and each reads TOO FEW until it has 30 graded picks on 10 games.

Updated Sat Jan 2, 8:42 AM ET. Picks: [sandbox.csv](sandbox.csv); closing prices: [closes.csv](closes.csv).

| Lane | Kind | Picks | Graded | Games | Record | Units | Return per pick | Score | Points past the number | Closing-line value | Closes |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| live (R001) | live | 20 | 17 | 13 | 8–9 | +2.15 | +12.6% | +0.42 | -7.2 ± 8.3 | -1.4¢ ± 5.1 | 19 |
| blend_bowls | rule | 14 | 9 | 7 | 3–6 | -1.24 | -13.7% | -0.26 | -7.6 ± 10.8 | +1.0¢ ± 4.3 | 10 |
| ev_positive | rule | 27 | 17 | 11 | 5–12 | -1.10 | -6.5% | -0.17 | -6.5 ± 6.8 | +0.2¢ ± 2.8 | 19 |
| favourite | baseline | 17 | 11 | 11 | 8–3 | +0.59 | +5.4% | +0.25 | +11.1 ± 10.9 | +1.1¢ ± 2.2 | 12 |
| underdog | baseline | 17 | 11 | 11 | 3–8 | -3.82 | -34.7% | -0.97 | -11.1 ± 10.9 | -2.0¢ ± 2.1 | 12 |

**Return per pick** is units won per unit risked at the ask plus Kalshi's taker fee. **Score** is that return over its standard error, counting a game once and never letting the error fall under a fair lane's at the same prices. **Closing-line value** is Kalshi's mid for our side in the minute before kickoff minus the ask paid (rule [R004](../../rules/R004_closing_line_value.md)).

## The promotion gate

A rule lane may be proposed for the live rule only when every check passes (R006). Passing makes it eligible; the owner decides, and the change is a dated amendment to R001. The live rule is shown against the same gate.

| Lane | return after fees above 0 | evidence test passed | closing-line value 0+ on 20+ closes | beats both baselines on its games | Evidence test is short of | q | Best-of-lanes p |
|---|---|---|---|---|---|---|---|
| live (R001) | ✅ | — | — | — | 30+ picks, up without its best game, score 2+ | 0.60 | 0.63 |
| blend_bowls | — | — | — | — | 30+ picks, 10+ games, both halves up, up without its best game, score 2+ | 0.60 | 0.92 |
| ev_positive | — | — | — | — | 30+ picks, both halves up, up without its best game, score 2+ | 0.60 | 0.89 |

**q** is each lane's false-discovery q-value across the lanes read together (Benjamini-Hochberg); **best-of-lanes p** is how often the best lane of a sandbox where nobody has an edge (every pick winning at the chance its ask implies) scores as well.

Open picks by lane: live (R001) 3, blend_bowls 5, ev_positive 10, favourite 6, underdog 6.
