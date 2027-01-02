"""Health lights: missing scores and ungraded finished picks are faults; never-fetched feeds are BLOCKED."""

import pandas as pd

from cfbmodel import db, health

NOW = pd.Timestamp("2026-12-29T20:00Z")


def test_faults_and_blocked(con, tmp_path):
    db.insert_df(con, "games", pd.DataFrame([
        {"game_id": 1, "season": 2026, "week": 1, "season_type": "postseason", "start_date": pd.Timestamp("2026-12-29T01:00Z"),
         "home_team": "H", "away_team": "A", "home_id": 1, "away_id": 2, "neutral_site": True, "home_division": "fbs",
         "away_division": "fbs"},
        {"game_id": 2, "season": 2026, "week": 1, "season_type": "postseason", "start_date": pd.Timestamp("2026-12-28T01:00Z"),
         "home_team": "J", "away_team": "B", "home_id": 3, "away_id": 4, "neutral_site": True, "home_division": "fbs",
         "away_division": "fbs", "home_points": 21, "away_points": 14}]))
    pd.DataFrame([{"game_id": 2, "kickoff": "2026-12-28T01:00Z", "ticker": "T", "side": "yes", "bet": "J to win",
                   "result": ""}]).to_csv(tmp_path / "kalshi.csv", index=False)
    rows = {r["check"]: r for r in health.check(con, 2026, tmp_path, NOW)}
    assert rows["final scores in"]["status"] == "FAULT" and rows["final scores in"]["n"] == 1
    assert rows["finished picks graded"]["status"] == "FAULT"
    assert rows["SP+ projections fresh"]["status"] == "BLOCKED"
    assert rows["closing price read for every started pick"]["status"] == "WARN"
    page = health.write(list(rows.values()), tmp_path / "health.md", NOW).read_text()
    assert "Overall: **🔴 FAULT**" in page
