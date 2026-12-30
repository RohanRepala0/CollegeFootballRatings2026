# 2026 · Sandbox lanes

Paper picks that run beside the live rule, at the same Kalshi prices on the same games, frozen the first game-day run they appear (rule [R006](../../rules/R006_sandbox_lanes.md)). Nothing here is posted or bought. Every figure is **running, not read**: the lanes are read once, after the title game, and each reads TOO FEW until it has 30 graded picks on 10 games.

Updated Wed Dec 30, 8:42 AM ET. Picks: [sandbox.csv](sandbox.csv); closing prices: [closes.csv](closes.csv).

| Lane | Kind | Picks | Graded | Games | Record | Units | Return per pick | Score | Points past the number | Closing-line value | Closes |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| live (R001) | live | 19 | 9 | 6 | 4–5 | +0.80 | +8.9% | +0.19 | -4.9 ± 10.1 | -2.2¢ ± 8.8 | 9 |
| blend_bowls | rule | 10 | 1 | 1 | 0–1 | -1.00 | -100.0% | -0.66 | -2.5 | -1.0¢ | 1 |
| ev_positive | rule | 19 | 3 | 2 | 1–2 | +0.80 | +26.7% | +0.21 | -3.5 ± 26.6 | -1.0¢ ± 0.6 | 3 |
| favourite | baseline | 16 | 2 | 2 | 1–1 | -0.54 | -27.1% | -0.37 | -0.5 ± 44.1 | +0.5¢ ± 2.0 | 2 |
| underdog | baseline | 16 | 2 | 2 | 1–1 | +0.73 | +36.6% | +0.27 | +0.5 ± 44.1 | -1.5¢ ± 2.0 | 2 |

**Return per pick** is units won per unit risked at the ask plus Kalshi's taker fee. **Score** is that return over its standard error, counting a game once and never letting the error fall under a fair lane's at the same prices. **Closing-line value** is Kalshi's mid for our side in the minute before kickoff minus the ask paid (rule [R004](../../rules/R004_closing_line_value.md)).

## The promotion gate

A rule lane may be proposed for the live rule only when every check passes (R006). Passing makes it eligible; the owner decides, and the change is a dated amendment to R001. The live rule is shown against the same gate.

| Lane | return after fees above 0 | evidence test passed | closing-line value 0+ on 20+ closes | beats both baselines on its games | Evidence test is short of | q | Best-of-lanes p |
|---|---|---|---|---|---|---|---|
| live (R001) | ✅ | — | — | — | 30+ picks, 10+ games, both halves up, up without its best game, score 2+ | 0.43 | 0.64 |
| blend_bowls | — | — | — | — | 30+ picks, 10+ games, both halves up, up without its best game, score 2+ | — | 0.86 |
| ev_positive | ✅ | — | — | — | 30+ picks, 10+ games, both halves up, up without its best game, score 2+ | 0.43 | 0.63 |

**q** is each lane's false-discovery q-value across the lanes read together (Benjamini-Hochberg); **best-of-lanes p** is how often the best lane of a sandbox where nobody has an edge (every pick winning at the chance its ask implies) scores as well.

Open picks by lane: live (R001) 10, blend_bowls 9, ev_positive 16, favourite 14, underdog 14.
