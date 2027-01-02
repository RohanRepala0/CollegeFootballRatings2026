---
name: register-a-rule
description: Write down a CFB betting or modelling idea before looking at the data that will judge it, then explore once and confirm once. Use whenever someone wants to test an idea, a filter, a new input or a change to the live rule.
---

# Registering a rule before the data

Adapted from Kitty Research Lab's Agent School 101 Lab House Rules (MIT; see `NOTICE.md`).

## Before any outcome is looked at

1. Copy `rules/TEMPLATE.md` to `rules/Rnnn_<short_name>.md` (next free number) and fill every section:
   the idea stated so it can fail, what has already been seen, the data and when each input is known,
   every definition with a number, one deciding measure, how many forms will be tried, the sample needed
   and the verdict table.
2. Add it to the table in `rules/README.md`, commit and push. GitHub's push time is the registration time.
3. Anything changed after that is a dated amendment at the bottom, with the reason.

## Choosing the measure and the sample

- Spreads, totals and venue contracts: points past the number (`cfb review` computes it), with win-loss
  and units beside it. A final margin's SD is about 15 points, so the standard error is about 15/sqrt(n):
  100 picks pin the average to about ±3 points, 1,000 to about ±1. Pick the sample from the edge you
  expect, and say so.
- Forecast quality: log loss against the de-vigged closing moneyline (`cfb grade`).
- Under the sample, the verdict is TOO FEW. Do not read the outcome "just to see".

## Explore, then confirm once

- Split seasons before looking: explore on earlier seasons, confirm on later ones (for 2026 work,
  explore on 2021-2025, confirm on 2026 or later; a half-season split, as in the gap study, also works).
- Give every exploratory step the luck yardstick: the same number of picks at random, many times; how
  often does chance do as well? And a leak control: random labels must score near zero.
- Carry one form forward. Run the confirm step once. Do not rerun it with a new measure because the
  first answer was close, and do not revive a failed idea with a new measure.

## Afterwards

- Record every departure from the rule file, including ones that did not change the answer.
- If your guess was wrong, write the guess and the result side by side.
- Add a line to `reports/trials.csv` for every run, whatever the verdict. "Nothing here" is a result.
