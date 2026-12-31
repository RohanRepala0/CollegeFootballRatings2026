# 2026 · Sandbox lanes

Paper picks that run beside the live rule, at the same Kalshi prices on the same games, frozen the first game-day run they appear (rule [R006](../../rules/R006_sandbox_lanes.md)). Nothing here is posted or bought. Every figure is **running, not read**: the lanes are read once, after the title game, and each reads TOO FEW until it has 30 graded picks on 10 games.

Updated Thu Dec 31, 3:41 PM ET. Picks: [sandbox.csv](sandbox.csv); closing prices: [closes.csv](closes.csv).

| Lane | Kind | Picks | Graded | Games | Record | Units | Return per pick | Score | Points past the number | Closing-line value | Closes |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| live (R001) | live | 19 | 13 | 9 | 6–7 | +1.88 | +14.4% | +0.40 | -8.0 ± 9.7 | -2.5¢ ± 6.0 | 14 |
| blend_bowls | rule | 11 | 6 | 4 | 2–4 | -0.52 | -8.7% | -0.12 | -6.5 ± 13.6 | +0.1¢ ± 2.6 | 7 |
| ev_positive | rule | 21 | 9 | 6 | 3–6 | +0.95 | +10.6% | +0.16 | -5.5 ± 11.2 | +0.1¢ ± 1.8 | 10 |
| favourite | baseline | 16 | 6 | 6 | 3–3 | -1.39 | -23.2% | -0.65 | +8.2 ± 19.3 | -0.5¢ ± 2.5 | 7 |
| underdog | baseline | 16 | 6 | 6 | 3–3 | +1.18 | +19.7% | +0.36 | -8.2 ± 19.3 | -0.5¢ ± 2.3 | 7 |

**Return per pick** is units won per unit risked at the ask plus Kalshi's taker fee. **Score** is that return over its standard error, counting a game once and never letting the error fall under a fair lane's at the same prices. **Closing-line value** is Kalshi's mid for our side in the minute before kickoff minus the ask paid (rule [R004](../../rules/R004_closing_line_value.md)).

## The promotion gate

A rule lane may be proposed for the live rule only when every check passes (R006). Passing makes it eligible; the owner decides, and the change is a dated amendment to R001. The live rule is shown against the same gate.

| Lane | return after fees above 0 | evidence test passed | closing-line value 0+ on 20+ closes | beats both baselines on its games | Evidence test is short of | q | Best-of-lanes p |
|---|---|---|---|---|---|---|---|
| live (R001) | ✅ | — | — | — | 30+ picks, 10+ games, both halves up, up without its best game, score 2+ | 0.54 | 0.67 |
| blend_bowls | — | — | — | — | 30+ picks, 10+ games, both halves up, up without its best game, score 2+ | 0.54 | 0.89 |
| ev_positive | ✅ | — | — | — | 30+ picks, 10+ games, both halves up, up without its best game, score 2+ | 0.54 | 0.74 |

**q** is each lane's false-discovery q-value across the lanes read together (Benjamini-Hochberg); **best-of-lanes p** is how often the best lane of a sandbox where nobody has an edge (every pick winning at the chance its ask implies) scores as well.

Open picks by lane: live (R001) 6, blend_bowls 5, ev_positive 12, favourite 10, underdog 10.
