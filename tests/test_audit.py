"""The leak and timing audit finds planted faults and passes clean data (course 201's exam idea)."""

import json
import subprocess

import numpy as np
import pandas as pd

from cfbmodel import audit


def _games(n=600, seed=0):
    rng = np.random.default_rng(seed)
    start = pd.Timestamp("2025-09-01T17:00Z")
    rows = []
    for i in range(n):
        hp, ap = int(rng.integers(0, 50)), int(rng.integers(0, 50))
        rows.append({"game_id": 1000 + i, "season": 2025, "home_id": 2 * i, "away_id": 2 * i + 1,
                     "home_points": hp, "away_points": ap + (1 if hp == ap else 0),
                     "start_date": start + pd.Timedelta(hours=3 * i)})
    return pd.DataFrame(rows)


def test_twins_found_with_teams_swapped_and_start_shifted():
    g = _games(20)
    copy = g.iloc[[3]].copy()
    copy["game_id"], copy["start_date"] = 9999, copy.start_date + pd.Timedelta(hours=26)   # next calendar day
    copy["home_id"], copy["away_id"] = g.iloc[3].away_id, g.iloc[3].home_id               # either way round
    copy["home_points"], copy["away_points"] = g.iloc[3].away_points, g.iloc[3].home_points
    twins = audit.twins_by_result(pd.concat([g, copy]))
    assert set(twins.game_id) == {1003, 9999} and set(twins.keep_id) == {1003}
    assert audit.dedupe(pd.concat([g, copy]), twins).game_id.nunique() == 20


def test_rematch_weeks_apart_is_not_a_twin():
    g = _games(5)
    again = g.iloc[[0]].copy()
    again["game_id"], again["start_date"] = 5000, again.start_date + pd.Timedelta(days=60)
    assert audit.twins_by_result(pd.concat([g, again])).empty


def _resid_frame(leak: float, n=800, seed=1):
    rng = np.random.default_rng(seed)
    mkt = rng.normal(3, 14, n)                           # home sides are favoured on average
    resid = rng.normal(0, 15, n)
    honest = mkt + rng.normal(0, 4, n)                  # tracks the market strongly, knows nothing more
    leaked = 0.5 * mkt + rng.normal(0, 8, n) + leak * resid   # a weak input that has seen part of the miss
    return pd.DataFrame({"season": 2025, "mkt_margin": mkt, "resid": resid, "honest": honest, "leaked": leaked})


def test_quiet_leak_found_and_strong_honest_input_cleared():
    df = _resid_frame(leak=0.15)
    out = audit.residual_leak(df, ["honest", "leaked"]).set_index(["input", "season"])
    assert out.loc[("honest", "all"), "verdict"] != "LEAK"
    assert out.loc[("leaked", "all"), "verdict"] == "LEAK"
    # the leaked input looks weaker than the close on a raw correlation with the result, yet is caught
    margin = df.mkt_margin + df.resid
    assert abs(np.corrcoef(df.leaked, margin)[0, 1]) < abs(np.corrcoef(df.mkt_margin, margin)[0, 1])
    assert (out.control == "ok").all()


def test_residual_sanity_flags_a_sign_error():
    df = _resid_frame(0.0)
    assert (audit.residual_sanity(df).flag == "ok").all()
    margin = df.mkt_margin + df.resid
    flipped = df.assign(resid=margin + df.mkt_margin)          # the close's spread added with the wrong sign
    out = audit.residual_sanity(flipped)
    assert (out.flag == "CHECK").all() and (out.sd_resid > 22).all()


def test_walk_forward(tmp_path):
    p = tmp_path / "params.json"
    p.write_text(json.dumps({"seasons": [2021, 2022, 2025]}))
    assert audit.walk_forward(p, 2026, [2025])[0]["severity"] == "clean"
    p.write_text(json.dumps({"seasons": [2024, 2026]}))
    assert audit.walk_forward(p, 2026, [2025])[0]["severity"] == "error"
    assert audit.walk_forward(tmp_path / "missing.json", 2026, [2025])[0]["severity"] == "blocked"


def _repo(tmp_path, rows):
    root = tmp_path / "repo"
    (root / "2026" / "postseason").mkdir(parents=True)
    pd.DataFrame(rows).to_csv(root / "2026" / "postseason" / "kalshi.csv", index=False)
    for cmd in (["init", "-q"], ["add", "."], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "picks"]):
        subprocess.run(["git", "-C", str(root), *cmd], check=True)
    return root


def test_live_pick_stamped_after_kickoff_is_an_error(tmp_path):
    rows = [{"game": "A vs B", "bet": "A to win", "kickoff": "2026-12-28 19:00:00+00:00",
             "posted_at": "2026-12-27T13:00:00+00:00", "status": "posted"},
            {"game": "C vs D", "bet": "Over 50.5", "kickoff": "2026-12-28 19:00:00+00:00",
             "posted_at": "2026-12-28T19:00:00+00:00", "status": "posted"},          # exactly at kickoff
            {"game": "E vs F", "bet": "Under 40.5", "kickoff": "2026-12-20 19:00:00+00:00",
             "posted_at": "2026-12-22T10:00:00+00:00", "status": "backfilled"}]     # backtest: not live
    root = _repo(tmp_path, rows)
    picks, found = audit.live_pick_timing(root, 2026, use_github=False)
    assert len(picks) == 2
    by = {f["check"]: f for f in found}
    assert by["live pick stamped at or after kickoff"]["n"] == 1
    assert by["pushed before kickoff"]["severity"] == "blocked"        # not read is never a pass
    assert picks.commit.notna().all()
