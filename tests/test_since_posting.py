"""Open venue picks are shown next to the venue's latest quote; a big fall in fair value is flagged."""

import pandas as pd

from cfbmodel import db, publish

NOW = pd.Timestamp("2026-12-29T06:00Z")


def _picks():
    return pd.DataFrame({
        "kickoff": ["2026-12-30 16:30:00+00:00", "2026-12-30 20:00:00+00:00", "2026-12-28 19:00:00+00:00",
                    "2026-12-30 16:30:00+00:00"],
        "game": ["Louisville vs Auburn", "Penn State vs Kentucky", "Army vs Virginia Tech", "Louisville vs Auburn"],
        "bet": ["Louisville to win", "Penn State to win", "Over 50.5", "Louisville +7.5"],
        "ticker": ["T-AUB", "T-UK", "T-ARMY", "T-SPR"], "side": ["no", "no", "no", "yes"],
        "ask": [0.29, 0.41, 0.46, 0.40], "model": [0.32, 0.449, 0.50, 0.45],
        "status": ["posted", "posted", "posted", "posted"], "result": [None, None, None, None]})


def test_latest_quote_and_flag(con):
    t0, t1 = NOW - pd.Timedelta(hours=10), NOW - pd.Timedelta(hours=2)
    db.insert_df(con, "venue_quotes", pd.DataFrame([
        {"captured_at": t0, "venue": "kalshi", "market_id": "T-AUB", "side": "no", "ask": 0.25, "fair": 0.27},
        {"captured_at": t1, "venue": "kalshi", "market_id": "T-AUB", "side": "no", "ask": 0.21, "fair": 0.229},
        {"captured_at": t1, "venue": "kalshi", "market_id": "T-AUB", "side": "yes", "ask": 0.80, "fair": 0.771},
        {"captured_at": t1, "venue": "kalshi", "market_id": "T-UK", "side": "no", "ask": 0.35, "fair": 0.419},
        {"captured_at": t1, "venue": "polymarket", "market_id": "T-UK", "side": "no", "ask": 0.10, "fair": 0.10}]))
    sp = publish.since_posting(con, _picks(), "kalshi", NOW).set_index("bet")
    assert "Over 50.5" not in sp.index                                   # kicked off already: not open
    assert sp.loc["Louisville to win", "ask_now"] == 0.21 and sp.loc["Louisville to win", "fair_now"] == 0.229
    assert sp.loc["Penn State to win", "fair_now"] == 0.419              # Kalshi's quote, not Polymarket's
    assert pd.isna(sp.loc["Louisville +7.5", "fair_now"])                # no quote is shown as such, not guessed
    md = "\n".join(publish._since_posting_md(sp.reset_index()))
    lou = next(line for line in md.splitlines() if "Louisville to win" in line)
    pen = next(line for line in md.splitlines() if "Penn State to win" in line)
    assert "-9.1 pts" in lou and "Check news" in lou                     # 32.0% -> 22.9%
    assert "-3.0 pts" in pen and "Check news" not in pen
    assert "no quote" in next(line for line in md.splitlines() if "Louisville +7.5" in line)


def test_blank_result_from_grade_counts_as_open(con):
    p = _picks().assign(result=["", "", "", "win"])                     # what kalshi.grade writes
    assert set(publish.since_posting(con, p, "kalshi", NOW).bet) == {"Louisville to win", "Penn State to win"}


def test_nothing_open_writes_nothing(con):
    assert publish._since_posting_md(publish.since_posting(con, _picks().iloc[[2]], "kalshi", NOW)) == []
