"""Kalshi picks: selection, wording, grading and freezing (synthetic quotes)."""

import numpy as np
import pandas as pd
import pytest

from cfbmodel import db
from cfbmodel import kalshi as k
from cfbmodel.backtest import BacktestConfig


def test_fee_and_outcomes():
    assert k.fee(0.5) == pytest.approx(0.0175)
    # "Auburn wins by over 7.5": Auburn (home) by 8 wins YES; NO wins on 7
    assert k.contract_outcome("spread", 7.5, True, "yes", 28, 20) == "win"
    assert k.contract_outcome("spread", 7.5, True, "no", 27, 20) == "win"
    # NO on "Auburn" (home) is the away team winning
    assert k.contract_outcome("winner", 0.0, True, "no", 20, 24) == "win"
    assert k.contract_outcome("total", 54.5, None, "no", 27, 27) == "win"      # 54 < 54.5: under


def _row(**kw):
    base = {"game_id": 1, "kickoff": pd.Timestamp("2027-01-01T17:00Z"), "game": "Iowa vs Notre Dame",
            "home_team": "Notre Dame", "away_team": "Iowa", "market": "total", "family": "total", "ticker": "T",
            "contract": "Over 42.5 points", "side": "yes", "strike": 42.5, "team": None, "team_is_home": None,
            "ask": 0.50, "depth": 800.0, "fee": 0.0175, "cost": 0.5175, "model": 0.547, "edge": 0.0295, "ev": 0.057,
            "center": 44.0}
    base.update(kw)
    return base


def test_picks_need_ev_edge_and_depth_and_take_one_per_family():
    priced = pd.DataFrame([
        _row(),
        _row(ticker="T2", contract="Over 41.5 points", strike=41.5, ask=0.53, model=0.565, cost=0.5474, edge=0.0176,
             ev=0.032),                                                   # same game and family, lower EV
        _row(game_id=2, ticker="S", ev=0.09, edge=0.025, depth=1.0),      # thin: one contract
        _row(game_id=3, ticker="W", ev=0.03, edge=0.010),                 # edge under 1.5 points
    ])
    p = k.picks(priced)
    assert p.ticker.tolist() == ["T"]


def test_bet_text_reads_like_a_ticket():
    r = pd.Series(_row(market="winner", family="margin", side="no", strike=0.0, team="Notre Dame",
                       team_is_home=True))
    assert k.bet_text(r) == "Iowa to win"
    r = pd.Series(_row(market="spread", family="margin", side="yes", strike=2.5, team="Iowa", team_is_home=False))
    assert k.bet_text(r) == "Iowa -2.5"
    assert k.bet_text(pd.Series(_row(side="no"))) == "Under 42.5"


def test_post_freezes_rows_and_grades(con, tmp_path, monkeypatch):
    db.insert_df(con, "games", pd.DataFrame([{
        "game_id": 1, "season": 2026, "week": 1, "season_type": "postseason",
        "start_date": pd.Timestamp("2027-01-01T17:00Z"), "home_id": 87, "away_id": 2294, "home_team": "Notre Dame",
        "away_team": "Iowa", "neutral_site": True, "home_division": "fbs", "away_division": "fbs",
        "home_points": None, "away_points": None}]))
    first = pd.DataFrame([_row()])
    monkeypatch.setattr(k, "price_open_contracts", lambda *a, **kw: first)
    path = tmp_path / "kalshi.csv"
    rows = k.post(con, BacktestConfig.from_settings(), 2026, path, now=pd.Timestamp("2026-12-23T00:10Z"))
    assert rows.bet.tolist() == ["Over 42.5"] and rows.status.tolist() == ["posted"]
    # a later pull with a different price for the same game and market changes nothing
    monkeypatch.setattr(k, "price_open_contracts", lambda *a, **kw: pd.DataFrame([_row(ask=0.45, ev=0.15)]))
    again = k.post(con, BacktestConfig.from_settings(), 2026, path, now=pd.Timestamp("2026-12-24T00:00Z"))
    assert len(again) == 1 and again.ask.iloc[0] == 0.50
    # graded once final: 27-20 is 47 > 42.5, a win paying (1 - cost) / cost
    con.execute("UPDATE games SET home_points = 27, away_points = 20 WHERE game_id = 1")
    graded = k.grade(pd.read_csv(path), con)
    assert graded.result.tolist() == ["win"]
    assert graded.units.iloc[0] == pytest.approx((1 - 0.5175) / 0.5175)


def test_winner_contracts_use_the_books_moneyline(con):
    from datetime import datetime, timezone

    from cfbmodel import grading

    # additive de-vig: the margin comes off both sides equally
    h, a = 270 / 370, 100 / 320
    assert grading.no_vig_home(-270, 220) == pytest.approx(h - (h + a - 1) / 2)
    now = datetime(2026, 12, 23, tzinfo=timezone.utc)
    db.insert_df(con, "lines", pd.DataFrame([
        {"game_id": 5, "provider": "cfbd:Bovada", "snapshot": "close", "home_spread": -7.0, "total": 50.0,
         "fetched_at": now, "ml_home": -240.0, "ml_away": 195.0},
        # a stale moneyline next to a moved spread (a 7-point favorite at -125) is dropped
        {"game_id": 5, "provider": "cfbd:ESPN Bet", "snapshot": "close", "home_spread": -7.0, "total": 50.0,
         "fetched_at": now, "ml_home": -125.0, "ml_away": 105.0},
        {"game_id": 5, "provider": "cfbd:DraftKings", "snapshot": "close", "home_spread": -7.5, "total": 50.5,
         "fetched_at": now, "ml_home": -270.0, "ml_away": 220.0},
        {"game_id": 6, "provider": "cfbd:Bovada", "snapshot": "close", "home_spread": 3.0, "total": 44.0,
         "fetched_at": now, "ml_home": 130.0, "ml_away": -150.0}]))
    ml = k.book_win_probs(con)
    # every book counts: game 5 sits between Bovada's and DraftKings' prices, in log-odds
    p_b, p_d = grading.no_vig_home(-240, 195), grading.no_vig_home(-270, 220)
    z = (np.log(p_b / (1 - p_b)) + np.log(p_d / (1 - p_d))) / 2
    assert ml.loc[5, "book"] == "consensus of 2 books" and ml.loc[5, "n_books"] == 2
    assert ml.loc[5, "p_ml"] == pytest.approx(1 / (1 + np.exp(-z)))
    assert ml.loc[6, "book"] == "Bovada" and ml.loc[6, "p_ml"] < 0.5


def test_grading_scores_and_paired_differences():
    from cfbmodel import grading

    df = pd.DataFrame({"y": [1.0, 0.0, 1.0, 1.0], "season": [2025] * 4, "a": [0.8, 0.3, 0.6, 0.7],
                       "b": [0.5, 0.5, 0.5, 0.5]})
    t = grading.scores(df, ["a", "b"]).set_index("forecast")
    assert t.loc["b", "log_loss"] == pytest.approx(np.log(2))
    assert t.loc["a", "log_loss"] < t.loc["b", "log_loss"]
    m, se = grading.paired_se(df, "a", "b")
    assert m < 0 and se > 0


def test_underdog_side_margin_contracts_need_a_bigger_edge():
    priced = pd.DataFrame([
        _row(game_id=1, market="spread", family="margin", edge=0.025, ev=0.09, dog_side=True),
        _row(game_id=2, market="spread", family="margin", edge=0.025, ev=0.09, dog_side=False),
        _row(game_id=3, market="spread", family="margin", edge=0.035, ev=0.12, dog_side=True),
    ])
    assert sorted(k.picks(priced).game_id) == [2, 3]
