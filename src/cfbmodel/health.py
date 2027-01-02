"""Health lights: is every feed fresh, did every game-day run happen, is anything left ungraded or unclosed?

Written to `<season>/postseason/health.md` at the end of each game-day run, and printed by `cfb health`.
Each line is OK, WARN or FAULT with the count behind it; a line that could not be computed is BLOCKED,
never OK. Nothing here changes a pick. Adapted from aliu2298/edge-machine's bot-health and feed-gap
checks (credited in `docs/PROCESS.md`).
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

ET = "America/New_York"
LIGHT = {"OK": "🟢 OK", "WARN": "🟡 WARN", "FAULT": "🔴 FAULT", "BLOCKED": "⚪ BLOCKED"}
SCORE_GRACE_H = 5          # a game is expected final this long after kickoff
FEED_STALE_H = 12          # on a day with games to come, an input older than this is stale
CLOSE_GRACE_MIN = 15       # a pick's close is written by the first run after kickoff


def _row(check, status, n, detail):
    return {"check": check, "status": status, "n": n, "detail": detail}


def _age_h(ts, now) -> float | None:
    return None if ts is None or pd.isna(ts) else (now - pd.Timestamp(ts).tz_convert("UTC")).total_seconds() / 3600


def _games(con, season):
    return con.execute("""SELECT game_id, away_team, home_team, start_date, home_points, away_points FROM games
                          WHERE season = ? AND season_type = 'postseason' AND home_division = 'fbs'
                          AND away_division = 'fbs'""", [season]).df()


def _picks(post_dir: Path) -> pd.DataFrame:
    frames = []
    for name, venue in (("kalshi.csv", "kalshi"), ("polymarket.csv", "polymarket"), ("sandbox.csv", "kalshi")):
        p = post_dir / name
        if p.exists():
            df = pd.read_csv(p, keep_default_na=False, na_values=[""])
            if len(df):
                frames.append(df.assign(file=name, venue=venue))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def check(con: duckdb.DuckDBPyConnection, season: int, post_dir: Path, now=None) -> list[dict]:
    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC")).tz_convert("UTC")
    out = []
    g = _games(con, season)
    g["start"] = pd.to_datetime(g.start_date, utc=True)
    upcoming = g[g.start > now]

    # scores
    due = g[(g.start < now - pd.Timedelta(hours=SCORE_GRACE_H)) & g.home_points.isna()]
    out.append(_row("final scores in", "FAULT" if len(due) else "OK", len(due),
                    "games over " + f"{SCORE_GRACE_H} hours past kickoff with no final score: "
                    + "; ".join(f"{r.away_team} vs {r.home_team}" for r in due.itertuples())
                    if len(due) else f"every game more than {SCORE_GRACE_H} hours past kickoff has a final score"))

    # inputs
    fresh = dict(con.execute("SELECT provider, max(fetched_at) FROM lines GROUP BY 1").fetchall())
    feeds = {"sportsbook lines (CFBD)": max((v for k, v in fresh.items() if k.startswith("cfbd:")), default=None),
             "SP+ projections": fresh.get("sp_sheet"), "BCF Toys FEI": fresh.get("bcftoys_close")}
    for venue, ts in con.execute("SELECT venue, max(captured_at) FROM venue_quotes GROUP BY 1").fetchall():
        feeds[f"{'Kalshi' if venue == 'kalshi' else 'Polymarket US'} quotes"] = ts
    for name, ts in feeds.items():
        age = _age_h(ts, now)
        if age is None:
            out.append(_row(f"{name} fresh", "BLOCKED", 0, "never fetched"))
            continue
        stale = len(upcoming) and age > FEED_STALE_H
        out.append(_row(f"{name} fresh", "WARN" if stale else "OK", 1,
                        f"last fetched {pd.Timestamp(ts).tz_convert(ET):%a %b %-d, %-I:%M %p} ET ({age:.1f} hours ago)"))

    # every game day had a run before its first kickoff (a missed run is a gap in the record, never refilled)
    caps = pd.to_datetime(pd.Series([r[0] for r in con.execute(
        "SELECT DISTINCT captured_at FROM venue_quotes").fetchall()]), utc=True)
    if len(caps):
        first_day = caps.min().tz_convert(ET).normalize()
        played = g[(g.start <= now)].copy()
        played["day"] = played.start.dt.tz_convert(ET).dt.normalize()
        days = played.groupby("day").start.min()
        days = days[days > caps.min()]          # a day whose first game came before any capture cannot be judged
        missed = [d for d, ko in days.items() if not ((caps < ko) & (caps >= ko - pd.Timedelta(hours=24))).any()]
        recent = [d for d in missed if d >= now.tz_convert(ET).normalize() - pd.Timedelta(days=3)]
        older = [d for d in missed if d not in recent]
        detail = (f"no quote captured in the 24 hours before the first kickoff on {', '.join(f'{d:%b %-d}' for d in recent)}"
                  if recent else "every game day in the last 3 days had a run before its first kickoff")
        if older:   # history: shown, never refilled, and no longer a live warning
            detail += f"; earlier days with no run before the first kickoff: {', '.join(f'{d:%b %-d}' for d in older)}"
        out.append(_row("a run before every game day's first kickoff", "WARN" if recent else "OK", len(missed),
                        f"{detail} ({len(days)} game days since quotes were first saved, {first_day:%b %-d})"))
    else:
        out.append(_row("a run before every game day's first kickoff", "BLOCKED", 0, "no venue quotes saved"))

    # kickoffs
    kp = post_dir / "kickoffs.csv"
    if kp.exists():
        k = pd.read_csv(kp, keep_default_na=False, na_values=[""])
        held = k[k.status.isin(["mismatch", "not on ESPN", "time not set"])]
        unchecked = int((k.status == "unchecked").sum())
        st = "WARN" if len(held) or unchecked else "OK"
        out.append(_row("kickoffs confirmed by ESPN", st, len(k),
                        f"{int((k.status == 'verified').sum())} of {len(k)} upcoming games verified"
                        + (f"; held: {'; '.join(f'{r.game} ({r.status})' for r in held.itertuples())}" if len(held) else "")
                        + (f"; {unchecked} unchecked (ESPN unreachable)" if unchecked else "")))
    else:
        out.append(_row("kickoffs confirmed by ESPN", "BLOCKED", 0, "kickoffs.csv not written yet"))

    # grades and closes on every pick
    p = _picks(post_dir)
    if len(p):
        p["ko"] = pd.to_datetime(p.kickoff, utc=True)
        final = set(g[g.home_points.notna()].game_id.astype(int))
        res = p.result.fillna("").astype(str).str.strip() if "result" in p else pd.Series("", index=p.index)
        ungraded = p[p.game_id.astype(int).isin(final) & (res == "")]
        out.append(_row("finished picks graded", "FAULT" if len(ungraded) else "OK", len(ungraded),
                        "; ".join(f"{r.file} {r.bet}" for r in ungraded.head(6).itertuples()) if len(ungraded)
                        else "every pick on a finished game is graded"))
        cp = post_dir / "closes.csv"
        have = pd.read_csv(cp, dtype={"market_id": str}) if cp.exists() else pd.DataFrame(columns=["venue", "market_id",
                                                                                               "side"])
        keys = set(zip(have.venue, have.market_id.astype(str), have.side))
        due = p[p.ko <= now - pd.Timedelta(minutes=CLOSE_GRACE_MIN)].drop_duplicates(["venue", "ticker", "side"])
        missing = due[[(r.venue, str(r.ticker), r.side) not in keys for r in due.itertuples()]]
        out.append(_row("closing price read for every started pick", "WARN" if len(missing) else "OK", len(missing),
                        f"{len(missing)} started picks without a close row (the next run reads them): "
                        + "; ".join(f"{r.file} {r.bet}" for r in missing.head(5).itertuples()) if len(missing)
                        else f"{len(due)} started picks, each with a close row (a close, or 'no close' when none exists)"))
    return out


def write(rows: list[dict], path: Path, now) -> Path:
    now = pd.Timestamp(now).tz_convert(ET)
    worst = next((s for s in ("FAULT", "WARN", "BLOCKED") if any(r["status"] == s for r in rows)), "OK")
    lines = [f"# Health · {now:%a %b %-d, %-I:%M %p} ET", "",
             f"Overall: **{LIGHT[worst]}**. Written by each game-day run (`cfb health` prints it). A FAULT needs a fix "
             "before the next run; a WARN is listed so it is seen; BLOCKED means the check could not run. Nothing "
             "here changes a posted pick.", "", "| Check | Status | Detail |", "|---|---|---|"]
    lines += [f"| {r['check']} | {LIGHT[r['status']]} | {r['detail']} |" for r in rows]
    path.write_text("\n".join(lines) + "\n")
    return path
