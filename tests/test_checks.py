import pandas as pd

from cfbmodel import checks, db

NOW = pd.Timestamp("2026-12-25T00:00Z")


def _game(gid, home_id, away_id, start, hp=None, ap=None, div="fbs", season_type="postseason", away_div=None):
    return {"game_id": gid, "season": 2026, "week": 1, "season_type": season_type, "start_date": pd.Timestamp(start),
            "home_id": home_id, "away_id": away_id, "home_team": f"T{home_id}", "away_team": f"T{away_id}",
            "neutral_site": False, "home_division": div, "away_division": away_div or div, "home_points": hp,
            "away_points": ap}


def test_clean_data_passes(con):
    db.insert_df(con, "games", pd.DataFrame([_game(1, 10, 11, "2026-12-20T17:00Z", 21, 14)]))
    db.insert_df(con, "lines", pd.DataFrame([{"game_id": 1, "provider": "cfbd:DraftKings", "snapshot": "close",
                                              "home_spread": -3.0, "fetched_at": NOW}]))
    assert checks.run(con, 2026, now=NOW).empty


def test_blanks_twins_and_zeros_are_found(con):
    db.insert_df(con, "games", pd.DataFrame([
        _game(1, 10, 11, "2026-12-24T12:00Z"),                       # finished yesterday, no score: error
        _game(2, 12, 13, "2026-09-26T17:00Z"),                       # months old, no score: cancelled, warn
        _game(3, 14, 15, "2026-12-20T17:00Z", 0, 0),                 # FBS 0-0: error
        _game(4, 16, 17, "2026-12-20T17:00Z", 0, 0, div="iii"),      # non-FBS 0-0: warn
        _game(5, 18, 19, "2026-12-20T17:00Z", 28, 3),
        _game(6, 19, 18, "2026-12-20T20:00Z", 28, 3),                # the same game twice: error
        _game(7, 20, 21, "2026-12-27T17:00Z")]))                     # not played yet: fine
    found = checks.run(con, 2026, now=NOW).set_index("check")
    assert found.loc["blank score", "severity"] == "error" and found.loc["blank score", "n"] == 1
    assert found.loc["blank score (old)", "severity"] == "warn"
    assert found.loc["0-0 final", "severity"] == "error" and found.loc["0-0 final", "n"] == 1
    assert found.loc["0-0 final (no FBS team)", "severity"] == "warn"
    assert found.loc["twin game", "severity"] == "error" and "5" in found.loc["twin game", "examples"]


def test_too_few_games_once_the_regular_season_is_over(con):
    rows = [_game(i, 10, 100 + i, f"2026-09-{i + 1:02d}T17:00Z", 21, 14, season_type="regular", away_div="fcs")
            for i in range(1, 11)]
    db.insert_df(con, "games", pd.DataFrame(rows))
    found = checks.run(con, 2026, now=NOW).set_index("check")
    assert found.loc["too few games", "examples"] == "T10 10"       # 10 games, fewer than 11
