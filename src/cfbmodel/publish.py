"""Week folders: <season>/week-NN/ with the week's ratings and actionable bets.

    2026/README.md            season record and an index of weeks
    2026/week-07/README.md    the week's bets, then results once the games are final
    2026/week-07/bets.csv
    2026/week-07/ratings.md   every game: line, model line, win %, SP+/BCF, totals
    2026/week-07/ratings.csv

A week is written once. Its bets and ratings are then frozen: re-running only
fills in final scores and results, so a posted pick can never be changed after
the fact (and the git history shows when each week was committed). A bet written
after its game kicked off is marked `backfilled` (shown as "backtest"): those come from the
walk-forward record and are never presented as posted before kickoff.

Rules. A live week posts the record's headline rule (totals at the early-week
SP+-sheet O/U, `record.week_picks`) and any spread side that clears the EV bar at
your books' current numbers (`weekly.bet_card`). A backtest week posts the
record's signals for that week (`record.season_record`). All signals are 1 unit;
spreads at the book's price, totals at -110.
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from . import config, review
from .backtest import BacktestConfig
from .conventions import american_to_decimal, bet_outcome
from .db import utcnow
from .record import _fmt_line, season_record, week_picks
from .totals import total_outcome

RULES = {
    ("total", "early"): "Totals, early number",
    ("total", "close"): "Totals, closing number",
    ("spread", "close"): "Spreads, closing number",
    ("spread", "early"): "Spreads, early number",
    ("spread", "book"): "Spreads, your book now",
}
BET_COLS = ["season", "week", "game_id", "kickoff", "game", "rule", "market", "side", "line", "price", "pick",
            "model", "ev", "now_book", "now_line", "now_ev", "posted_at", "status", "final", "result", "units"]
BOOK_NAMES = {"draftkings": "DraftKings", "fanduel": "FanDuel", "fanatics": "Fanatics"}


def week_dir(season: int, week: int, root: Path | None = None) -> Path:
    return (root or config.ROOT) / str(season) / f"week-{week:02d}"


def _et(ts) -> str:
    return pd.Timestamp(ts).tz_convert("America/New_York").strftime("%a %b %-d, %-I:%M %p ET")


def _game(r) -> str:
    return f"{r.away_team} {'vs' if r.neutral_site else 'at'} {r.home_team}"


# ---------------------------------------------------------------- building a week


def ratings(con: duckdb.DuckDBPyConnection, cfg: BacktestConfig, season: int, week: int, params: dict,
            dist, season_type: str = "regular") -> pd.DataFrame:
    """One row per game: your book's spread, the model's line and win probability, each source's
    projection, and totals (early O/U, current consensus, model total)."""
    from .blend import point_in_time_projections
    from .weekly import bet_card

    card = bet_card(con, season, week, params, dist, season_type=season_type)
    if card.empty:
        return pd.DataFrame()
    home = card[card.side == "home"].set_index("game_id")
    games = con.execute("SELECT * FROM games WHERE season = ? AND week = ? AND season_type = ?",
                        [season, week, season_type]).df().set_index("game_id")
    proj = point_in_time_projections(con, games.reset_index(), log=False)
    margin = proj.pivot_table(index="game_id", columns="source", values="exp_margin", aggfunc="last")
    total = proj.pivot_table(index="game_id", columns="source", values="exp_total", aggfunc="last")
    tot = week_picks(con, cfg, season, week, season_type)
    tot = tot.set_index("game_id") if len(tot) else pd.DataFrame()
    rows = []
    for gid, c in home.iterrows():
        g = games.loc[gid]
        if g.home_division != "fbs" and g.away_division != "fbs":   # no projections: the model is the market
            continue
        t = tot.loc[gid] if gid in tot.index else None
        rows.append({
            "game_id": int(gid), "kickoff": pd.Timestamp(g.start_date).tz_convert("UTC"),
            "away_team": g.away_team, "home_team": g.home_team, "neutral_site": bool(g.neutral_site),
            "book": c.priced_at, "home_spread": c.line, "model_margin": c.model_margin,
            "home_win_prob": c.home_ml_prob,
            "sp_plus_margin": margin.loc[gid].get("sp_plus") if gid in margin.index else np.nan,
            "bcftoys_margin": margin.loc[gid].get("bcftoys") if gid in margin.index else np.nan,
            "early_total": t.early_total if t is not None else np.nan,
            "current_total": t.current_total if t is not None else np.nan,
            "sp_plus_total": total.loc[gid].get("sp_plus") if gid in total.index else np.nan,
            "bcftoys_total": total.loc[gid].get("bcftoys") if gid in total.index else np.nan,
            "model_total": t.model_total if t is not None else np.nan,
            "away_points": g.away_points, "home_points": g.home_points,
        })
    return pd.DataFrame(rows).sort_values(["kickoff", "game_id"]).reset_index(drop=True)


def live_bets(con: duckdb.DuckDBPyConnection, cfg: BacktestConfig, season: int, week: int, params: dict,
              dist, season_type: str = "regular") -> pd.DataFrame:
    """Bets a live week posts: totals at the early O/U (headline rule) and spread sides that clear
    the EV bar at your books' current numbers."""
    from .weekly import bet_card

    games = con.execute("SELECT game_id, start_date, home_team, away_team, neutral_site FROM games "
                        "WHERE season = ? AND week = ? AND season_type = ?",
                        [season, week, season_type]).df().set_index("game_id")
    rows = []
    tot = week_picks(con, cfg, season, week, season_type)
    for r in (tot[tot.pick].itertuples() if len(tot) else []):
        g = games.loc[r.game_id]
        rows.append({"game_id": r.game_id, "kickoff": g.start_date, "game": _game(g), "market": "total",
                     "timing": "early", "side": r.side, "line": r.early_total, "price": -110.0,
                     "pick": f"{r.side.title()} {r.early_total:g}", "model": f"total {r.model_total:.1f}",
                     "ev": r.ev, "now_book": r.now_book, "now_line": r.now_line, "now_ev": r.now_ev})
    card = bet_card(con, season, week, params, dist, season_type=season_type)
    for r in (card[(card.stake_units > 0) & (card.status == "upcoming")].itertuples() if len(card) else []):
        g = games.loc[r.game_id]
        team = g.home_team if r.side == "home" else g.away_team
        rows.append({"game_id": r.game_id, "kickoff": g.start_date, "game": _game(g), "market": "spread",
                     "timing": "book", "side": r.side, "line": r.line, "price": float(r.price),
                     "pick": f"{team} {_fmt_line(r.line)} ({r.priced_at})", "model": f"margin {r.model_margin:+.1f}",
                     "ev": r.ev, "now_book": r.priced_at, "now_line": r.line, "now_ev": r.ev})
    return pd.DataFrame(rows)


def backtest_bets(rec: dict, week: int) -> pd.DataFrame:
    p = pd.DataFrame([x for x in rec["picks"] if x["week"] == week])
    if p.empty:
        return p
    return pd.DataFrame({"game_id": p.game_id, "kickoff": pd.to_datetime(p.start_date, utc=True), "game": p.game,
                         "market": p.market, "timing": p.timing, "side": p.side, "line": p.line, "price": -110.0,
                         "pick": p.pick, "model": "", "ev": p.ev})


def _grade(bets: pd.DataFrame, con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    if bets.empty:
        return bets
    scores = con.execute(f"""SELECT game_id, home_points, away_points, home_team, away_team FROM games
                             WHERE game_id IN ({','.join(str(int(g)) for g in bets.game_id)})""").df().set_index("game_id")
    out = bets.copy()
    finals, results, units = [], [], []
    for b in out.itertuples():
        s = scores.loc[b.game_id] if b.game_id in scores.index else None
        if s is None or pd.isna(s.home_points):
            finals.append(""); results.append(""); units.append(np.nan)
            continue
        if b.market == "total":
            res = total_outcome(int(s.home_points + s.away_points), b.side, b.line)
        else:
            res = bet_outcome(int(s.home_points - s.away_points), b.side, b.line)
        finals.append(f"{s.away_team} {int(s.away_points)}, {s.home_team} {int(s.home_points)}")
        results.append(res)
        units.append({"win": american_to_decimal(b.price) - 1, "push": 0.0, "loss": -1.0}[res])
    out["final"], out["result"], out["units"] = finals, results, units
    return out


# ---------------------------------------------------------------- writing


def _fmt(x, nd=1, signed=False):
    if x is None or (isinstance(x, float) and np.isnan(x)) or pd.isna(x):
        return "—"
    return f"{x:+.{nd}f}" if signed else f"{x:.{nd}f}"


def _side_line(r, margin) -> str:
    if pd.isna(margin):
        return "—"
    if abs(margin) < 0.05:
        return "even"
    return f"{r.home_team if margin > 0 else r.away_team} by {abs(margin):.1f}"


def _book_line(r) -> str:
    if pd.isna(r.home_spread):
        return "—"
    if r.home_spread == 0:
        return "PK"
    team = r.home_team if r.home_spread < 0 else r.away_team
    return f"{team} −{abs(r.home_spread):g}"


def _ratings_md(rt: pd.DataFrame, season: int, week: int, asof: datetime, title: str | None = None) -> str:
    lines = [f"# {title or f'{season} · Week {week} ratings'}\n",
             f"Lines as of {_et(asof)}. Model = SP+ and BCF Toys FEI blended with the market (it leans about 94% on "
             "the market for spreads). Win % is the favorite's chance to win outright.\n",
             "| Kickoff | Game | Line | Model | Win % | SP+ | BCF | Early O/U | Now | Model total | Final |",
             "|---|---|---|---|---:|---|---|---:|---:|---:|---|"]
    for r in rt.itertuples():
        fav = max(r.home_win_prob, 1 - r.home_win_prob) if pd.notna(r.home_win_prob) else np.nan
        favteam = (r.home_team if r.home_win_prob >= 0.5 else r.away_team) if pd.notna(r.home_win_prob) else ""
        final = (f"{int(r.away_points)}–{int(r.home_points)}" if pd.notna(r.home_points) else "")
        lines.append(f"| {_et(r.kickoff)} | {r.away_team} {'vs' if r.neutral_site else 'at'} {r.home_team} | "
                     f"{_book_line(r)} | {_side_line(r, r.model_margin)} | "
                     f"{'—' if np.isnan(fav) else f'{fav:.0%} {favteam}'} | {_side_line(r, r.sp_plus_margin)} | "
                     f"{_side_line(r, r.bcftoys_margin)} | {_fmt(r.early_total)} | {_fmt(r.current_total)} | "
                     f"{_fmt(r.model_total)} | {final} |")
    return "\n".join(lines) + "\n"


def _record_line(b: pd.DataFrame) -> str:
    g = b[b.result.isin(["win", "loss", "push"])]
    if g.empty:
        return "no results yet"
    w, l, p = (g.result == "win").sum(), (g.result == "loss").sum(), (g.result == "push").sum()
    return f"{w}–{l}{f'–{p}' if p else ''}, {g.units.sum():+.2f} units"


def _record_row(label: str, b: pd.DataFrame, sc: pd.DataFrame) -> str:
    st = review.summary(b, sc)
    return (f"| {label} | {len(b)} | {_record_line(b)} | {review.past_number_cell(st)} | "
            f"{review.luck_cell(st)} |")


def _week_readme(bets: pd.DataFrame, rt: pd.DataFrame, season: int, week: int) -> str:
    posted = pd.Timestamp(bets.posted_at.iloc[0]) if len(bets) else None
    parts = [f"# {season} · Week {week}\n"]
    if len(bets):
        n_bf = int((bets.status == "backfilled").sum())
        if n_bf == len(bets):
            parts.append(f"Backtest week: the model, fit on seasons before {season} only, applied to this week's "
                         "games.\n")
        elif n_bf:
            parts.append(f"Live: posted {_et(posted)}. {n_bf} of {len(bets)} signals are backtest (their games had "
                         "already kicked off).\n")
        else:
            parts.append(f"Live: posted {_et(posted)}, before every signal's kickoff. Signals are frozen once "
                         "posted; only results are added.\n")
        show_now = "now_ev" in bets and bets.now_ev.notna().any()
        parts += ["## Signals\n", "1 unit each. Totals at −110 at the early-week number from SP+'s sheet; spreads at "
                  "the listed book's price.\n"]
        if show_now:
            parts.append("**Now** is the best number at your books when this was posted (DraftKings is the only one "
                         "of them CFBD carries, at −110) and the same bet's EV there. The record grades every signal "
                         "at its listed number, but if Now is below +2%, the edge was already gone when this was posted.\n")
        parts += [f"| Kickoff | Game | Bet | Rule | Model | EV |{' Now |' if show_now else ''} Result |",
                  f"|---|---|---|---|---|---:|{'---|' if show_now else ''}---|"]
        for b in bets.sort_values("kickoff").itertuples():
            res = {"win": "✅ W", "loss": "❌ L", "push": "➖ P"}.get(b.result, "pending")
            res = f"{res} ({b.units:+.2f}) · {b.final}" if b.result else res
            model = b.model if isinstance(b.model, str) and b.model else "—"
            now = ""
            if show_now:
                now = "—" if pd.isna(b.now_ev) else (
                    f"{BOOK_NAMES.get(str(b.now_book).split(' ')[0], b.now_book)} {b.now_line:g} · {b.now_ev:+.1%}")
                now = f" {now} |"
            parts.append(f"| {_et(b.kickoff)} | {b.game} | **{b.pick}** | {b.rule} | {model} | "
                         f"{'—' if pd.isna(b.ev) else f'{b.ev:+.1%}'} |{now} {res} |")
        parts.append(f"\n**Week:** {_record_line(bets)}\n")
    else:
        parts.append("No signals this week: nothing cleared the +2% EV bar.\n")
    parts.append(f"## Ratings\n\nEvery game's line, model line and win probability: [ratings.md](ratings.md) · "
                 f"[ratings.csv](ratings.csv) ({len(rt)} games).\n")
    return "\n".join(parts)


def publish_week(con: duckdb.DuckDBPyConnection, cfg: BacktestConfig, season: int, week: int,
                 root: Path | None = None, now: datetime | None = None, rec: dict | None = None) -> Path:
    from .weekly import load_production

    out = week_dir(season, week, root)
    out.mkdir(parents=True, exist_ok=True)
    bets_path, rt_path = out / "bets.csv", out / "ratings.csv"
    now = pd.Timestamp(now or utcnow()).tz_convert("UTC")
    cols = BET_COLS
    if bets_path.exists() and rt_path.exists():           # frozen: refresh finals and results only
        cols = list(pd.read_csv(bets_path, nrows=0).columns) or BET_COLS   # keep the file's own columns
        bets = pd.read_csv(bets_path, keep_default_na=False, na_values=[""], float_precision="round_trip")
        bets["kickoff"] = pd.to_datetime(bets.kickoff, utc=True)
        rt = pd.read_csv(rt_path, float_precision="round_trip")
        rt["kickoff"] = pd.to_datetime(rt.kickoff, utc=True)
        fresh = con.execute(f"SELECT game_id, home_points, away_points FROM games WHERE season = {int(season)} "
                            f"AND week = {int(week)}").df().set_index("game_id")
        rt["home_points"] = rt.game_id.map(fresh.home_points)
        rt["away_points"] = rt.game_id.map(fresh.away_points)
        asof = pd.Timestamp(bets.posted_at.iloc[0]) if len(bets) else now
    else:
        params, dist = load_production()
        rt = ratings(con, cfg, season, week, params, dist)
        if len(rt) and (rt.kickoff > now).any():           # live week: post bets on games not yet started
            raw = live_bets(con, cfg, season, week, params, dist)
            if len(raw):
                raw = raw[pd.to_datetime(raw.kickoff, utc=True) > now]
        else:                                               # the week is over: backtest signals from the record
            rec = rec or season_record(con, cfg, season)
            raw = backtest_bets(rec, week)
        bets = raw.copy()
        if len(bets):
            bets["kickoff"] = pd.to_datetime(bets.kickoff, utc=True)
            bets["season"], bets["week"] = season, week
            bets["rule"] = [RULES[(m, t)] for m, t in zip(bets.market, bets.timing)]
            bets["posted_at"] = now.isoformat()
            bets["status"] = np.where(bets.kickoff > now, "posted", "backfilled")
        else:
            bets = pd.DataFrame(columns=BET_COLS)
        asof = now
    bets = _grade(bets, con) if len(bets) else bets
    bets = bets.reindex(columns=cols)
    bets.to_csv(bets_path, index=False)
    rt.to_csv(rt_path, index=False)
    (out / "ratings.md").write_text(_ratings_md(rt, season, week, asof))
    (out / "README.md").write_text(_week_readme(bets, rt, season, week))
    return out


# ---------------------------------------------------------------- postseason

POST_DIR = "postseason"


def game_notes(con: duckdb.DuckDBPyConnection, season: int) -> dict[int, str]:
    """CFBD's note per postseason game ('College Football Playoff Quarterfinal at the Rose Bowl ...')."""
    import json

    row = con.execute("""SELECT path_on_disk FROM raw_snapshots WHERE source = 'cfbd' AND url LIKE '%/games%'
                         AND url LIKE ? ORDER BY fetched_at DESC LIMIT 1""", [f"%year={season}%"]).fetchone()
    if not row or not Path(row[0]).exists():
        return {}
    return {int(g["id"]): (g.get("notes") or "") for g in json.loads(Path(row[0]).read_text())
            if g.get("seasonType") == "postseason"}


def cfp_round(note: str) -> str | None:
    n = (note or "").lower()
    if "national championship" in n:
        return "Championship"
    if "playoff" not in n:
        return None
    for key, name in (("first round", "First round"), ("quarterfinal", "Quarterfinal"), ("semifinal", "Semifinal")):
        if key in n:
            return name
    return "Playoff"


def _bowl(note: str) -> str:
    """'College Football Playoff Quarterfinal at the Vrbo Fiesta Bowl' -> 'Vrbo Fiesta Bowl';
    '... at the Rose Bowl Game Pres. by Prudential' -> 'Rose Bowl'."""
    if " at the " in (note or ""):
        return re.sub(r"(\s+Game)?\s+(Presented|Pres\.) by .*$", "", note.split(" at the ", 1)[1])
    return note or ""


def _bowl_history_frozen(con, cp: BacktestConfig, season: int, root: Path | None = None) -> list[str]:
    """The past-bowls table, computed once and kept in reports/bowl_history_<season>.md: it covers
    seasons that are over, so re-running it only costs minutes, and a database rebuilt from the sources
    (whose old lines can be revised) must not quietly change published numbers. Delete the file to
    recompute it."""
    path = (root or config.ROOT) / "reports" / f"bowl_history_{season}.md"
    if path.exists():
        return path.read_text().split("\n")
    rows = _bowl_history(con, cp, season)
    if rows:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(rows))
    return rows


def _bowl_history(con, cp: BacktestConfig, season: int) -> list[str]:
    """How the rules did on past postseason games, walk-forward (fit on earlier seasons only)."""
    from copy import copy

    from . import backtest as bt
    from . import totals
    from .backtest import ats_summary

    c = copy(cp)
    c.seasons = [s for s in cp.seasons if s < season]
    post = set(con.execute("SELECT game_id FROM games WHERE season_type = 'postseason'").df().game_id)
    tr, sr = totals.run(con, c), bt.run(con, c)
    rows = []
    for name, key, res in (("Totals, early number (headline)", "blend_early", tr),
                           ("Totals, closing number", "blend_close", tr),
                           ("Spreads, closing number", "blend_close", sr), ("Spreads, early number", "blend_early", sr)):
        b = res.bets.get(key, pd.DataFrame())
        b = b[b.game_id.isin(post)] if len(b) else b
        if b.empty:
            continue
        st = ats_summary(b)
        clv = f"{b.clv_points.mean():+.2f} pts" if key == "blend_early" else "—"
        rows.append(f"| {name} | {len(b)} | {int(st['w'])}–{int(st['l'])}" + (f"–{int(st['p'])}" if st["p"] else "")
                    + f" | {b.profit.sum():+.2f} | {clv} |")
    if not rows:
        return []
    span = f"{min(c.seasons[c.min_train_seasons:])}–{max(c.seasons)}"
    return [f"## The same rules in past bowls and playoffs, {span}\n",
            "Walk-forward: each season's bowls scored by a model fit only on earlier seasons. Small samples: read them "
            "as a sanity check, not as an edge.\n",
            "| Rule | Signals | Record | Units | Line value |", "|---|---:|---|---:|---:|", *rows, ""]


def _kalshi_md(k: pd.DataFrame | None) -> list[str]:
    if k is None or k.empty:
        return []
    parts = ["## Kalshi picks\n",
             "Contracts on Kalshi whose ask is below the model's probability by at least 1.5 points and +2% EV after "
             "Kalshi's taker fee (0.07 × p × (1 − p) per contract), with at least 50 contracts offered at that price; "
             "at most one margin and one total pick per game. The model is the sportsbook consensus blended with the "
             "sources, so an edge here mostly means Kalshi prices the game differently from the books. Graded at the "
             "price posted, 1 unit risked per pick. Not backtested on Kalshi's own price history.\n",
             "| Kickoff | Game | Bet | Kalshi contract | Ask | Model | EV | Posted | Close | CLV | Result |",
             "|---|---|---|---|---:|---:|---:|---|---:|---:|---|"]
    has_clv = "clv" in k
    for r in k.sort_values("kickoff").itertuples():
        res = {"win": "✅ W", "loss": "❌ L"}.get(r.result, "pending")
        res = f"{res} ({r.units:+.2f}) · {r.final}" if r.result else res
        close = f"{r.close * 100:.1f}¢" if has_clv and pd.notna(r.close) else "—"
        clv = f"{r.clv * 100:+.1f}¢" if has_clv and pd.notna(r.clv) else "—"
        parts.append(f"| {_et(r.kickoff)} | {r.game} | **{r.bet}** | {r.side.upper()} on '{r.contract}' | "
                     f"{r.ask * 100:.0f}¢ | {r.model:.1%} | {r.ev:+.1%} | {_et(r.posted_at)} | {close} | {clv} | {res} |")
    parts.append(f"\n**Kalshi picks:** {_record_line(k)}\n")
    if has_clv:
        from .evidence import mean_se

        c = k[k.clv.notna()]
        if len(c):
            m, se = mean_se(c.clv, c.game_id)
            parts.append(f"**Closing-line value** (rule [R004](../../rules/R004_closing_line_value.md); running, not "
                         f"read: TOO FEW until 30 picks with a close on 10 games): {len(c)} picks on "
                         f"{c.game_id.nunique()} games, mean {m * 100:+.1f}¢ ± {1.96 * se * 100:.1f}¢; "
                         f"{int((c.clv > 0).sum())} of {len(c)} beat the close. **Close** is Kalshi's mid for our side "
                         "in the minute before kickoff; **CLV** is the close minus the ask paid. Paper lanes run beside "
                         "these picks at the same prices: [sandbox.md](sandbox.md).\n")
    old_ml = k[(k.market == "winner") & (k.get("anchor", pd.Series("model", index=k.index)).fillna("model") == "model")]
    if len(old_ml):
        parts.append(f"Re-check (Dec 25): the {len(old_ml)} moneyline picks above were priced off the spread through "
                     "the model's margin distribution. Graded walk-forward 2022–2026, that conversion overstates "
                     "3–10.5 point underdogs by about 1.5 points, and against DraftKings' de-vigged moneyline none of "
                     "these clears the bar. Winner contracts are now priced off the books' moneyline. These stay in the "
                     "record as posted.\n")
    return parts


MOVE_FLAG = 0.05   # fair value down 5 points or more since posting: the size of move an opt-out or injury makes


def since_posting(con: duckdb.DuckDBPyConnection, picks: pd.DataFrame | None, venue: str, now) -> pd.DataFrame:
    """Open posted picks next to the venue's latest saved quote for the same contract and side
    (`venue_quotes`). Read-only: a posted pick is never changed; this shows whether the market moved."""
    cols = ["venue", "kickoff", "game", "bet", "ask", "model", "ask_now", "fair_now", "captured_at"]
    if picks is None or picks.empty:
        return pd.DataFrame(columns=cols)
    now = pd.Timestamp(now).tz_convert("UTC")
    p = picks.copy()
    p["kickoff"] = pd.to_datetime(p.kickoff, utc=True)
    open_ = p.result.fillna("").astype(str).str.strip() == ""      # grade() writes "" for an ungraded pick
    p = p[(p.status == "posted") & open_ & (p.kickoff > now)]
    if p.empty:
        return pd.DataFrame(columns=cols)
    ids = sorted(set(p.ticker.astype(str)))
    q = con.execute(f"""SELECT market_id, side, ask, fair, captured_at FROM venue_quotes WHERE venue = ?
                        AND market_id IN ({', '.join('?' * len(ids))})""", [venue, *ids]).df()
    if len(q):
        q = q.sort_values("captured_at").groupby(["market_id", "side"]).tail(1)
        q = q.rename(columns={"market_id": "ticker", "ask": "ask_now", "fair": "fair_now"})
    else:
        q = pd.DataFrame(columns=["ticker", "side", "ask_now", "fair_now", "captured_at"])
    out = p.assign(ticker=p.ticker.astype(str)).merge(q, on=["ticker", "side"], how="left").assign(venue=venue)
    return out[cols]


def _since_posting_md(sp: pd.DataFrame | None) -> list[str]:
    if sp is None or sp.empty:
        return []
    parts = ["## Open venue picks since posting\n",
             "Each open pick next to the venue's latest quote for the same contract, saved by the run that wrote this "
             "page. A posted pick is never changed: this only shows whether the market has moved since. **Check news** "
             f"marks a fair value down {MOVE_FLAG * 100:.0f} points or more, the size of move an opt-out or injury "
             "makes; see [leads.md](leads.md). Since Dec 29 non-playoff bowl spreads and totals are priced from the "
             "market alone (rules R002 and R003), so on those part of a change can be the method, not news.\n",
             "| Kickoff | Game | Venue | Bet | Posted: ask · fair | Latest: ask · fair | Fair since posting | |",
             "|---|---|---|---|---:|---:|---:|---|"]
    names = {"kalshi": "Kalshi", "polymarket": "Polymarket US"}
    for r in sp.sort_values(["kickoff", "game"]).itertuples():
        if pd.isna(r.fair_now):
            latest, change, flag = "no quote", "—", ""
        else:
            d = float(r.fair_now) - float(r.model)
            latest = f"{float(r.ask_now) * 100:.0f}¢ · {float(r.fair_now):.1%}"
            change, flag = f"{d * 100:+.1f} pts", ("**Check news**" if d <= -MOVE_FLAG else "")
        parts.append(f"| {_et(r.kickoff)} | {r.game} | {names.get(r.venue, r.venue)} | **{r.bet}** | "
                     f"{float(r.ask) * 100:.0f}¢ · {float(r.model):.1%} | {latest} | {change} | {flag} |")
    parts.append("")
    return parts


def _postseason_readme(bets: pd.DataFrame, rt: pd.DataFrame, season: int, notes: dict[int, str],
                       history: list[str], kalshi: pd.DataFrame | None = None,
                       open_picks: pd.DataFrame | None = None) -> str:
    parts = [f"# {season} · Postseason\n",
             "Bowls and the College Football Playoff. Games that had not kicked off when they were first written here "
             "are **live** (posted before kickoff); games that had already started are **backtest** (same rules, "
             f"model fit on seasons before {season}). Rows are frozen once written; new games are added as their "
             "matchups are set.\n"]
    by_game = bets.groupby("game_id") if len(bets) else None
    cfp = rt[rt.game_id.map(lambda g: cfp_round(notes.get(int(g), "")) is not None)] if len(rt) else rt
    if len(cfp):
        parts += ["## College Football Playoff\n",
                  "Model = SP+ (and BCF Toys FEI when posted) blended with the betting market. Win % is the favorite's "
                  "chance to win outright. A pick is listed only when it clears the +2% EV bar; otherwise the model "
                  "agrees with the market.\n",
                  "| Round | Kickoff | Game | Line | Model | Win % | O/U → model total | Pick | Result |",
                  "|---|---|---|---|---|---:|---|---|---|"]
        for r in cfp.sort_values("kickoff").itertuples():
            note = notes.get(int(r.game_id), "")
            fav = max(r.home_win_prob, 1 - r.home_win_prob) if pd.notna(r.home_win_prob) else np.nan
            favteam = (r.home_team if r.home_win_prob >= 0.5 else r.away_team) if pd.notna(r.home_win_prob) else ""
            picks = by_game.get_group(r.game_id) if by_game is not None and r.game_id in by_game.groups else None
            pick = "—" if picks is None else "; ".join(
                f"**{b.pick}** ({'live' if b.status == 'posted' else 'backtest'}, EV {b.ev:+.1%})"
                for b in picks.itertuples())
            if pd.notna(r.home_points):
                res = f"{r.away_team} {int(r.away_points)}, {r.home_team} {int(r.home_points)}"
                if picks is not None:
                    res += " · " + ", ".join({"win": "✅", "loss": "❌", "push": "➖"}.get(b.result, "")
                                             for b in picks.itertuples())
            else:
                res = "pending"
            ou = f"{_fmt(r.early_total)} → {_fmt(r.model_total)}" if pd.notna(r.early_total) else "—"
            rnd = cfp_round(note) + (f" · {_bowl(note)}" if " at the " in note else "")
            parts.append(f"| {rnd} | {_et(r.kickoff)} | "
                         f"{r.away_team} {'vs' if r.neutral_site else 'at'} {r.home_team} | {_book_line(r)} | "
                         f"{_side_line(r, r.model_margin)} | "
                         f"{'—' if np.isnan(fav) else f'{fav:.0%} {favteam}'} | {ou} | {pick} | {res} |")
        parts.append("\nFair odds for every round, every possible title game and the title, next to Kalshi's futures: "
                     "[playoff.md](playoff.md), with an interactive odds-and-edges board in [dashboard.html](dashboard.html) "
                     "and posted futures in [futures.csv](futures.csv) (`cfb bracket`). Each winner price shopped "
                     "across Kalshi and Polymarket US: [venues.md](venues.md), with Polymarket US picks in "
                     "[polymarket.csv](polymarket.csv) (`cfb venues`). Paper lanes at the same Kalshi prices, read "
                     "with the promotion gate: [sandbox.md](sandbox.md). Closing prices: [closes.csv](closes.csv). "
                     "Each run's checks: [health.md](health.md) and [kickoffs.csv](kickoffs.csv) (a pick is posted "
                     "only on a kickoff ESPN confirms). How every step works: "
                     "[docs/PROCESS.md](../../docs/PROCESS.md).\n")
    parts += ["## Signals\n", "1 unit each. Totals at −110 at the O/U in SP+'s postseason sheet (posted by Dec 10); "
              "spreads at the listed book's current number. **Now** is the best current number at your books (DraftKings "
              "via CFBD) when the row was written and the same bet's EV there: the record grades every signal at its "
              "listed number, but below +2% the early-number edge was already gone.\n"]
    if len(bets):
        parts += ["| Kickoff | Game | Bowl | Bet | Rule | EV | Now | Status | Result |",
                  "|---|---|---|---|---|---:|---|---|---|"]
        for b in bets.sort_values("kickoff").itertuples():
            res = {"win": "✅ W", "loss": "❌ L", "push": "➖ P"}.get(b.result, "pending")
            res = f"{res} ({b.units:+.2f}) · {b.final}" if b.result else res
            note = notes.get(int(b.game_id), "")
            rnd = cfp_round(note)
            bowl = (rnd + (f" · {_bowl(note)}" if " at the " in note else "")) if rnd else (note or "—")
            now = "—" if pd.isna(getattr(b, "now_ev", np.nan)) else (
                f"{BOOK_NAMES.get(str(b.now_book).split(' ')[0], b.now_book)} {b.now_line:g} · {b.now_ev:+.1%}")
            parts.append(f"| {_et(b.kickoff)} | {b.game} | {bowl} | **{b.pick}** | {b.rule} | "
                         f"{'—' if pd.isna(b.ev) else f'{b.ev:+.1%}'} | {now} | "
                         f"{'live' if b.status == 'posted' else 'backtest'} | {res} |")
        live, bf = bets[bets.status == "posted"], bets[bets.status == "backfilled"]
        parts.append(f"\n**Live:** {_record_line(live) if len(live) else 'none yet'}. "
                     f"**Backtest:** {_record_line(bf) if len(bf) else 'none'}.\n")
    else:
        parts.append("No signals yet: nothing cleared the +2% EV bar.\n")
    parts += _kalshi_md(kalshi)
    parts += _since_posting_md(open_picks)
    parts += history
    parts.append(f"## Ratings\n\nEvery postseason game's line, model line and win probability: [ratings.md](ratings.md) · "
                 f"[ratings.csv](ratings.csv) ({len(rt)} games).\n")
    return "\n".join(parts)


def publish_postseason(con: duckdb.DuckDBPyConnection, cfg: BacktestConfig, season: int, root: Path | None = None,
                       now: datetime | None = None, history: bool = True) -> Path:
    """<season>/postseason/: every bowl and playoff game with a line. Like a week folder, rows are frozen
    once written, but the folder grows: a game seen for the first time is added, as live signals if it
    has not kicked off and as backtest signals (the walk-forward record) if it has."""
    from copy import copy

    from .record import season_signals
    from .weekly import load_production

    out = (root or config.ROOT) / str(season) / POST_DIR
    out.mkdir(parents=True, exist_ok=True)
    now = pd.Timestamp(now or utcnow()).tz_convert("UTC")
    cp = copy(cfg)
    cp.include_postseason = True
    params, dist = load_production()
    bets_path, rt_path = out / "bets.csv", out / "ratings.csv"
    old_b = (pd.read_csv(bets_path, keep_default_na=False, na_values=[""], float_precision="round_trip")
             if bets_path.exists() else pd.DataFrame(columns=BET_COLS))
    old_rt = pd.read_csv(rt_path, float_precision="round_trip") if rt_path.exists() else pd.DataFrame()
    for df in (old_b, old_rt):
        if len(df):
            df["kickoff"] = pd.to_datetime(df.kickoff, utc=True)
    fresh = ratings(con, cp, season, 1, params, dist, "postseason")
    fresh = fresh[(fresh.kickoff.notna())] if len(fresh) else fresh
    new_rt = fresh[~fresh.game_id.isin(old_rt.game_id)] if len(old_rt) and len(fresh) else fresh
    started = set(new_rt[new_rt.kickoff <= now].game_id) if len(new_rt) else set()
    upcoming = set(new_rt[new_rt.kickoff > now].game_id) if len(new_rt) else set()
    parts = []
    if started:
        picks = season_signals(con, cp, season)
        p = picks[picks.game_id.isin(started)]
        if len(p):
            parts.append(pd.DataFrame({"game_id": p.game_id, "kickoff": pd.to_datetime(p.start_date, utc=True),
                                       "game": p.game, "market": p.market, "timing": p.timing, "side": p.side,
                                       "line": p.line, "price": -110.0, "pick": p.pick, "model": "", "ev": p.ev}))
    if upcoming:
        live = live_bets(con, cp, season, 1, params, dist, "postseason")
        if len(live):
            live = live[live.game_id.isin(upcoming) & (pd.to_datetime(live.kickoff, utc=True) > now)]
            parts.append(live)
    new_b = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    if len(new_b):
        new_b["kickoff"] = pd.to_datetime(new_b.kickoff, utc=True)
        new_b["season"], new_b["week"] = season, 1
        new_b["rule"] = [RULES[(m, t)] for m, t in zip(new_b.market, new_b.timing)]
        new_b["posted_at"] = now.isoformat()
        new_b["status"] = np.where(new_b.kickoff > now, "posted", "backfilled")
    bets = pd.concat([old_b, new_b], ignore_index=True) if len(new_b) else old_b
    rt = pd.concat([old_rt, new_rt], ignore_index=True) if len(old_rt) else new_rt
    if len(rt):
        scores = con.execute(f"SELECT game_id, home_points, away_points FROM games WHERE season = {int(season)} "
                             "AND season_type = 'postseason'").df().set_index("game_id")
        rt["home_points"] = rt.game_id.map(scores.home_points)
        rt["away_points"] = rt.game_id.map(scores.away_points)
        rt = rt.sort_values(["kickoff", "game_id"]).reset_index(drop=True)
    bets = _grade(bets, con) if len(bets) else bets
    bets = bets.reindex(columns=BET_COLS)
    bets.to_csv(bets_path, index=False)
    rt.to_csv(rt_path, index=False)
    notes = game_notes(con, season)
    (out / "ratings.md").write_text(_ratings_md(rt, season, 1, now, title=f"{season} · Postseason ratings"))
    k_path = out / "kalshi.csv"
    kalshi = None
    if k_path.exists():
        from .kalshi import COLS, grade

        kalshi = pd.read_csv(k_path, keep_default_na=False, na_values=[""], float_precision="round_trip")
        kalshi["kickoff"] = pd.to_datetime(kalshi.kickoff, utc=True)
        kalshi = grade(kalshi, con)
        kalshi.reindex(columns=COLS).to_csv(k_path, index=False)
        from .closes import read as read_closes
        from .closes import with_clv

        kalshi = with_clv(kalshi, read_closes(out / "closes.csv"), "kalshi")
    p_path = out / "polymarket.csv"
    poly = None
    if p_path.exists():
        from .kalshi import COLS, grade

        poly = pd.read_csv(p_path, keep_default_na=False, na_values=[""], float_precision="round_trip")
        if len(poly):
            poly = grade(poly, con)
            poly.reindex(columns=COLS).to_csv(p_path, index=False)
    open_picks = pd.concat([since_posting(con, kalshi, "kalshi", now), since_posting(con, poly, "polymarket", now)],
                           ignore_index=True)
    (out / "README.md").write_text(_postseason_readme(bets, rt, season, notes,
                                                      _bowl_history_frozen(con, cp, season, root) if history else [],
                                                      kalshi, open_picks))
    return out


def publish_season_index(con: duckdb.DuckDBPyConnection, season: int, root: Path | None = None,
                         cfg: BacktestConfig | None = None) -> Path:
    from .charts import backtest_chart, picture, season_charts
    from .record import real_bets

    sdir = (root or config.ROOT) / str(season)
    weeks = sorted(sdir.glob("week-*/bets.csv"))
    frames = []
    for p in weeks:
        b = pd.read_csv(p, keep_default_na=False, na_values=[""])
        frames.append(b.assign(folder=p.parent.name))
    allb = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=BET_COLS + ["folder"])
    post_path = sdir / POST_DIR / "bets.csv"
    postb = (pd.read_csv(post_path, keep_default_na=False, na_values=[""]).assign(folder=POST_DIR)
             if post_path.exists() else pd.DataFrame(columns=BET_COLS + ["folder"]))
    everything = pd.concat([allb, postb], ignore_index=True) if len(postb) else allb
    posted, backfilled = everything[everything.status == "posted"], everything[everything.status == "backfilled"]
    k_path = sdir / POST_DIR / "kalshi.csv"
    kal = pd.read_csv(k_path, keep_default_na=False, na_values=[""]) if k_path.exists() else pd.DataFrame()
    pm_path = sdir / POST_DIR / "polymarket.csv"
    pmk = pd.read_csv(pm_path, keep_default_na=False, na_values=[""]) if pm_path.exists() else pd.DataFrame()
    sc = review.scores(con, season)
    real = real_bets(con, season)
    real_line = "none logged yet" if real.empty else _record_line(real.rename(columns={"profit": "units"}))
    charts = season_charts(allb, sdir / "charts", season) if len(allb) else []
    parts = [f"# {season} CFB Model\n",
             "Weekly ratings and signals from SP+ and BCF Toys FEI projections blended with the betting market. Each "
             "week folder holds that week's signals (README.md, bets.csv) and the model's ratings for every game "
             "(ratings.md, ratings.csv).\n",
             "## Record\n", "| | Signals | Record | Points past the number | Luck did as well |",
             "|---|---:|---|---:|---:|",
             _record_row("Live, posted before kickoff", posted, sc),
             _record_row("Backtest, out-of-sample", backfilled, sc),
             *([_record_row("Kalshi picks, live ([postseason](postseason/))", kal, sc)] if len(kal) else []),
             *([_record_row("Polymarket US picks, live ([postseason](postseason/))", pmk, sc)] if len(pmk) else []),
             f"| Real bets logged (`cfb log-bet`) | {len(real)} | {real_line} | | |\n",
             "Points past the number: the average points each graded pick cleared (+) or missed (-) its line by, "
             "with a 95% range; steadier than a win-loss record on a small sample. Luck did as well: how often a "
             "bettor with no edge, buying the same picks at the same prices, made at least as many units (20,000 "
             "runs); under 5% would be hard to put down to luck. Both are recomputed by `cfb review`, which also "
             "checks every venue pick against the venue's own settlement.\n"]
    parts += _season_status(con, season, weeks)
    parts += [picture(f"charts/{c}", f"{season} {c} units") for c in charts]
    parts += ["Live signals are frozen when posted and graded at the price shown. Backtest weeks apply the same rules "
              f"with a model fit on seasons before {season} only, so it never saw those games. Closing-number signals "
              "are graded at the median line across books.\n",
              "## Weeks\n", "| Week | Signals | Record | Status |", "|---|---:|---|---|"]
    for p in weeks:
        b = allb[allb.folder == p.parent.name]
        status = ("backtest" if len(b) and (b.status == "backfilled").all()
                  else "live" if len(b) else "no signals")
        wk = int(p.parent.name.split("-")[1])
        parts.append(f"| [Week {wk}]({p.parent.name}/) | {len(b)} | {_record_line(b) if len(b) else '—'} | {status} |")
    if post_path.exists():
        status = ("backtest" if len(postb) and (postb.status == "backfilled").all()
                  else "live + backtest" if len(postb) and (postb.status == "backfilled").any()
                  else "live" if len(postb) else "no signals")
        parts.append(f"| [Postseason]({POST_DIR}/) (bowls, playoff) | {len(postb)} | "
                     f"{_record_line(postb) if len(postb) else '—'} | {status} |")
    if cfg is not None:
        parts += _season_by_rule(con, cfg, season, allb)
        parts += _longer_backtest(con, cfg, season, sdir, backtest_chart, picture)
    parts += ["\n## Rules\n",
              "- **Totals, early number** (headline): bet the over or under at the O/U printed in SP+'s weekly sheet "
              "when the expected value at −110 is at least +2%.",
              "- **Spreads, your book now**: bet a side at FanDuel, DraftKings or Fanatics when it clears +2% EV. "
              "The spread market already prices SP+ and FEI, so these are rare.",
              "- Backtest weeks also include the closing-number rules.",
              "- How it works, with diagrams: [docs/ARCHITECTURE.md](../docs/ARCHITECTURE.md). Backtests and caveats: "
              "the repository README and `reports/`.\n"]
    path = sdir / "README.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(parts))
    return path


def _season_status(con, season: int, week_files: list[Path]) -> list[str]:
    """What is final and covered, and what is still to be played."""
    g = con.execute("""SELECT season_type, week, start_date, home_team, away_team, home_points FROM games
                       WHERE season = ? AND home_division = 'fbs' AND away_division = 'fbs'""", [season]).df()
    if g.empty:
        return []
    reg = g[g.season_type == "regular"]
    done_weeks = sorted(int(w) for w, d in reg.groupby("week") if d.home_points.notna().all())
    folders = {int(p.parent.name.split("-")[1]) for p in week_files}
    covered = [w for w in done_weeks if w in folders]
    n_final = int(reg[reg.week.isin(covered)].home_points.notna().sum())
    lines = ["## Season status\n"]
    if covered:
        lines.append(f"Regular season: Weeks {covered[0]}–{covered[-1]} are final and every week has a folder "
                     f"({n_final} FBS-vs-FBS games rated and graded).")
    left = reg[reg.home_points.isna()]
    todo = [f"{r.away_team} at {r.home_team} (Week {int(r.week)}, {_et(r.start_date).split(',')[0]})"
            for r in left.sort_values("start_date").itertuples()][:3]
    post_all = g[g.season_type == "postseason"]
    if len(post_all) and post_all.home_points.notna().any():
        lines.append(f"Postseason: {int(post_all.home_points.notna().sum())} of {len(post_all)} bowl and playoff "
                     "games played; see [postseason/](postseason/).")
    post = g[(g.season_type == "postseason") & g.home_points.isna()]
    if todo or len(post):
        rest = ", ".join(todo) + (f"{' and ' if todo else ''}{len(post)} bowl and playoff games "
                                  f"({pd.Timestamp(post.start_date.min()):%b %-d} – {pd.Timestamp(post.start_date.max()):%b %-d})"
                                  if len(post) else "")
        lines.append(f"Still to play: {rest}. Each is graded once it is played. The full-season record below "
                     "is the regular season; bowls and the playoff are tracked in their own folder.\n")
    else:
        lines.append("Every game of the season is final.\n")
    return lines


def _season_by_rule(con, cfg: BacktestConfig, season: int, allb: pd.DataFrame) -> list[str]:
    """Every final week of `season` scored by each rule, walk-forward (the record), with a check that
    it picks what the live weeks actually posted."""
    rec = season_record(con, cfg, season)
    weeks = rec["weeks_final"]
    if not weeks:
        return []
    names = {("total", "early"): "Totals, early number (headline)", ("total", "close"): "Totals, closing number",
             ("spread", "close"): "Spreads, closing number", ("spread", "early"): "Spreads, early number"}
    order = [("total", "early"), ("total", "close"), ("spread", "close"), ("spread", "early")]
    by = {(s["market"], s["timing"]): s for s in rec["strategies"]}
    lines = [f"\n## Full season by rule, Weeks {weeks[0]}–{weeks[-1]}\n",
             "Every final week scored the same way, walk-forward: distributions, source weights and market weights "
             f"fit on seasons before {season} only, and only projections published before each kickoff. All bets "
             "1 unit at −110. Line value is how far the closing number moved toward the bet (early-number rules "
             "only; closing-number bets have none by definition).\n",
             "| Rule | Signals | Record | Win % | Units | ROI | Line value |", "|---|---:|---|---:|---:|---:|---:|"]
    for key in order:
        s = by.get(key)
        if not s or not s.get("bets"):
            continue
        rec_s = f"{s['w']}–{s['l']}" + (f"–{s['p']}" if s.get("p") else "")
        roi = "—" if s.get("roi") is None else (f"{s['roi']:+.1%}" + (
            f" (±{s['roi_se']:.1%})" if s.get("roi_se") is not None and s["bets"] >= 10 else ""))
        clv = f"{s['clv_points']:+.2f} pts" if key[1] == "early" and s.get("clv_points") is not None else "—"
        lines.append(f"| {names[key]} | {s['bets']} | {rec_s} | {s['win_pct']:.1%} | {s['units']:+.2f} | {roi} | {clv} |")
    live = allb[(allb.status == "posted") & (allb.market == "total")]
    if len(live):
        picks = pd.DataFrame(rec["picks"])
        wf = picks[(picks.market == "total") & (picks.timing == "early") & picks.week.isin(live.week.unique())]
        same = set(zip(wf.game_id.astype(int), wf.side)) == set(zip(live.game_id.astype(int), live.side))
        wks = ", ".join(str(int(w)) for w in sorted(live.week.unique()))
        lines.append(f"\nCheck: for the live weeks ({wks}), this walk-forward run "
                     f"{'picks exactly the games and sides that were posted before kickoff' if same else 'differs from what was posted before kickoff; the posted picks are the record of those weeks'}.\n")
    return lines


def _longer_backtest(con, cfg: BacktestConfig, season: int, sdir: Path, backtest_chart, picture) -> list[str]:
    """The headline rule over the seasons before `season`, walk-forward (chart drawn once, then reused)."""
    from copy import copy

    from . import totals

    c = copy(cfg)
    c.seasons = [s for s in cfg.seasons if s < season]
    tested = [s for s in c.seasons[c.min_train_seasons:]]
    if not tested:
        return []
    res = totals.run(con, c, only=tested)
    b = res.bets.get("blend_early", pd.DataFrame())
    if b.empty:
        return []
    w, l, p = (b.result == "win").sum(), (b.result == "loss").sum(), (b.result == "push").sum()
    span = f"{b.season.min()}–{b.season.max()}"
    title = f"Totals at the early number, {span} backtest: cumulative units"
    backtest_chart(b, sdir / "charts", title)
    return [f"\n## Backtest, {span}\n",
            picture("charts/backtest", f"Totals at the early number, {span}"),
            f"The headline rule over {span}, each season scored by a model fit only on earlier seasons: {len(b)} "
            f"signals, {w}–{l}–{p} ({w / (w + l):.1%}), {b.profit.sum():+.1f} units, ROI {b.profit.mean():+.1%}. "
            f"The closing total moved toward the signal by {b.clv_points.mean():+.2f} points on average "
            f"({b.clv_net.mean():+.2f} after the usual early-to-close drift).\n"]
