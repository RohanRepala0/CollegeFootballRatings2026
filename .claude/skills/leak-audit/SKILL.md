---
name: leak-audit
description: Check that every number in a CFB backtest or live record was knowable before kickoff. Use before fitting, backtesting, adding a data source or feature, changing a parser, or showing a record. Runs `cfb audit` and says how to read it.
---

# Leak and timing audit

Adapted from Kitty Research Lab's Agent School 201, Leakage and Timing (MIT; see `NOTICE.md`).

A backtest is worth something only if every number in it was in hand before the game began. For each row
ask: could I have had this exact value before kickoff? If not, or if you cannot show it, it stays out.

## Run it

```bash
uv run cfb audit --season 2026          # writes reports/audit_<date>.md, exits 1 on an error
```

`scripts/gameday.sh` runs it after every game-day run (`--no-report`). Run it yourself, with the report,
after any change to inputs, parsers, the blend or the backtest.

## The five checks, in order (`src/cfbmodel/audit.py`)

1. **One row per real game.** Same two teams, either way round, same final score per team, starts within
   two days: one game, even under two ids or a shifted start time. Later checks use the de-duplicated games.
2. **Stamped before kickoff.** A projection stamped at or after kickoff never reaches a prediction (blend.py
   drops and logs it). Nearly every stamp on archived SP+ and FEI tabs is inferred from the schedule, not
   recorded, so check 5 is what really guards them. Every live pick must be stamped before kickoff and
   reach GitHub before kickoff: the audit reads GitHub's push times, a clock this repository does not control.
3. **Walk-forward.** The live model is fit on seasons before the one it prices (`data/models/params.json`);
   each backtest season S is fit on seasons < S.
4. **Rolling stats from prior games only.** The live model uses none, so this reads n/a. If you add one
   (Elo, rolling efficiency, the in-house points rating), rebuild it yourself from raw results using only
   games that started before the current one, compare every row, and allow for rounding only.
5. **No input knows the result.** Each input is correlated with what the close missed (actual home margin
   minus the close's expected margin), raw and as its gap from the close. Chance gives about 1/sqrt(n);
   above 4/sqrt(n) is a leak. A shuffled copy of the input must come out near zero, or the pipeline is
   broken. The close's own miss should average near zero with an SD near 15: if not, look for a sign error.

## Reading it

- Every row, never a sample; exact comparisons ("at or after" is not "after").
- Judge an input by the close's miss, not by how well it tracks the final margin. An honest input can be
  strong; a leaked one can look weak.
- A rolling stat that fails check 4 is a window fault, not a result leak. Name the cause.
- Report only what a computation shows. A clean audit is a result: say so and list the checks run.
- A false alarm costs as much as a miss. Do not flag to be safe.
- A check that could not run is BLOCKED, never a pass.
