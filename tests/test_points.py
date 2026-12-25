"""In-house offense/defense points ratings: recovery, shrinkage and point-in-time walk-forward."""

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from cfbmodel import db
from cfbmodel.sources import points


def _league(seed=5, seasons=(2024, 2025), teams=12, weeks=8):
    rng = np.random.default_rng(seed)
    off, dfn = rng.normal(0, 6, teams), rng.normal(0, 6, teams)
    rows, gid = [], 0
    for s in seasons:
        for w in range(1, weeks + 1):
            kick = datetime(s, 9, 1, 19, tzinfo=timezone.utc) + timedelta(weeks=w)
            order = rng.permutation(teams)
            for h, a in zip(order[::2], order[1::2]):
                gid += 1
                hp = max(0, round(28 + 1.5 + off[h] + dfn[a] + rng.normal(0, 7)))
                ap = max(0, round(28 - 1.5 + off[a] + dfn[h] + rng.normal(0, 7)))
                rows.append({"game_id": gid, "season": s, "week": w, "season_type": "regular", "start_date": kick,
                             "home_id": int(h), "away_id": int(a), "home_team": f"T{h}", "away_team": f"T{a}",
                             "neutral_site": False, "home_division": "fbs", "away_division": "fbs",
                             "home_points": hp, "away_points": ap})
    return pd.DataFrame(rows), off, dfn


def test_fit_recovers_offense_and_defense():
    g, off, dfn = _league(weeks=40, seasons=(2025,))
    f = points.fit(g, None, prior_games=0.0, regress=0.0)
    est_off = np.array([f.off[t] for t in range(12)])
    assert np.corrcoef(est_off, off - off.mean())[0, 1] > 0.9
    assert f.mu == pytest.approx(28 + off.mean() + dfn.mean(), abs=1.0) and f.h == pytest.approx(3.0, abs=1.5)
    assert abs(sum(f.off.values())) < 1e-6 and abs(sum(f.dfn.values())) < 1e-6
    hp, ap = f.predict(0, 1, neutral=True)
    assert hp - ap == pytest.approx(f.off[0] + f.dfn[1] - f.off[1] - f.dfn[0])


def test_prior_shrinks_a_short_season_toward_last_year():
    g, _, _ = _league(weeks=2, seasons=(2025,))
    prior = points.Fit(28.0, 3.0, {t: 10.0 for t in range(12)}, {t: 0.0 for t in range(12)})
    none = points.fit(g, None, 0.0, 0.0)
    pulled = points.fit(g, prior, prior_games=50.0, regress=1.0)
    # a uniform +10 prior cancels against the sum-to-zero pin, so compare spreads of offense
    assert np.std(list(pulled.off.values())) < np.std(list(none.off.values()))


def test_walk_forward_is_point_in_time(con):
    g, _, _ = _league()
    db.insert_df(con, "games", g)
    proj = points.walk_forward(con, [2025])
    wk = proj[proj.week == 5].set_index("game_id").exp_total
    kick = g[(g.season == 2025) & (g.week == 5)].start_date.min()
    assert (proj[proj.week == 5].published_at == kick - timedelta(hours=1)).all()
    con.execute("UPDATE games SET home_points = home_points + 30 WHERE season = 2025 AND week >= 5")
    again = points.walk_forward(con, [2025]).query("week == 5").set_index("game_id").exp_total
    pd.testing.assert_series_equal(again, wk)
