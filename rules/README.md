# Rules registered before the data

Each file here states one idea so that it can be wrong, and fixes how it will be judged, before any outcome
it is judged on has been looked at. The clock is GitHub's push time for the commit that adds the file (the
repository's activity feed), which this repository does not control. A change after that is a dated
amendment at the bottom of the file, with its reason; it is never a silent edit.

Start from `TEMPLATE.md`. Every run of a rule, whatever the verdict, also gets a line in
`reports/trials.csv`.

| Rule | Idea | Deciding measure | Sample needed | Status |
|---|---|---|---|---|
| [R001](R001_live_venue_picks.md) | Picks posted by the live Kalshi and Polymarket US rule beat the price paid | points past the number | 1,000 graded picks after registration | TOO FEW (registered Dec 28, 2026; amended Dec 29 for R002/R003) |
| [R002](R002_bowl_ratings_spreads.md) | In bowl games, SP+/FEI that disagree with the closing spread know nothing the close does not (opt-outs make them stale) | points past the closing number | 100 bowl picks, 2021-2025 (127 counted) | NO EDGE SHOWN (Dec 29, 2026): bowl spreads now priced from the market alone |
| [R003](R003_bowl_ratings_totals.md) | The same for totals | points past the closing total | 100 bowl picks, 2021-2025 (123 counted) | NO EDGE SHOWN (Dec 29, 2026): bowl totals now priced from the market alone |
| [R004](R004_closing_line_value.md) | Posted venue picks beat the venue's closing price | mean closing-line value (cents) | 30 picks with a close on 10+ games | registered Dec 29, 2026; running, read after the title game |
| [R005](R005_model_vs_venue.md) | Where the model and Kalshi disagree by 3+ points, the model is closer to the result | game-mean log-loss difference | 30 games | registered Dec 29, 2026; running, read after the title game |
| [R006](R006_sandbox_lanes.md) | Sandbox lanes beside the live rule, with a promotion gate | points past the number, per lane | 30 graded picks per lane | registered Dec 29, 2026; running, read after the title game |
