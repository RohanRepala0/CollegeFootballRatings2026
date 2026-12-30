# 2026 · Sandbox lanes

Paper picks that run beside the live rule, at the same Kalshi prices on the same games, frozen the first game-day run they appear (rule [R006](../../rules/R006_sandbox_lanes.md)). Nothing here is posted or bought. Every figure is **running, not read**: the lanes are read once, after the title game, and each reads TOO FEW until it has 30 graded picks on 10 games.

Updated Wed Dec 30, 3:42 PM ET. Picks: [sandbox.csv](sandbox.csv); closing prices: [closes.csv](closes.csv).

| Lane | Kind | Picks | Graded | Games | Record | Units | Return per pick | Score | Points past the number | Closing-line value | Closes |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|
| live (R001) | live | 19 | 10 | 7 | 4–6 | -0.20 | -2.0% | -0.05 | -8.8 ± 11.9 | -2.7¢ ± 7.5 | 11 |
| blend_bowls | rule | 11 | 2 | 2 | 0–2 | -2.00 | -100.0% | -1.01 | -18.5 ± 31.4 | -0.9¢ ± 1.8 | 4 |
| ev_positive | rule | 20 | 4 | 3 | 1–3 | -0.20 | -5.0% | -0.05 | -11.2 ± 24.2 | -0.4¢ ± 2.5 | 6 |
| favourite | baseline | 16 | 3 | 3 | 2–1 | -0.32 | -10.8% | -0.24 | +14.3 ± 38.6 | -0.3¢ ± 3.8 | 4 |
| underdog | baseline | 16 | 3 | 3 | 1–2 | -0.27 | -8.9% | -0.10 | -14.3 ± 38.6 | -0.5¢ ± 3.5 | 4 |

**Return per pick** is units won per unit risked at the ask plus Kalshi's taker fee. **Score** is that return over its standard error, counting a game once and never letting the error fall under a fair lane's at the same prices. **Closing-line value** is Kalshi's mid for our side in the minute before kickoff minus the ask paid (rule [R004](../../rules/R004_closing_line_value.md)).

## The promotion gate

A rule lane may be proposed for the live rule only when every check passes (R006). Passing makes it eligible; the owner decides, and the change is a dated amendment to R001. The live rule is shown against the same gate.

| Lane | return after fees above 0 | evidence test passed | closing-line value 0+ on 20+ closes | beats both baselines on its games | Evidence test is short of | q | Best-of-lanes p |
|---|---|---|---|---|---|---|---|
| live (R001) | — | — | — | — | 30+ picks, 10+ games, both halves up, up without its best game, score 2+ | 0.75 | 0.85 |
| blend_bowls | — | — | — | — | 30+ picks, 10+ games, both halves up, up without its best game, score 2+ | 0.75 | 1.00 |
| ev_positive | — | — | — | ✅ | 30+ picks, 10+ games, both halves up, up without its best game, score 2+ | 0.75 | 0.86 |

**q** is each lane's false-discovery q-value across the lanes read together (Benjamini-Hochberg); **best-of-lanes p** is how often the best lane of a sandbox where nobody has an edge (every pick winning at the chance its ask implies) scores as well.

Open picks by lane: live (R001) 9, blend_bowls 9, ev_positive 16, favourite 13, underdog 13.
