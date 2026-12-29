"""Closing prices (R004) and the evidence statistics."""

import numpy as np
import pandas as pd

from cfbmodel import closes, evidence

KO = pd.Timestamp("2026-12-28T19:00Z")
KO_TS = int(KO.timestamp())


def _candle(end, bid, ask):
    return {"end_period_ts": end, "yes_bid": {"close_dollars": f"{bid:.4f}"}, "yes_ask": {"close_dollars": f"{ask:.4f}"}}


def test_close_is_the_last_candle_at_or_before_kickoff():
    payload = {"candlesticks": [_candle(KO_TS - 1200, 0.50, 0.52), _candle(KO_TS - 60, 0.40, 0.42),
                                _candle(KO_TS, 0.38, 0.39), _candle(KO_TS + 60, 0.10, 0.12)]}
    c = closes.kalshi_candle_close(payload, KO_TS)
    assert (c["yes_bid"], c["yes_ask"], c["end"]) == (0.38, 0.39, KO_TS)        # the in-play candle is not used
    assert closes.kalshi_candle_close({"candlesticks": [_candle(KO_TS - 1200, 0.5, 0.52)]}, KO_TS) is None


def test_side_close_for_yes_and_no():
    assert closes.side_close(0.38, 0.40, "yes") == (0.39, 0.40)
    mid, ask = closes.side_close(0.38, 0.40, "no")
    assert round(mid, 4) == 0.61 and round(ask, 4) == 0.62
    assert closes.side_close(None, 0.40, "yes") == (None, None)


def test_update_writes_once_and_retries_blocked(tmp_path, con):
    post = tmp_path / "2026" / "postseason"
    post.mkdir(parents=True)
    pd.DataFrame({"game_id": [1, 2], "kickoff": [str(KO), str(KO + pd.Timedelta(days=3))], "ticker": ["T-A", "T-B"],
                  "side": ["yes", "no"]}).to_csv(post / "kalshi.csv", index=False)
    calls = []

    def fetch(ticker, ko):
        calls.append(ticker)
        if len(calls) == 1:
            raise TimeoutError("venue down")
        return {"status": "ok", "source": "kalshi candlesticks", "yes_bid": 0.40, "yes_ask": 0.42,
                "close_at": KO.isoformat(), "lead_min": 0.0}

    now = KO + pd.Timedelta(hours=1)
    r = closes.update(con, 2026, root=tmp_path, now=now, fetch=fetch)
    assert r["added"] == 0 and r["blocked"]                              # nothing written for a blocked read
    r = closes.update(con, 2026, root=tmp_path, now=now, fetch=fetch)
    assert r["added"] == 1                                               # T-B has not kicked off
    r = closes.update(con, 2026, root=tmp_path, now=now, fetch=fetch)
    assert r["added"] == 0 and calls == ["T-A", "T-A"]                   # written once, never asked again
    c = closes.read(post / "closes.csv")
    assert c.close.iloc[0] == 0.41 and c.close_ask.iloc[0] == 0.42


def test_clv_is_close_minus_ask():
    picks = pd.DataFrame({"ticker": ["T-A", "T-C"], "side": ["yes", "yes"], "ask": [0.35, 0.5]})
    c = pd.DataFrame({"venue": ["kalshi"], "market_id": ["T-A"], "side": ["yes"], "close": [0.41], "close_ask": [0.42],
                      "status": ["ok"]})
    out = closes.with_clv(picks, c, "kalshi")
    assert round(out.clv.iloc[0], 4) == 0.06 and round(out.clv_ask.iloc[0], 4) == 0.07
    assert np.isnan(out.clv.iloc[1])


def test_clustered_error_counts_a_game_once():
    x = [1.0, 1.0, -1.0, -1.0]
    _, plain_only = evidence.mean_se(x, [1, 2, 3, 4])
    _, clustered = evidence.mean_se(x, [1, 1, 2, 2])
    assert clustered > plain_only


def test_fair_floor_stops_a_lucky_favourites_streak():
    x = [0.08] * 15                                                       # 15 wins at about 93c, no spread at all
    _, se = evidence.mean_se(x, range(15), win_payout=[0.08] * 15)
    assert se > 0 and 0.08 / se < 2                                     # not a score of thousands


def test_evidence_test_checks():
    df = pd.DataFrame({"game_id": range(40), "kickoff": pd.date_range("2026-12-01", periods=40, tz="UTC"),
                       "units": [1.0, -0.5] * 20, "payout": [1.0] * 40})
    ev = evidence.evidence(df)
    assert ev["picks"] == 40 and ev["games"] == 40
    assert ev["checks"]["30+ picks"] and ev["checks"]["10+ games"] and ev["checks"]["both halves up"]
    assert not evidence.passes(evidence.evidence(df.iloc[:20]))


def test_bh_and_picks_needed():
    q = evidence.bh([0.01, 0.04, 0.03, np.nan])
    assert np.isnan(q[3]) and q[0] == 0.03 and q[1] == q[2] == 0.04
    assert evidence.picks_needed(0.10, 0.87) == 612                    # ((2 + 0.84) x 0.87 / 0.10)^2, rounded up
