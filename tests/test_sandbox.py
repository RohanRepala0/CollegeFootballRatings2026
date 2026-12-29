"""Sandbox lanes (R006): picked from the same prices, frozen once, read with the gate."""

import pandas as pd

from cfbmodel import db, sandbox

NOW = pd.Timestamp("2026-12-29T14:00Z")


def _priced():
    base = {"kickoff": pd.Timestamp("2026-12-30T20:00Z"), "game": "A vs B", "home_team": "B", "away_team": "A",
            "depth": 500.0, "center": 3.0, "dog_side": False, "team": None}
    rows = [
        # game 1: winner contracts priced off the moneyline, a spread rung, a total rung
        {"game_id": 1, "market": "winner", "family": "margin", "ticker": "W-B", "contract": "B", "side": "yes", "strike": 0.0,
             "team_is_home": True, "ask": 0.60, "fee": 0.0168, "cost": 0.6168, "model": 0.64, "edge": 0.0232, "ev": 0.0376,
             "anchor": "moneyline (consensus)"},
        {"game_id": 1, "market": "winner", "family": "margin", "ticker": "W-A", "contract": "A", "side": "yes", "strike": 0.0,
             "team_is_home": False, "ask": 0.38, "fee": 0.0165, "cost": 0.3965, "model": 0.36, "edge": -0.0365, "ev": -0.092,
             "anchor": "moneyline (consensus)"},
        {"game_id": 1, "market": "total", "family": "total", "ticker": "T-1", "contract": "Over 50.5", "side": "no", "strike": 50.5,
             "team_is_home": None, "ask": 0.45, "fee": 0.0173, "cost": 0.4673, "model": 0.48, "edge": 0.0127, "ev": 0.0272, "anchor": "model"},
    ]
    return pd.DataFrame([{**base, **r} for r in rows])


def test_lanes_from_one_set_of_prices():
    c = sandbox.lane_picks(_priced(), blend=None)
    got = {(r.lane, r.ticker) for r in c.itertuples()}
    assert ("favourite", "W-B") in got and ("underdog", "W-A") in got
    assert ("ev_positive", "W-B") in got and ("ev_positive", "T-1") in got   # best EV per game and family
    assert set(c[c.lane == "favourite"].kind) == {"baseline"}


def test_record_freezes_the_first_pick(tmp_path, con):
    path = tmp_path / "sandbox.csv"
    p = _priced()
    sandbox.record(path, sandbox.lane_picks(p, None), 2026, NOW, con)
    later = p.assign(ask=p.ask - 0.05, cost=p.cost - 0.05, ev=p.ev + 0.1)  # cheaper an hour later
    rows = sandbox.record(path, sandbox.lane_picks(later, None), 2026, NOW + pd.Timedelta(hours=1), con)
    fav = rows[rows.lane == "favourite"]
    assert len(fav) == 1 and float(fav.ask.iloc[0]) == 0.60                 # never re-picked or changed


def test_build_reads_lanes_and_gate(tmp_path, con):
    post = tmp_path / "2026" / "postseason"
    post.mkdir(parents=True)
    db.insert_df(con, "games", pd.DataFrame([{"game_id": 1, "season": 2026, "week": 1, "season_type": "postseason",
                                               "start_date": pd.Timestamp("2026-12-30T20:00Z"), "home_team": "B",
                                               "away_team": "A", "home_id": 2, "away_id": 1, "neutral_site": True,
                                               "home_points": 24, "away_points": 20}]))
    sandbox.record(post / "sandbox.csv", sandbox.lane_picks(_priced(), None), 2026, NOW, con)
    res = sandbox.build(con, 2026, post)
    fav = res["reads"]["favourite"]
    assert fav["graded"] == 1 and fav["w"] == 1                               # B won by 4
    assert res["reads"]["underdog"]["l"] == 1
    gt = res["gates"]["ev_positive"]
    assert not gt["evidence test passed"]                                           # two picks are never enough
    page = sandbox.write_page(res, post / "sandbox.md", NOW).read_text()
    assert "running, not read" in page and "| favourite | baseline |" in page
