"""Non-playoff bowl games are priced from the market alone (rules R002 and R003)."""

from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest

from cfbmodel import bowls, db, weekly
from cfbmodel.distribution.normal import DiscretizedNormal

NOW = datetime(2026, 12, 20, tzinfo=timezone.utc)


def test_playoff_notes():
    assert bowls.is_playoff("CFP Semifinal at the Rose Bowl Game")
    assert bowls.is_playoff("College Football Playoff Quarterfinal at the Vrbo Fiesta Bowl")
    assert bowls.is_playoff("CFP National Championship Pres. by AT&T")
    assert not bowls.is_playoff("Valero Alamo Bowl")
    assert not bowls.is_playoff("")
    assert not bowls.is_playoff(None)


def _games(con):
    rows = [{"game_id": gid, "season": 2026, "week": 1, "season_type": st, "start_date": pd.Timestamp("2026-12-29T21:00Z"),
             "home_id": 2 * gid, "away_id": 2 * gid + 1, "home_team": f"H{gid}", "away_team": f"A{gid}",
             "neutral_site": True, "home_division": "fbs", "away_division": "fbs", "home_points": None,
             "away_points": None} for gid, st in ((1, "postseason"), (2, "postseason"), (3, "postseason"))]
    db.insert_df(con, "games", pd.DataFrame(rows))
    db.insert_df(con, "lines", pd.DataFrame([{"game_id": g, "provider": "cfbd:DraftKings", "snapshot": "close",
                                              "home_spread": -3.0, "total": 55.0, "fetched_at": NOW} for g in (1, 2, 3)]))
    db.insert_df(con, "source_projections", pd.DataFrame([
        {"game_id": g, "source": "sp_plus", "exp_margin": 12.0, "home_win_prob": None, "exp_total": 48.0,
         "includes_hfa": True, "published_at": NOW, "fetched_at": NOW, "raw_ref": "t"} for g in (1, 2, 3)]))


def test_market_only_ids_skip_playoff_games_and_class_unknown_notes_as_bowls(con):
    _games(con)
    notes = {1: "Valero Alamo Bowl", 2: "CFP Semifinal at the Rose Bowl Game"}      # game 3 has no note
    assert bowls.market_only_ids(con, 2026, "postseason", notes) == {1, 3}
    assert bowls.market_only_ids(con, 2026, "regular", notes) == set()


def test_bet_card_prices_bowls_from_the_market_and_playoff_games_from_the_blend(con):
    _games(con)
    dist = DiscretizedNormal().fit(np.zeros(200), np.random.default_rng(0).normal(0, 15, 200))
    params = {"weights": {"sp_plus": 1.0}, "alpha": 0.5}
    card = weekly.bet_card(con, 2026, 1, params, dist, books=["draftkings"], season_type="postseason",
                           market_only={1})
    home = card[card.side == "home"].set_index("game_id")
    assert home.loc[1, "model_margin"] == pytest.approx(3.0) and bool(home.loc[1, "market_only"])
    assert home.loc[2, "model_margin"] == pytest.approx(0.5 * 3.0 + 0.5 * 12.0)       # the blend, unchanged
    # priced from the market alone, the home side at the market's own number has no edge beyond the vig
    assert home.loc[1, "ev"] < 0
