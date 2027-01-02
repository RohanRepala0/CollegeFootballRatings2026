import json
from datetime import UTC, datetime

import numpy as np
import pandas as pd
import pytest

from cfbmodel import db, gaps
from cfbmodel import kalshi as k
from cfbmodel import polymarket as pm
from cfbmodel.backtest import BacktestConfig

KICK = "2026-12-26T17:00:00Z"


def _side(name, long, ordering, team_id):
    return {"long": long, "description": name, "team": {"id": team_id, "name": name, "ordering": ordering}}


def _event(slug="aec-cfb-vir-nw-2026-12-26", away="Virginia", home="Northwestern", status="MARKET_STATUS_OPEN",
           prices='["0.46","0.545"]', kick=KICK):
    return {"slug": slug.removeprefix("aec-"), "startTime": kick, "markets": [{
        "slug": slug, "sportsMarketType": pm.WINNER, "gameStartTime": kick, "status": status,
        "outcomePrices": prices, "feeCoefficient": 0.11,
        "bestBidQuote": {"value": "0.455"}, "bestAskQuote": {"value": "0.46"},
        "marketSides": [_side(away, True, "away", 1), _side(home, False, "home", 2)]},
        {"slug": "other", "sportsMarketType": "football_spread", "marketSides": []}]}


def _games(con, home_points=None, away_points=None, start=KICK):
    db.insert_df(con, "teams", pd.DataFrame([
        {"team_id": 258, "school": "Virginia", "abbreviation": "UVA", "conference": "ACC", "classification": "fbs",
         "alternate_names": ["Virginia"]},
        {"team_id": 77, "school": "Northwestern", "abbreviation": "NU", "conference": "Big Ten",
         "classification": "fbs", "alternate_names": ["Northwestern"]}]))
    db.insert_df(con, "games", pd.DataFrame([{
        "game_id": 9, "season": 2026, "week": 1, "season_type": "postseason", "start_date": pd.Timestamp(start),
        "home_id": 77, "away_id": 258, "home_team": "Northwestern", "away_team": "Virginia", "neutral_site": True,
        "home_division": "fbs", "away_division": "fbs", "home_points": home_points, "away_points": away_points}]))
    db.insert_df(con, "lines", pd.DataFrame([{
        "game_id": 9, "provider": "cfbd:DraftKings", "snapshot": "close", "home_spread": -2.5, "total": 44.0,
        "fetched_at": datetime(2026, 12, 25, tzinfo=UTC), "ml_home": -130.0, "ml_away": 110.0}]))


def test_fees():
    assert pm.fee(0.5) == pytest.approx(0.0275)                  # the app's 2.75 cents at 50 cents
    assert pm.fee(0.5, pm.API_THETA) == pytest.approx(0.0695 * 0.3 * 0.25)


def test_moneylines_read_sides_and_settlement():
    ml = pm.moneylines([_event(), _event(slug="aec-cfb-a-b-2026-09-01", status="MARKET_STATUS_RESOLVED",
                                         prices='["0","1"]')])
    assert len(ml) == 2                                          # the spread market is ignored
    r = ml.iloc[0]
    assert (r.yes_team, r.no_team, r.yes_is_home, r.theta) == ("Virginia", "Northwestern", False, 0.11)
    assert (r.yes_bid, r.yes_ask) == (0.455, 0.46) and pd.isna(r.yes_settle)
    assert ml.iloc[1].yes_settle == 0.0


def test_match_lists_misses_and_never_guesses(con):
    _games(con)
    ml = pm.moneylines([_event(), _event(slug="aec-cfb-x-nw-2026-12-26", away="Not A Team"),
                        _event(slug="aec-cfb-vir-nw-2026-10-01", kick="2026-10-01T17:00:00Z")])
    matched, missed = pm.match_games(con, ml, 2026)
    assert matched.game_id.tolist() == [9] and not matched.yes_is_home.iloc[0]
    assert sorted(missed.reason) == ["0 games for this pair and date", "team name"]
    assert missed.loc[missed.reason == "team name", "unresolved"].iloc[0] == "Not A Team"


class _FakeFetcher:
    """Serves price history; records the window asked for."""

    def __init__(self, points):
        self.points, self.asked = points, []

    def get(self, source, url, params=None, fresh=False, ext="json"):
        self.asked.append(params)
        return json.dumps({"history": self.points}).encode()


def test_price_at_never_reads_past_the_cutoff():
    t = int(pd.Timestamp(KICK).timestamp())
    f = _FakeFetcher([{"timestamp": t - 120, "longPrice": 0.40, "shortPrice": 0.61},
                      {"timestamp": t - 60, "longPrice": 0.42, "shortPrice": 0.59},
                      {"timestamp": t + 60, "longPrice": 0.90, "shortPrice": 0.11}])   # in-game: ignored
    q = pm.price_at("s", pd.Timestamp(KICK), f)
    assert (q["yes_ask"], q["no_ask"]) == (0.42, 0.59)
    assert f.asked[0]["timestamp.endTimestamp"] == t


def test_history_quotes_five_minutes_before_the_earlier_kickoff(con, monkeypatch):
    # our kickoff is an hour before Polymarket's: the quote must come from before ours
    _games(con, home_points=24, away_points=17, start="2026-12-26T16:00:00Z")
    monkeypatch.setattr(pm, "list_events", lambda *a, **kw: [_event(status="MARKET_STATUS_RESOLVED",
                                                                     prices='["0","1"]')])
    asked = []
    monkeypatch.setattr(pm, "price_at", lambda slug, ts, fetcher=None: asked.append(ts) or
                        {"yes_ask": 0.44, "no_ask": 0.57, "quoted_at": ts})
    df, _ = gaps.history(con, 2026)
    assert asked == [pd.Timestamp("2026-12-26T15:55:00Z")]
    assert len(df) == 1 and df.y.iloc[0] == 0 and df.mid.iloc[0] == pytest.approx(0.435)
    assert 0.5 < 1 - df.p_book.iloc[0] < 0.6                     # Northwestern, the home favorite at -130


def test_gap_buckets_take_the_side_the_books_like_more():
    df = pd.DataFrame({"p_book": [0.60, 0.40, 0.50], "mid": [0.56, 0.43, 0.50], "y": [1, 0, 1],
                       "width": 0.005, "half": "discovery"})
    g = gaps.by_gap(df).set_index("gap")
    assert g.loc["2%-5%", "n"] == 2
    # game 1: yes at 60 vs 56, won; game 2: no at 60 vs 57, won
    assert g.loc["2%-5%", "won"] == 1.0 and g.loc["2%-5%", "books_said"] == pytest.approx(0.60)


def test_bets_pay_after_the_fee_and_respect_the_bar():
    df = pd.DataFrame({"game_id": [1, 2], "half": "confirmation", "theta": 0.11, "p_book": [0.60, 0.51],
                       "mid": [0.55, 0.50], "yes_ask": [0.55, 0.505], "no_ask": [0.46, 0.50], "y": [1, 1]})
    b = gaps.bets(df)
    assert b.game_id.tolist() == [1]                              # game 2's edge does not survive the fee
    cost = 0.55 + pm.fee(0.55)
    assert b.profit.iloc[0] == pytest.approx(1 / cost - 1)
    assert len(gaps.bets(df, theta=pm.API_THETA)) == 1


def test_price_open_posts_in_kalshi_layout_and_freezes(con, tmp_path):
    _games(con)
    now = pd.Timestamp("2026-12-25T00:00Z")
    books = {"aec-cfb-vir-nw-2026-12-26": {"yes_ask": 0.38, "yes_depth": 500.0, "no_ask": 0.63, "no_depth": 80.0}}
    priced = pm.price_open(con, 2026, now, events=[_event()], books=books)
    assert set(priced.side) == {"yes", "no"} and (priced.market == "winner").all()
    yes = priced[priced.side == "yes"].iloc[0]
    assert yes.cost == pytest.approx(0.38 + pm.fee(0.38), abs=1e-4) and yes.anchor.startswith("moneyline")
    path = tmp_path / "polymarket.csv"
    rows = pm.post(con, BacktestConfig.from_settings(), 2026, path, now=now, priced=priced)
    assert rows.bet.tolist() == ["Virginia to win"]
    cheaper = priced.assign(ask=0.30, ev=0.4, edge=0.1)
    again = pm.post(con, BacktestConfig.from_settings(), 2026, path, now=now, priced=cheaper)
    assert len(again) == 1 and again.ask.iloc[0] == 0.38          # frozen: never re-picked
    con.execute("UPDATE games SET home_points = 17, away_points = 24 WHERE game_id = 9")
    assert k.grade(pd.read_csv(path), con).result.tolist() == ["win"]
    assert pm.save_quotes(con, priced, "polymarket", now) == 2
    assert con.execute("SELECT count(*) FROM venue_quotes WHERE venue = 'polymarket'").fetchone()[0] == 2


def test_shop_picks_the_cheaper_venue():
    base = {"game_id": 9, "kickoff": pd.Timestamp(KICK), "game": "Virginia vs Northwestern",
            "home_team": "Northwestern", "away_team": "Virginia", "market": "winner", "contract": "Virginia",
            "strike": 0.0, "team_is_home": False, "depth": 100.0, "model": 0.45, "anchor": "moneyline (DraftKings)"}
    kp = pd.DataFrame([{**base, "side": "yes", "ask": 0.42, "cost": 0.437, "ev": 0.45 / 0.437 - 1}])
    pp = pd.DataFrame([{**base, "side": "yes", "ask": 0.41, "cost": 0.4366, "ev": 0.45 / 0.4366 - 1,
                        "fee": 0.0266, "fee_api": 0.0050, "ev_api": 0.45 / 0.415 - 1}])
    s = pm.shop(kp, pp)
    assert len(s) == 1 and s.best.iloc[0] == "polymarket" and s.fair_from.iloc[0] == "moneyline"
    assert s.api_ev.iloc[0] == pytest.approx(0.45 / 0.415 - 1)
    assert not np.isnan(s.kalshi.iloc[0])


def test_an_unreadable_book_falls_back_to_listed_prices_and_never_posts(con, monkeypatch):
    import httpx

    _games(con)

    def throttled(slug, client=None):
        raise httpx.HTTPStatusError("429", request=httpx.Request("GET", "https://x"), response=httpx.Response(429))

    monkeypatch.setattr(pm, "top_of_book", throttled)
    monkeypatch.setattr(pm.time, "sleep", lambda s: None)
    priced = pm.price_open(con, 2026, pd.Timestamp("2026-12-25T00:00Z"), events=[_event()])
    yes, no = (priced[priced.side == s].iloc[0] for s in ("yes", "no"))
    assert (yes.ask, no.ask) == (0.46, 0.545) and priced.depth.isna().all()   # 1 - 0.455 bid
    assert k.picks(priced.assign(ev=0.5, edge=0.2)).empty
