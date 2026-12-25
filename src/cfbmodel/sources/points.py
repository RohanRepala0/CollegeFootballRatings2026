"""In-house offense/defense points ratings, walk-forward (source "points").

From lessons 4-5 of WalrusQuant's sports-modeling-course, made opponent-adjusted (college schedules
vary far more than an NBA schedule, so plain scoring averages mislead). Every completed game before a
week's first kickoff gives two least-squares rows:

    home points = mu + h/2 + off(home) + def(away)
    away points = mu - h/2 + off(away) + def(home)          (h = 0 at a neutral site)

`def` is points allowed above average, so a good defense is negative. The course's "imaginary games
at the league average" become a ridge pull toward last season's ratings, shrunk by `regress`, worth
`prior_games` games per team. Prediction: total = sum of the two lines, margin = their difference.

Point in time: week W's projections use only games from earlier weeks, so they are stamped one hour
before W's first kickoff (the archived-source convention). Priors for season S are season S-1's full
fit. `prior_games` and `regress` are tuned on seasons before the backtest (see `tune`).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

import duckdb
import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix, vstack
from scipy.sparse.linalg import lsqr

from ..db import utcnow
from .base import ParseResult, ProjectionRow

SOURCE = "points"


@dataclass
class Fit:
    mu: float
    h: float
    off: dict[int, float]
    dfn: dict[int, float]

    def predict(self, home: int, away: int, neutral: bool) -> tuple[float, float] | None:
        if home not in self.off or away not in self.off:
            return None
        hb = 0.0 if neutral else self.h / 2
        return (self.mu + hb + self.off[home] + self.dfn[away], self.mu - hb + self.off[away] + self.dfn[home])


def fit(games: pd.DataFrame, prior: Fit | None, prior_games: float, regress: float) -> Fit:
    """`games`: home_id, away_id, neutral_site, home_points, away_points (completed games)."""
    teams = sorted(set(games.home_id) | set(games.away_id) | (set(prior.off) if prior else set()))
    ix = {t: i for i, t in enumerate(teams)}
    n_t, n_g = len(teams), len(games)
    # columns: mu, h, off[0..n_t), def[0..n_t)
    rows, cols, vals, y = [], [], [], []
    r = 0
    for g in games.itertuples():
        hb = 0.0 if g.neutral_site else 0.5
        for team, opp, pts, sign in ((g.home_id, g.away_id, g.home_points, 1), (g.away_id, g.home_id, g.away_points, -1)):
            rows += [r, r, r, r]
            cols += [0, 1, 2 + ix[team], 2 + n_t + ix[opp]]
            vals += [1.0, sign * hb, 1.0, 1.0]
            y.append(float(pts))
            r += 1
    A = coo_matrix((vals, (rows, cols)), shape=(r, 2 + 2 * n_t))
    target = list(y)
    w = np.sqrt(prior_games) if prior_games > 0 else 0.0
    if w:
        pr = [i for i in range(2 * n_t)]
        P = coo_matrix(([w] * len(pr), (pr, [2 + i for i in pr])), shape=(2 * n_t, 2 + 2 * n_t))
        prior_vals = []
        for t in teams:
            prior_vals.append(w * regress * (prior.off.get(t, 0.0) if prior else 0.0))
        for t in teams:
            prior_vals.append(w * regress * (prior.dfn.get(t, 0.0) if prior else 0.0))
        A = vstack([A, P])
        target += prior_vals
    # pin the average offense and defense at zero so mu is the league scoring level
    Z = coo_matrix(([1.0] * n_t + [1.0] * n_t, ([0] * n_t + [1] * n_t, [2 + i for i in range(n_t)] +
                                                [2 + n_t + i for i in range(n_t)])), shape=(2, 2 + 2 * n_t))
    A = vstack([A, Z * 10.0]).tocsr()
    target += [0.0, 0.0]
    sol = lsqr(A, np.array(target), atol=1e-10, btol=1e-10, iter_lim=20000)[0]
    return Fit(float(sol[0]), float(sol[1]), {t: float(sol[2 + ix[t]]) for t in teams},
               {t: float(sol[2 + n_t + ix[t]]) for t in teams})


def season_games(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.execute("""SELECT game_id, season, week, start_date, home_id, away_id, neutral_site, home_points,
                                 away_points, home_division, away_division FROM games
                          WHERE season_type = 'regular' ORDER BY start_date""").df()


def walk_forward(con: duckdb.DuckDBPyConnection, seasons: list[int], prior_games: float = 4.0,
                 regress: float = 0.6, first_week: int = 2, games: pd.DataFrame | None = None) -> pd.DataFrame:
    """Projections for every regular-season week of `seasons` from `first_week` on."""
    games = season_games(con) if games is None else games
    out = []
    prior = None
    for season in sorted(games.season.unique()):
        if season > max(seasons):
            break
        gs = games[games.season == season]
        done = gs[gs.home_points.notna()]
        if season in seasons:
            for week in sorted(gs.week.unique()):
                if week < first_week:
                    continue
                upcoming = gs[gs.week == week]
                kickoff = pd.Timestamp(upcoming.start_date.min())
                played = done[(done.week < week) & (done.start_date < kickoff)]
                if played.empty:
                    continue
                f = fit(played, prior, prior_games, regress)
                published = (kickoff - timedelta(hours=1)).to_pydatetime()
                for g in upcoming.itertuples():
                    pr = f.predict(g.home_id, g.away_id, bool(g.neutral_site))
                    if pr is None:
                        continue
                    out.append({"game_id": int(g.game_id), "season": int(season), "week": int(week),
                                "exp_home": pr[0], "exp_away": pr[1], "exp_margin": pr[0] - pr[1],
                                "exp_total": pr[0] + pr[1], "published_at": published})
        if len(done):
            prior = fit(done, prior, prior_games, regress)
    return pd.DataFrame(out)


def tune(con: duckdb.DuckDBPyConnection, seasons: list[int], grid_games=(2.0, 4.0, 8.0),
         grid_regress=(0.4, 0.6, 0.8)) -> pd.DataFrame:
    """RMSE of the projected total and margin on FBS-vs-FBS games of `seasons` (tuning seasons only)."""
    games = season_games(con)
    fbs = games[(games.home_division == "fbs") & (games.away_division == "fbs") & games.home_points.notna()]
    rows = []
    for pg in grid_games:
        for rg in grid_regress:
            p = walk_forward(con, seasons, pg, rg, games=games).merge(fbs, on="game_id")
            rows.append({"prior_games": pg, "regress": rg, "n": len(p),
                         "total_rmse": float(np.sqrt(((p.exp_total - p.home_points - p.away_points) ** 2).mean())),
                         "margin_rmse": float(np.sqrt(((p.exp_margin - p.home_points + p.away_points) ** 2).mean()))})
    return pd.DataFrame(rows).sort_values("total_rmse")


def build(con: duckdb.DuckDBPyConnection, seasons: list[int], prior_games: float, regress: float) -> ParseResult:
    proj = walk_forward(con, seasons, prior_games, regress)
    now = utcnow()
    res = ParseResult()
    res.projections = [ProjectionRow(int(r.game_id), SOURCE, float(r.exp_margin), True, r.published_at, now,
                                     exp_total=float(r.exp_total),
                                     raw_ref=f"walk-forward, prior_games {prior_games:g}, regress {regress:g}")
                       for r in proj.itertuples()]
    return res


def rebuild(con: duckdb.DuckDBPyConnection, seasons: list[int], prior_games: float, regress: float) -> dict:
    """Deterministic given the games table, so it replaces this source's rows for `seasons`."""
    from .store import store

    result = build(con, seasons, prior_games, regress)
    in_s = ",".join(str(int(s)) for s in seasons)
    con.execute(f"""DELETE FROM source_projections WHERE source = '{SOURCE}' AND game_id IN
                    (SELECT game_id FROM games WHERE season IN ({in_s}))""")
    return store(con, result)
