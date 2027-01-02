"""Kickoff check: every game's CFBD start time against ESPN's scoreboard before a pick is posted.

`cfb audit` proves each pick reached GitHub before kickoff, but it reads kickoff from CFBD, the same source
that set the posting cut-off: two parts of this code agreeing proves consistency, not correctness. ESPN is an
independent clock (its event ids are CFBD's game ids). A pick is posted only when ESPN lists the game with a
set time within 15 minutes of CFBD's; otherwise the game is held for that run, listed, and priced again next
run. When ESPN cannot be reached, CFBD's time is used alone and the run says so (status "unchecked").

The latest check is written to `<season>/postseason/kickoffs.csv`. Adapted from aliu2298/edge-machine, whose
production feed publishes only leads with a verified start time (credited in `docs/PROCESS.md`).
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

ESPN = "https://site.api.espn.com/apis/site/v2/sports/football/college-football/scoreboard"
TOLERANCE_MIN = 15
HOLD = ("mismatch", "not on ESPN", "time not set")
COLS = ["game_id", "game", "cfbd_kickoff", "espn_kickoff", "diff_min", "status", "checked_at"]


def fetch_espn(client=None, season_type: int = 3) -> dict[int, dict]:
    """{game id: {"kickoff", "time_valid", "state"}} for every FBS game on ESPN's postseason scoreboard."""
    import httpx

    client = client or httpx.Client(timeout=30)
    r = client.get(ESPN, params={"seasontype": season_type, "groups": 80, "limit": 400})
    r.raise_for_status()
    out = {}
    for ev in r.json().get("events", []):
        comp = (ev.get("competitions") or [{}])[0]
        out[int(ev["id"])] = {"kickoff": pd.Timestamp(ev["date"]).tz_convert("UTC"),
                              "time_valid": bool(comp.get("timeValid", True)),
                              "state": ((ev.get("status") or {}).get("type") or {}).get("name", "")}
    return out


def check(con: duckdb.DuckDBPyConnection, season: int, espn: dict[int, dict] | None, now) -> pd.DataFrame:
    """One row per upcoming FBS postseason game: CFBD's kickoff, ESPN's, the gap and a status."""
    now = pd.Timestamp(now).tz_convert("UTC")
    g = con.execute("""SELECT game_id, away_team, home_team, neutral_site, start_date FROM games
                       WHERE season = ? AND season_type = 'postseason' AND home_division = 'fbs'
                       AND away_division = 'fbs' AND start_date > ? ORDER BY start_date""",
                    [season, now.to_pydatetime()]).df()
    rows = []
    for r in g.itertuples():
        cfbd = pd.Timestamp(r.start_date).tz_convert("UTC")
        e = (espn or {}).get(int(r.game_id))
        if espn is None:
            status, ek, diff = "unchecked", None, None
        elif e is None:
            status, ek, diff = "not on ESPN", None, None
        else:
            ek, diff = e["kickoff"], round((e["kickoff"] - cfbd).total_seconds() / 60, 1)
            status = ("time not set" if not e["time_valid"] else
                      "verified" if abs(diff) <= TOLERANCE_MIN else "mismatch")
        rows.append({"game_id": int(r.game_id),
                     "game": f"{r.away_team} {'vs' if r.neutral_site else 'at'} {r.home_team}",
                     "cfbd_kickoff": cfbd.isoformat(), "espn_kickoff": ek.isoformat() if ek is not None else "",
                     "diff_min": diff, "status": status, "checked_at": now.isoformat()})
    return pd.DataFrame(rows, columns=COLS)


def held(chk: pd.DataFrame) -> set[int]:
    return set(chk[chk.status.isin(HOLD)].game_id.astype(int)) if len(chk) else set()


def run(con: duckdb.DuckDBPyConnection, season: int, post_dir: Path, now, client=None) -> tuple[pd.DataFrame, str]:
    """Check every upcoming game, write kickoffs.csv, and return (the check, a warning or "")."""
    warn = ""
    try:
        espn = fetch_espn(client)
    except Exception as e:  # noqa: BLE001 -- ESPN down: CFBD's time alone, and the run says so
        espn, warn = None, f"ESPN scoreboard unreachable ({type(e).__name__}): kickoffs unchecked, CFBD's used alone"
    chk = check(con, season, espn, now)
    post_dir.mkdir(parents=True, exist_ok=True)
    chk.to_csv(post_dir / "kickoffs.csv", index=False)
    return chk, warn
