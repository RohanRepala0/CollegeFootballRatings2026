import pandas as pd
import pytest
from test_polymarket import _event, _games

from cfbmodel import closes, db, kickoffs
from cfbmodel import gameday as gd
from cfbmodel import kalshi as k
from cfbmodel import polymarket as pm

NOW = pd.Timestamp("2026-12-26T13:41Z")
BOOKS = {"aec-cfb-vir-nw-2026-12-26": {"yes_ask": 0.38, "yes_depth": 500.0, "no_ask": 0.63, "no_depth": 80.0}}


def _priced(con):
    return pm.price_open(con, 2026, NOW, events=[_event()], books=BOOKS)


@pytest.fixture(autouse=True)
def offline(con, monkeypatch):
    """No network in a test: ESPN lists every game at CFBD's time, and Kalshi has no candle."""
    def espn(client=None, season_type=3):
        return {int(g): {"kickoff": pd.Timestamp(ko).tz_convert("UTC"), "time_valid": True, "state": "STATUS_SCHEDULED"}
                for g, ko in con.execute("SELECT game_id, start_date FROM games").fetchall()}

    monkeypatch.setattr(kickoffs, "fetch_espn", espn)
    monkeypatch.setattr(closes, "fetch_kalshi", lambda *a, **kw: {"status": "no close", "source": "kalshi candlesticks"})


def test_quotes_survive_a_new_database(con, tmp_path):
    _games(con)
    q = pm.quote_rows(_priced(con), "polymarket", NOW)
    path = gd.export_quotes(q, 2026, NOW, root=tmp_path)
    assert path.name == "2026-12-26T1341Z.csv.gz"
    fresh = db.connect(":memory:")
    db.init_db(fresh)
    assert gd.load_quotes(fresh, root=tmp_path) == 2
    assert gd.load_quotes(fresh, root=tmp_path) == 0             # a capture already there is skipped
    back = fresh.execute("SELECT * FROM venue_quotes").df()
    assert back.captured_at.iloc[0] == NOW and back.game_id.iloc[0] == 9
    assert sorted(back.side) == ["no", "yes"] and back.ask.max() == 0.63


def test_run_posts_both_venues_saves_quotes_and_grades(con, tmp_path, monkeypatch):
    _games(con)
    priced = _priced(con)
    monkeypatch.setattr(k, "price_open_contracts", lambda *a, **kw: priced.copy())
    monkeypatch.setattr(pm, "price_open", lambda *a, **kw: priced.copy())
    out = gd.run(con, 2026, now=NOW, root=tmp_path)
    assert out["errors"] == [] and out["quotes"] == {"kalshi": 2, "polymarket": 2}
    assert out["quote_file"].exists()
    assert con.execute("SELECT count(*) FROM venue_quotes").fetchone()[0] == 4
    post = tmp_path / "2026" / "postseason"
    assert [len(out["new"][v]) for v in ("kalshi", "polymarket")] == [1, 1]
    assert (post / "venues.md").exists() and out["graded"].empty
    # the next run, after the game: nothing re-posted, both picks graded once
    con.execute("UPDATE games SET home_points = 17, away_points = 24 WHERE game_id = 9")
    later = gd.run(con, 2026, now=NOW + pd.Timedelta(hours=7), root=tmp_path)
    assert all(len(r) == 0 for r in later["new"].values())
    g = later["graded"]
    assert sorted(g.file) == ["kalshi.csv", "polymarket.csv"] and set(g.result) == {"win"}
    assert set(g.bet) == {"Virginia to win"}
    assert gd.run(con, 2026, now=NOW + pd.Timedelta(hours=8), root=tmp_path)["graded"].empty


def test_one_venue_down_still_posts_the_other(con, tmp_path, monkeypatch):
    _games(con)
    priced = _priced(con)

    def down(*a, **kw):
        raise RuntimeError("429")

    monkeypatch.setattr(k, "price_open_contracts", down)
    monkeypatch.setattr(pm, "price_open", lambda *a, **kw: priced.copy())
    out = gd.run(con, 2026, now=NOW, root=tmp_path)
    assert out["errors"] == ["kalshi: RuntimeError: 429"] and out["quotes"] == {"polymarket": 2}
    assert list(out["new"]) == ["polymarket"] and len(out["new"]["polymarket"]) == 1
    assert not (tmp_path / "2026" / "postseason" / "venues.md").exists()


def test_kickoff_espn_disputes_gets_no_pick(con, tmp_path, monkeypatch):
    _games(con)
    priced = _priced(con)
    monkeypatch.setattr(k, "price_open_contracts", lambda *a, **kw: priced.copy())
    monkeypatch.setattr(pm, "price_open", lambda *a, **kw: priced.copy())
    ko = pd.Timestamp(con.execute("SELECT start_date FROM games WHERE game_id = 9").fetchone()[0]).tz_convert("UTC")
    monkeypatch.setattr(kickoffs, "fetch_espn", lambda *a, **kw: {9: {"kickoff": ko + pd.Timedelta(hours=1),
                                                                      "time_valid": True, "state": ""}})
    out = gd.run(con, 2026, now=NOW, root=tmp_path)
    assert all(len(r) == 0 for r in out["new"].values()) and list(out["held"].status) == ["mismatch"]
    assert out["quotes"] == {"kalshi": 2, "polymarket": 2}                  # still priced and saved


@pytest.mark.parametrize("before,n", [("", 1), ("loss", 0)])
def test_newly_graded_reports_only_fresh_results(before, n):
    row = {"game_id": "9", "market": "winner", "ticker": "t", "side": "yes", "bet": "Virginia to win"}
    old = pd.DataFrame([{**row, "result": before or None}])
    new = pd.DataFrame([{**row, "result": "loss" if before else "win", "units": "1.0"}])
    assert len(gd.newly_graded({"kalshi.csv": old}, {"kalshi.csv": new})) == n
