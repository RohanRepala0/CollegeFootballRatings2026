"""The reviewer recomputes the record, regrades from scores and checks venue settlement."""

import numpy as np
import pandas as pd

from cfbmodel import review

SC = pd.DataFrame({"game_id": [1, 2, 3], "home_points": [24, 10, 30], "away_points": [17, 31, 30]})


def _bets(**kw):
    base = {"game_id": [1, 2, 1, 3], "market": ["spread", "spread", "total", "total"],
            "side": ["home", "away", "over", "under"], "line": [-6.5, -20.5, 40.5, 60.0], "price": [-110.0] * 4,
            "rule": ["r"] * 4, "game": ["g1", "g2", "g1", "g3"], "file": ["f"] * 4}
    base.update(kw)
    return pd.DataFrame(base)


def test_past_number_and_regrade_for_book_bets():
    b = _bets()
    # home -6.5 won by 7: +0.5; away -20.5 won by 21: +0.5; over 40.5 on 41: +0.5; under 60 on 60: push
    assert np.allclose(review.past_number(b, SC), [0.5, 0.5, 0.5, 0.0])
    assert review.regrade(b, SC).tolist() == ["win", "win", "win", "push"]


def _venue(**kw):
    base = {"game_id": [1, 1, 2], "market": ["winner", "total", "spread"], "side": ["no", "yes", "yes"],
            "strike": [0.0, 44.5, 6.5], "team_is_home": [True, None, False], "ask": [0.4, 0.5, 0.3],
            "cost": [0.42, 0.52, 0.32], "ticker": ["a", "b", "c"], "posted_at": ["t"] * 3,
            "game": ["g1", "g1", "g2"], "bet": ["away to win", "Over 44.5", "away -6.5"], "file": ["f"] * 3}
    base.update(kw)
    return pd.DataFrame(base)


def test_past_number_and_regrade_for_venue_contracts():
    v = _venue()
    # NO on the home team (home won by 7): -7; total 41 vs YES 44.5: -3.5; away (won by 21) YES over 6.5: +14.5
    assert np.allclose(review.past_number(v, SC), [-7.0, -3.5, 14.5])
    assert review.regrade(v, SC).tolist() == ["loss", "loss", "win"]


def test_row_checks_catch_a_wrong_grade_and_wrong_units():
    v = _venue(result=["loss", "win", "win"], units=[-1.0, (1 - .52) / .52, 1.0])   # 2nd grade wrong, 3rd units wrong
    found = {f["check"]: f for f in review.row_checks({"kalshi": v}, SC)}
    assert found["kalshi: grade"]["n"] == 1 and found["kalshi: units"]["n"] == 1
    ok = _venue(result=["loss", "loss", "win"], units=[-1.0, -1.0, (1 - .32) / .32])
    assert [f["severity"] for f in review.row_checks({"kalshi": ok}, SC)] == ["clean"]


def test_record_check_matches_and_mismatches(tmp_path):
    b = _bets(result=["win", "loss", "win", "push"], units=[100 / 110, -1.0, 100 / 110, 0.0], status="posted")
    readme = tmp_path / "README.md"
    readme.write_text("| | Signals | Record |\n|---|---:|---|\n| Live, posted before kickoff | 4 | 2–1–1, +0.82 units |\n")
    table, found = review.record_check({"live": b}, readme)
    assert table.set_index("group").loc["Live, posted before kickoff", "status"] == "MATCH"
    readme.write_text("| Live, posted before kickoff | 4 | 3–0–1, +2.73 units |\n")
    table, found = review.record_check({"live": b}, readme)
    assert table.status.iloc[0] == "MISMATCH" and found[0]["severity"] == "error"


def test_luck_yardstick():
    even = _bets(result=["win", "loss"] * 2, units=[100 / 110, -1.0] * 2)
    assert 0.4 < review.luck(even) < 0.9                     # 2-2 at -110: chance does as well often
    sweep = pd.concat([_bets()] * 5).assign(result="win", units=100 / 110)
    assert review.luck(sweep) < 0.001                        # 20-0: chance almost never does


class _Client:
    def __init__(self, markets):
        self.markets = markets

    def get(self, url, params=None):
        ticker = url.rsplit("/", 1)[-1]

        class R:
            status_code = 200

            def raise_for_status(s):
                return s

            def json(s):
                return {"market": self.markets[ticker]}
        return R()


def test_kalshi_settlement_match_mismatch_and_pending():
    v = _venue(kickoff=["2026-12-20 17:00:00+00:00"] * 2 + ["2026-12-30 17:00:00+00:00"],
               result=["loss", "win", None])
    markets = {"a": {"status": "finalized", "result": "yes", "expiration_value": "T1"},
               "b": {"status": "finalized", "result": "no", "expiration_value": "41"},   # we said win: mismatch
               "c": {"status": "active", "result": ""}}
    now = pd.Timestamp("2026-12-25T00:00Z")
    table, found = review.kalshi_settlement(v, SC, now, client=_Client(markets))
    status = dict(zip(table.pick, table.status))
    assert status == {"away to win": "MATCH", "Over 44.5": "MISMATCH"}     # the game not yet played is skipped
    assert any(f["severity"] == "error" for f in found)


def test_kalshi_settlement_flags_a_wrong_final_score():
    v = _venue(kickoff=["2026-12-20 17:00:00+00:00"] * 3, result=["loss", "loss", "win"])
    markets = {"a": {"status": "finalized", "result": "yes"},
               "b": {"status": "finalized", "result": "no", "expiration_value": "45"},   # venue says 45, we have 41
               "c": {"status": "finalized", "result": "yes", "expiration_value": "21"}}
    table, _ = review.kalshi_settlement(v, SC, pd.Timestamp("2026-12-25T00:00Z"), client=_Client(markets))
    row = table.set_index("pick").loc["Over 44.5"]
    assert row.status == "MISMATCH" and "45" in row.note
    assert table.set_index("pick").loc["away -6.5", "status"] == "MATCH"


def test_kalshi_settlement_spread_number_is_the_winners_margin():
    # Kalshi settles every spread market of a game on the winner's margin, unsigned (Utah 35, Miami 18: 17 on
    # both the Miami and the Utah markets). A pick on the team that lost still reconciles; a wrong margin does not.
    v = _venue(game_id=[2, 2, 2], market=["spread"] * 3, side=["yes"] * 3, strike=[6.5] * 3,
               team_is_home=[True] * 3, ticker=["h1", "h2", "h3"], bet=["home -6.5", "home -6.5 b", "home -6.5 c"],
               kickoff=["2026-12-20 17:00:00+00:00"] * 3, result=["loss"] * 3)
    markets = {"h1": {"status": "finalized", "result": "no", "expiration_value": "21"},
               "h2": {"status": "finalized", "result": "no", "expiration_value": "20"},
               "h3": {"status": "finalized", "result": "yes", "expiration_value": "21"}}
    table, _ = review.kalshi_settlement(v, SC, pd.Timestamp("2026-12-25T00:00Z"), client=_Client(markets))
    status = dict(zip(table.pick, table.status))
    assert status == {"home -6.5": "MATCH", "home -6.5 b": "MISMATCH", "home -6.5 c": "MISMATCH"}
