"""R005 scoring: last good pre-kickoff capture, Kalshi's midpoint, a game counted once, and a refused early read."""

import numpy as np
import pandas as pd
import pytest

from cfbmodel import db
from cfbmodel import venue_score as vs

KO = pd.Timestamp("2026-12-30T20:00Z")


def _q(t, mid, side, ask, fair, game=1, market="total"):
    return {"captured_at": pd.Timestamp(t), "venue": "kalshi", "market_id": mid, "game_id": game, "market": market,
            "side": side, "ask": ask, "fair": fair}


def test_last_good_capture_before_kickoff():
    q = pd.DataFrame([
        _q("2026-12-29T13:00Z", "A", "yes", 0.40, 0.45), _q("2026-12-29T13:00Z", "A", "no", 0.62, 0.55),
        _q("2026-12-30T13:00Z", "A", "yes", 0.40, 0.50), _q("2026-12-30T13:00Z", "A", "no", 0.75, 0.50),  # 15c wide
        _q("2026-12-30T21:00Z", "A", "yes", 0.90, 0.50), _q("2026-12-30T21:00Z", "A", "no", 0.11, 0.50),  # after kickoff
        _q("2026-12-30T13:00Z", "B", "yes", 0.30, 0.31)])                                                 # no NO ask
    el = vs.eligible(pd.DataFrame(q), pd.Series({1: KO}))
    assert list(el.market_id) == ["A"]
    r = el.iloc[0]
    assert r.captured_at == pd.Timestamp("2026-12-29T13:00Z") and r.kalshi_p == pytest.approx(0.39)
    assert r.gap == pytest.approx(0.06)


def test_score_counts_a_game_once_and_the_shuffle_is_near_zero():
    rng = np.random.default_rng(1)
    rows, res = [], []
    for g in range(60):
        truth = rng.uniform(0.2, 0.8)
        for k in range(4):                    # four contracts per game move together
            m = f"{g}-{k}"
            rows.append({"market_id": m, "game_id": g, "market": "total", "kalshi_p": truth,
                         "model_p": truth + (0.05 if k % 2 else -0.05)})
            res.append({"market_id": m, "result": "yes" if rng.uniform() < truth else "no"})
    el = pd.DataFrame(rows)
    el["gap"] = el.model_p - el.kalshi_p
    out = vs.score(el, pd.DataFrame(res))
    assert out["deciding"]["games"] == 60 and out["deciding"]["contracts"] == 240
    assert out["deciding"]["mean"] > 0                       # noise around the truth loses to the truth
    assert out["verdict"] in ("REJECTED (Kalshi closer)", "NO EDGE SHOWN")
    c = vs.counts(el, pd.DataFrame(res).head(10))
    assert c["settled_games"] == 3 and c["verdict"] == "TOO FEW"


def test_read_is_refused_early(con):
    db.insert_df(con, "games", pd.DataFrame([{"game_id": 1, "season": 2026, "week": 1, "season_type": "postseason",
                                               "start_date": KO, "home_team": "H", "away_team": "A", "home_id": 1,
                                               "away_id": 2, "neutral_site": True, "home_division": "fbs",
                                               "away_division": "fbs"}]))
    with pytest.raises(RuntimeError, match="read once"):
        vs.read(con, 2026, now=pd.Timestamp("2027-02-01T00:00Z"), settled=pd.DataFrame(), quotes=pd.DataFrame())
