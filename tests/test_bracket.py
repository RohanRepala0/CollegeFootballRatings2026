"""Playoff bracket: market ratings, simulation bookkeeping, fair odds and the Kalshi comparison."""

import numpy as np
import pandas as pd
import pytest

from cfbmodel import bracket as br


def test_fair_american():
    assert br.fair_american(0.5) == "-100"
    assert br.fair_american(0.25) == "+300"
    assert br.fair_american(0.75) == "-300"


def test_market_ratings_recover_a_consistent_set_of_spreads():
    rng = np.random.default_rng(3)
    true = rng.normal(0, 10, 12)
    true -= true.mean()
    rows = []
    for i in range(400):
        h, a = rng.choice(12, 2, replace=False)
        neutral = bool(rng.random() < 0.2)
        rows.append({"game_id": i, "home_id": int(h), "away_id": int(a), "neutral_site": neutral, "week": 1 + i // 40,
                     "season_type": "regular", "start_date": pd.Timestamp("2026-09-01", tz="UTC") + pd.Timedelta(days=i // 4),
                     "mkt_margin": true[h] - true[a] + (0 if neutral else 2.5)})
    r, h = br.market_ratings(pd.DataFrame(rows))
    assert h == pytest.approx(2.5, abs=1e-3)
    assert max(abs(r[t] - true[t]) for t in range(12)) < 1e-3


def _teams():
    strengths = {"A": 20.0, "B": 0.0, "C": 10.0, "D": 5.0, "E": 15.0, "F": 1.0, "G": 3.0, "H": 2.0}
    return {k: br.TeamModel(k, i, v, None) for i, (k, v) in enumerate(strengths.items())}


def test_simulation_probabilities_add_up():
    b = br.Bracket([("A", "B"), ("C", "D"), ("E", "F"), ("G", "H")], ["q1", "q2", "q3", "q4"], ["s1", "s2"])
    sim = br.simulate(b, _teams(), [0.8, 0.6, 0.7, 0.5], k=0.1, alpha=1.0, line_rmse=3.0, n=50_000)
    assert sum(sim["title"].values()) == pytest.approx(1.0)
    assert sum(sim["final"].values()) == pytest.approx(2.0)
    assert sum(sim["semis"].values()) == pytest.approx(4.0)
    assert sum(sim["matchups"].values()) == pytest.approx(1.0)
    assert sim["semis"]["A"] == pytest.approx(0.8, abs=0.01)
    # a team on the other half can only meet A in the final; the bracket halves never mix
    assert ("A", "C") not in sim["matchups"] and ("A", "E") in sim["matchups"]
    for (a, c), v in sim["matchups"].items():
        won = sim["final_results"].get((a, c, a), 0) + sim["final_results"].get((a, c, c), 0)
        assert won == pytest.approx(v)


def test_certain_quarterfinals_and_a_dominant_team():
    b = br.Bracket([("A", "B"), ("C", "D"), ("E", "F"), ("G", "H")], ["q1", "q2", "q3", "q4"], ["s1", "s2"])
    teams = _teams()
    teams["A"].market = 80.0
    sim = br.simulate(b, teams, [1.0, 1.0, 1.0, 1.0], k=0.1, alpha=1.0, line_rmse=0.0, n=20_000)
    assert sim["title"]["A"] > 0.99 and sim["semis"]["B"] == 0.0


def test_compare_takes_the_better_side_and_applies_the_bar():
    sim = {"title": {"A": 0.30, "B": 0.70}, "final": {}, "semis": {}, "matchups": {}}
    quotes = pd.DataFrame([
        {"market": "title", "key": "A", "ticker": "TA", "yes_bid": 0.22, "yes_ask": 0.24, "bid_size": 500, "ask_size": 500,
         "fee_rate": 0.07},
        {"market": "title", "key": "B", "ticker": "TB", "yes_bid": 0.75, "yes_ask": 0.76, "bid_size": 500, "ask_size": 5,
         "fee_rate": 0.07}])
    c = br.compare(sim, quotes).set_index("contract")
    assert c.loc["A", "side"] == "yes" and bool(c.loc["A", "pick"])
    # B: NO at 25c for a 30% chance clears EV and edge, but the YES side's depth is what backs NO here
    assert c.loc["B", "side"] == "no" and c.loc["B", "depth"] == 500
