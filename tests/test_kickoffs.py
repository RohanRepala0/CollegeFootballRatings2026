"""Kickoff check: a pick is posted only on a kickoff ESPN confirms."""

import pandas as pd

from cfbmodel import db, kickoffs

NOW = pd.Timestamp("2026-12-29T14:00Z")


def _games(con):
    rows = [(1, "2026-12-30T20:00Z"), (2, "2026-12-30T23:00Z"), (3, "2026-12-31T01:00Z"), (4, "2026-12-31T17:00Z"),
            (5, "2026-12-28T17:00Z")]
    db.insert_df(con, "games", pd.DataFrame([{"game_id": g, "season": 2026, "week": 1, "season_type": "postseason",
                                               "start_date": pd.Timestamp(t), "home_team": f"H{g}", "away_team": f"A{g}",
                                               "home_id": 10 + g, "away_id": 20 + g, "neutral_site": True,
                                               "home_division": "fbs", "away_division": "fbs"} for g, t in rows]))


def test_statuses_and_holds(con):
    _games(con)
    espn = {1: {"kickoff": pd.Timestamp("2026-12-30T20:10Z"), "time_valid": True, "state": "STATUS_SCHEDULED"},
            2: {"kickoff": pd.Timestamp("2026-12-30T23:30Z"), "time_valid": True, "state": "STATUS_SCHEDULED"},
            4: {"kickoff": pd.Timestamp("2026-12-31T17:00Z"), "time_valid": False, "state": "STATUS_SCHEDULED"}}
    chk = kickoffs.check(con, 2026, espn, NOW).set_index("game_id")
    assert 5 not in chk.index                                             # already played: not checked
    assert chk.loc[1, "status"] == "verified" and chk.loc[1, "diff_min"] == 10
    assert chk.loc[2, "status"] == "mismatch"
    assert chk.loc[3, "status"] == "not on ESPN"
    assert chk.loc[4, "status"] == "time not set"
    assert kickoffs.held(chk.reset_index()) == {2, 3, 4}


def test_espn_down_holds_nothing_and_says_so(con, tmp_path):
    _games(con)

    class Down:
        def get(self, *a, **k):
            raise ConnectionError("no route")

    chk, warn = kickoffs.run(con, 2026, tmp_path, NOW, client=Down())
    assert set(chk.status) == {"unchecked"} and kickoffs.held(chk) == set() and "unreachable" in warn
    assert (tmp_path / "kickoffs.csv").exists()
