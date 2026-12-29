"""How much a small record shows: errors that count a game once, a floor for lucky streaks, the evidence test,
and checks for many lanes read together.

The ideas come from aliu2298/edge-machine's false-discovery check and promotion gate (credited in
`docs/PROCESS.md`); the code here is this repository's own.

- A game is one outcome. Two picks on one game (a margin and a total, or the same pick on two venues) move
  together, so the standard error is the larger of the plain one and the one that clusters by game.
- The fair floor. A contract that pays w units on a win and costs 1 on a loss is fair at a win chance of
  1 / (1 + w), where one pick's return has variance w. A lane of favourites that has not lost yet shows almost
  no spread in its own results; its error is never allowed under the spread a fair lane of the same prices has.
- The evidence test (rule R006's gate): 30 or more graded picks on 10 or more games, up in both the earlier and
  the later half of its games, up without its single best game, and a score of 2 or more.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy import stats

GATE = {"picks": 30, "games": 10, "score": 2.0}


def mean_se(values, clusters, win_payout=None) -> tuple[float, float]:
    """(mean, standard error): the largest of the plain error, the game-clustered error and, when the win
    payouts are given, the error of a fair lane at the same prices."""
    x = np.asarray(values, dtype=float)
    n = len(x)
    if n == 0:
        return np.nan, np.nan
    m = float(x.mean())
    plain = float(x.var(ddof=1)) / n if n > 1 else 0.0
    sums = pd.Series(x - m).groupby(np.asarray(clusters)).sum().to_numpy()
    clustered = float((sums ** 2).sum()) / n ** 2
    floor = 0.0
    if win_payout is not None:
        w = np.asarray(win_payout, dtype=float)
        wins = w[x > 0]
        floor = float(wins.mean()) / n if len(wins) else float(np.nanmean(w)) / n
    return m, math.sqrt(max(plain, clustered, floor))


def score(values, clusters, win_payout=None) -> float:
    m, se = mean_se(values, clusters, win_payout)
    return m / se if se and se > 1e-12 else np.nan


def evidence(df: pd.DataFrame, value: str = "units", game: str = "game_id", when: str = "kickoff",
             payout: str | None = "payout") -> dict:
    """One lane's read on its graded picks: picks, games, mean and error, score, both halves (games in kickoff
    order), the mean without its best game, and the evidence test's checks."""
    g = df[df[value].notna()]
    out = {"picks": len(g), "games": int(g[game].nunique()) if len(g) else 0, "mean": np.nan, "se": np.nan,
           "score": np.nan, "first_half": np.nan, "second_half": np.nan, "without_best": np.nan, "checks": {}}
    if g.empty:
        return out
    pay = g[payout] if payout and payout in g else None
    m, se = mean_se(g[value], g[game], pay)
    out.update(mean=m, se=se, score=m / se if se > 1e-12 else np.nan)
    order = (g.groupby(game)[when].min().sort_values().index.tolist() if when in g
             else sorted(g[game].unique().tolist()))
    k = len(order) // 2
    if k:
        first, second = set(order[:k]), set(order[k:])
        out["first_half"] = float(g[g[game].isin(first)][value].mean())
        out["second_half"] = float(g[g[game].isin(second)][value].mean())
    by_game = g.groupby(game)[value].sum()
    if len(by_game) > 1:
        best = by_game.idxmax()
        out["without_best"] = float(g[g[game] != best][value].mean())
    out["checks"] = {
        f"{GATE['picks']}+ picks": out["picks"] >= GATE["picks"],
        f"{GATE['games']}+ games": out["games"] >= GATE["games"],
        "both halves up": bool(out["first_half"] > 0 and out["second_half"] > 0),
        "up without its best game": bool(out["without_best"] > 0),
        f"score {GATE['score']:g}+": bool(out["score"] >= GATE["score"]),
    }
    return out


def passes(ev: dict) -> bool:
    return bool(ev["checks"]) and all(ev["checks"].values())


def one_sided_p(t: float, games: int) -> float:
    """Chance of a score this high with no edge: Student t on games - 1 degrees of freedom (few games, fat tails)."""
    if t is None or np.isnan(t) or games < 2:
        return np.nan
    return float(stats.t.sf(t, games - 1))


def bh(ps: list[float]) -> list[float]:
    """Benjamini-Hochberg q-values, in the order given; NaN stays NaN."""
    idx = [i for i, p in enumerate(ps) if p is not None and not np.isnan(p)]
    q = [np.nan] * len(ps)
    m = len(idx)
    prev = 1.0
    for rank, i in reversed(list(enumerate(sorted(idx, key=lambda j: ps[j]), 1))):
        prev = min(prev, ps[i] * m / rank)
        q[i] = prev
    return q


def max_score_null(lanes: dict[str, pd.DataFrame], draws: int = 2000, seed: int = 20261229) -> np.ndarray:
    """The best lane's score when nobody has an edge, `draws` times: every pick wins with the chance its own
    ask implies (generous to chance: the fair price sits under the ask). Lanes are drawn independently, which
    makes the best of them higher than when they share games, so the bar errs strict."""
    rng = np.random.default_rng(seed)
    prepared = []
    for df in lanes.values():
        g = df[df.units.notna()]
        if len(g) >= 2:
            prepared.append((g.ask.to_numpy(float), g.payout.to_numpy(float), g.game_id.to_numpy()))
    best = np.full(draws, -np.inf)
    for ask, pay, games in prepared:
        wins = rng.random((draws, len(ask))) < ask
        vals = np.where(wins, pay, -1.0)
        for d in range(draws):
            s = score(vals[d], games, pay)
            if not np.isnan(s) and s > best[d]:
                best[d] = s
    return np.sort(best)


def adjusted_p(t: float, null: np.ndarray) -> float:
    """Share of no-edge sandboxes whose best lane scores at least t."""
    if t is None or np.isnan(t) or not len(null):
        return np.nan
    return float((np.sum(null >= t) + 1) / (len(null) + 1))


def picks_needed(edge: float, sd: float, z: float = 2.0, power: float = 0.8) -> int | None:
    """Independent picks for a true `edge` per pick (returns spread `sd`) to reach score z with that chance."""
    if not edge or edge <= 0 or not sd:
        return None
    return math.ceil(((z + stats.norm.ppf(power)) * sd / edge) ** 2)
