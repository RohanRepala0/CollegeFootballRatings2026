"""Reviewer: recompute every headline number from the rows, and check our grades against the venues.

Adapted from Kitty Research Lab's Agent School (MIT licence, github.com/kittyresearchlab/sports-research-
skills): 301 "Reviewing a Result" (read-only, every row, recompute everything, MATCH or MISMATCH with our
number) and 202 "Agreement Is Not Validation" (our grader agreeing with our publisher proves consistency,
not correctness, so each venue pick is also checked against the venue's own settlement, and the final
score against the number the venue settled on; a missing reference is never a pass).

Also from 101 "Lab House Rules": one deciding measure that is steadier than win rate (average points past
the number: how far each pick cleared or missed its line, the mean over graded picks) and a yardstick for
luck (how often a bettor with no edge, buying the same picks at the same prices, does as well in units).
"""

from __future__ import annotations

import math
import re
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from .conventions import american_to_decimal

LUCK_RUNS = 20_000
LUCK_SEED = 101
GROUPS = {"live": "Live, posted before kickoff", "backtest": "Backtest, out-of-sample", "kalshi": "Kalshi picks, live",
          "polymarket": "Polymarket US picks, live"}
RECORD_RE = re.compile(r"(\d+)–(\d+)(?:–(\d+))?, ([+-]?\d+\.\d+) units")
UNIT_TOL = 0.005
COLS = ["check", "severity", "n", "detail", "examples"]


def _finding(check, severity, n, detail, examples="") -> dict:
    return {"check": check, "severity": severity, "n": int(n), "detail": detail, "examples": examples}


# ---------------------------------------------------------------- rows


def _read(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, keep_default_na=False, na_values=[""]) if path.exists() else pd.DataFrame()


def pick_frames(root: Path, season: int) -> dict[str, pd.DataFrame]:
    sdir = root / str(season)
    bets = [(_read(p).assign(file=str(p.relative_to(root)))) for p in sorted(sdir.glob("*/bets.csv"))]
    bets = pd.concat([b for b in bets if len(b)], ignore_index=True) if any(len(b) for b in bets) else pd.DataFrame()
    out = {"live": bets[bets.status == "posted"] if len(bets) else bets,
           "backtest": bets[bets.status == "backfilled"] if len(bets) else bets}
    for venue in ("kalshi", "polymarket"):
        df = _read(sdir / "postseason" / f"{venue}.csv")
        out[venue] = df.assign(file=f"{season}/postseason/{venue}.csv") if len(df) else df
    return out


def scores(con: duckdb.DuckDBPyConnection, season: int) -> pd.DataFrame:
    return con.execute("""SELECT game_id, home_points, away_points FROM games
                          WHERE season = ? AND home_points IS NOT NULL AND away_points IS NOT NULL""",
                       [season]).df()


def _venue(df: pd.DataFrame) -> bool:
    return "strike" in df.columns


def past_number(df: pd.DataFrame, sc: pd.DataFrame) -> pd.Series:
    """Points each pick cleared (+) or missed (-) its number by; NaN until the game has a final score."""
    if df.empty:
        return pd.Series(dtype=float)
    m = df[["game_id"]].merge(sc, on="game_id", how="left").set_index(df.index)
    home_margin, total = m.home_points - m.away_points, m.home_points + m.away_points
    if _venue(df):
        team_home = df.team_is_home.map(lambda v: str(v).lower() == "true")
        team_margin = np.where(team_home, home_margin, -home_margin)
        yes_by = np.where(df.market == "total", total - df.strike, team_margin - df.strike)
        return pd.Series(np.where(df.side == "yes", yes_by, -yes_by), index=df.index, dtype=float)
    by = np.select([(df.market == "spread") & (df.side == "home"), (df.market == "spread") & (df.side == "away"),
                    (df.market == "total") & (df.side == "over"), (df.market == "total") & (df.side == "under")],
                   [home_margin + df.line, df.line - home_margin, total - df.line, df.line - total], np.nan)
    return pd.Series(by, index=df.index, dtype=float)


def regrade(df: pd.DataFrame, sc: pd.DataFrame) -> pd.Series:
    """An independent grade from the final score: win, loss, push, or blank before the final."""
    by = past_number(df, sc)
    return pd.Series(np.select([by > 0, by < 0, by == 0], ["win", "loss", "push"], ""), index=df.index)


def win_units(df: pd.DataFrame) -> pd.Series:
    if _venue(df):
        return (1 - df.cost) / df.cost
    return df.price.map(lambda p: american_to_decimal(p) - 1)


def chance_win(df: pd.DataFrame) -> pd.Series:
    """What a bettor with no edge wins at these prices: the ask on a venue (generous to chance, since the
    fair price sits below the ask), a coin flip at a two-way -110 number."""
    return df.ask.astype(float) if _venue(df) else pd.Series(0.5, index=df.index)


def luck(df: pd.DataFrame, runs: int = LUCK_RUNS, seed: int = LUCK_SEED) -> float | None:
    """Share of no-edge runs, on the same graded picks at the same prices, that make at least our units."""
    g = df[df.result.isin(["win", "loss"])]
    if g.empty:
        return None
    rng = np.random.default_rng(seed)
    p, w = chance_win(g).to_numpy(float), win_units(g).to_numpy(float)
    sims = np.where(rng.random((runs, len(g))) < p, w, -1.0).sum(axis=1)
    return float((sims >= g.units.sum() - 1e-9).mean())


def summary(df: pd.DataFrame, sc: pd.DataFrame) -> dict:
    g = df[df.result.isin(["win", "loss", "push"])] if len(df) else df
    if g.empty:
        return {"signals": len(df), "graded": 0}
    by = past_number(g, sc).dropna()
    se = by.std(ddof=1) / math.sqrt(len(by)) if len(by) > 1 else np.nan
    return {"signals": len(df), "graded": len(g), "w": int((g.result == "win").sum()),
            "l": int((g.result == "loss").sum()), "p": int((g.result == "push").sum()),
            "units": float(g.units.sum()), "past_number": float(by.mean()) if len(by) else np.nan,
            "past_number_se": se, "luck": luck(g)}


def past_number_cell(s: dict) -> str:
    if not s.get("graded") or pd.isna(s.get("past_number")):
        return "–"
    se = s.get("past_number_se")
    return f"{s['past_number']:+.1f}" + (f" ± {1.96 * se:.1f}" if se and not pd.isna(se) else "")


def luck_cell(s: dict) -> str:
    return "–" if s.get("luck") is None else f"{s['luck']:.0%}"


# ---------------------------------------------------------------- checks


def readme_record(path: Path) -> dict[str, tuple[int, str]]:
    """The season README's Record table: label -> (signals, record cell)."""
    out = {}
    if not path.exists():
        return out
    for line in path.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        for key, label in GROUPS.items():
            if cells[0].startswith(label) and cells[1].isdigit():
                out[key] = (int(cells[1]), cells[2])
    return out


def record_check(frames: dict[str, pd.DataFrame], readme: Path) -> tuple[pd.DataFrame, list[dict]]:
    claimed = readme_record(readme)
    rows, findings = [], []
    for key, label in GROUPS.items():
        df = frames.get(key, pd.DataFrame())
        g = df[df.result.isin(["win", "loss", "push"])] if len(df) else df
        w, l, p = [(g.result == r).sum() if len(g) else 0 for r in ("win", "loss", "push")]
        units = float(g.units.sum()) if len(g) else 0.0
        ours = f"{w}–{l}{f'–{p}' if p else ''}, {units:+.2f} units" if len(g) else "no results yet"
        if key not in claimed:
            status = "BLOCKED (not in README)" if len(df) else "MATCH (none)"
            rows.append({"group": label, "signals": len(df), "readme": "", "recomputed": ours, "status": status})
            continue
        n_claim, cell = claimed[key]
        m = RECORD_RE.search(cell)
        same = (n_claim == len(df) and (m is not None and (int(m[1]), int(m[2]), int(m[3] or 0)) == (w, l, p)
                                         and abs(float(m[4]) - units) <= UNIT_TOL or (m is None and not len(g))))
        rows.append({"group": label, "signals": len(df), "readme": f"{n_claim}: {cell}", "recomputed": ours,
                     "status": "MATCH" if same else "MISMATCH"})
    table = pd.DataFrame(rows)
    bad = table[table.status == "MISMATCH"]
    findings.append(_finding("README record", "error", len(bad), "the README's record does not match its rows",
                             "; ".join(bad.group)) if len(bad) else
                    _finding("README record", "clean", len(table), "every headline record recomputed from the rows"))
    return table, findings


def row_checks(frames: dict[str, pd.DataFrame], sc: pd.DataFrame) -> list[dict]:
    out = []
    for key, df in frames.items():
        if df.empty:
            continue
        keycols = (["game_id", "ticker", "side", "posted_at"] if _venue(df) else ["game_id", "rule", "side", "line"])
        dup = df[df.duplicated(keycols, keep=False)]
        if len(dup):
            out.append(_finding(f"{key}: duplicate pick", "warn", len(dup), f"same {', '.join(keycols)} more than once",
                                "; ".join(f"{r.file} {r.game}" for r in dup.head(5).itertuples())))
        if _venue(df):
            bad = df[~((df.ask > 0) & (df.ask < 1) & (df.cost >= df.ask) & (df.cost < 1))]
            if len(bad):
                out.append(_finding(f"{key}: price out of range", "error", len(bad), "ask or cost outside (0, 1)"))
        graded = df[df.result.isin(["win", "loss", "push"])]
        again = regrade(graded, sc)
        diff = graded[(again != graded.result) & (again != "")]
        nofinal = graded[again == ""]
        expect = np.select([graded.result == "win", graded.result == "loss"], [win_units(graded), -1.0], 0.0)
        units_bad = graded[(graded.units - expect).abs() > UNIT_TOL]
        if len(diff):
            out.append(_finding(f"{key}: grade", "error", len(diff), "our grade disagrees with a regrade from the score",
                                "; ".join(f"{r.game} {r.result}" for r in diff.head(5).itertuples())))
        if len(nofinal):
            out.append(_finding(f"{key}: grade without a score", "error", len(nofinal),
                                "graded, but the database has no final score for the game"))
        if len(units_bad):
            out.append(_finding(f"{key}: units", "error", len(units_bad), "units do not follow from result and price"))
        if len(graded) and not (len(diff) or len(nofinal) or len(units_bad)):
            out.append(_finding(f"{key}: grades and units", "clean", len(graded),
                                "every graded pick regraded from the final score, units recomputed from the price"))
    return out


def kalshi_settlement(df: pd.DataFrame, sc: pd.DataFrame, now: pd.Timestamp, client=None) -> tuple[pd.DataFrame, list[dict]]:
    """Each Kalshi pick whose game has kicked off, against the market's own settlement and number."""
    import httpx

    from .kalshi import BASE, get_json

    started = df[pd.to_datetime(df.kickoff, utc=True) < now] if len(df) else df
    if started.empty:
        return pd.DataFrame(), [_finding("Kalshi settlement", "clean", 0, "no Kalshi pick has kicked off")]
    client = client or httpx.Client(timeout=30)
    m = started[["game_id"]].merge(sc, on="game_id", how="left").set_index(started.index)
    rows = []
    for (i, r), hp, ap in zip(started.iterrows(), m.home_points, m.away_points):
        ours = r.result if isinstance(r.result, str) else ""
        try:
            mk = get_json(client, f"{BASE}/markets/{r.ticker}").get("market", {})
        except Exception as e:  # noqa: BLE001 - one unreadable market is reported, not fatal
            rows.append({"pick": r.bet, "game": r.game, "ours": ours, "venue": "", "status": "BLOCKED",
                         "note": type(e).__name__})
            continue
        res, val = (mk.get("result") or "").lower(), mk.get("expiration_value")
        settled = mk.get("status") in ("finalized", "settled") and res in ("yes", "no")
        venue = ("win" if res == r.side else "loss") if settled else ""
        note = ""
        if settled and pd.notna(hp) and str(val).lstrip("-").isdigit():
            team_home = str(r.team_is_home).lower() == "true"
            ours_val = hp + ap if r.market == "total" else (hp - ap if team_home else ap - hp)
            if r.market == "spread":   # Kalshi's number is the winner's margin, unsigned, on both teams' markets
                ours_val = abs(ours_val)
            if r.market != "winner" and int(val) != int(ours_val):
                note = f"venue number {val}, our score gives {int(ours_val)}"
        status = ("PENDING" if not settled and not ours else "UNKNOWN" if not settled else
                  "NOT GRADED" if not ours else "MATCH" if ours == venue and not note else "MISMATCH")
        rows.append({"pick": r.bet, "game": r.game, "ours": ours, "venue": venue or mk.get("status", ""),
                     "venue_number": val, "status": status, "note": note})
    t = pd.DataFrame(rows)
    findings = []
    for status, sev, detail in [("MISMATCH", "error", "our grade or final score disagrees with Kalshi's settlement"),
                                ("UNKNOWN", "warn", "we graded it, Kalshi has not settled: not a confirmation"),
                                ("NOT GRADED", "warn", "Kalshi settled, we have no final score yet"),
                                ("BLOCKED", "blocked", "market could not be read")]:
        s = t[t.status == status]
        if len(s):
            findings.append(_finding(f"Kalshi settlement: {status.lower()}", sev, len(s), detail,
                                     "; ".join(f"{r.game} {r.pick} {r.note}".strip() for r in s.head(5).itertuples())))
    ok = int((t.status == "MATCH").sum())
    if ok and not findings:
        findings.append(_finding("Kalshi settlement", "clean", ok, "every settled pick matches Kalshi's result and number"))
    elif ok:
        findings.append(_finding("Kalshi settlement: match", "clean", ok, "matches Kalshi's result and number"))
    return t, findings


def polymarket_settlement(df: pd.DataFrame, events=None) -> tuple[pd.DataFrame, list[dict]]:
    """Each graded Polymarket US pick against the market's resolution (read only when one is graded)."""
    graded = df[df.result.isin(["win", "loss"])] if len(df) else df
    if graded.empty:
        return pd.DataFrame(), [_finding("Polymarket settlement", "clean", 0, "no graded Polymarket US pick yet")]
    from . import polymarket as pm

    try:
        ml = pm.moneylines(events if events is not None else pm.list_events(None, closed=True))
    except Exception as e:  # noqa: BLE001
        return pd.DataFrame(), [_finding("Polymarket settlement", "blocked", len(graded),
                                         f"closed markets could not be read: {type(e).__name__}")]
    settle = ml.set_index("slug").yes_settle if len(ml) else pd.Series(dtype=float)
    rows = []
    for r in graded.itertuples():
        y = settle.get(r.ticker)
        venue = "" if y is None or pd.isna(y) else ("win" if (y == 1.0) == (r.side == "yes") else "loss")
        rows.append({"pick": r.bet, "game": r.game, "ours": r.result, "venue": venue,
                     "status": "UNKNOWN" if not venue else "MATCH" if venue == r.result else "MISMATCH"})
    t = pd.DataFrame(rows)
    bad, unk = t[t.status == "MISMATCH"], t[t.status == "UNKNOWN"]
    findings = []
    if len(bad):
        findings.append(_finding("Polymarket settlement: mismatch", "error", len(bad), "our grade disagrees with the "
                                 "market's resolution", "; ".join(f"{r.game} {r.pick}" for r in bad.itertuples())))
    if len(unk):
        findings.append(_finding("Polymarket settlement: unknown", "warn", len(unk), "graded by us, unresolved there"))
    if not findings:
        findings.append(_finding("Polymarket settlement", "clean", len(t), "every graded pick matches the resolution"))
    return t, findings


# ---------------------------------------------------------------- run and report


def run(con: duckdb.DuckDBPyConnection, season: int, root: Path, venues: bool = True,
        now: pd.Timestamp | None = None) -> dict:
    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC"))
    sc = scores(con, season)
    frames = pick_frames(root, season)
    record, findings = record_check(frames, root / str(season) / "README.md")
    findings += row_checks(frames, sc)
    kal = pm = pd.DataFrame()
    if venues:
        kal, f = kalshi_settlement(frames["kalshi"], sc, now)
        findings += f
        pm, f = polymarket_settlement(frames["polymarket"])
        findings += f
    else:
        findings.append(_finding("venue settlement", "blocked", 0, "not read (--no-venues)"))
    measures = pd.DataFrame([{"group": k, **summary(df, sc)} for k, df in frames.items() if len(df)])
    for c in ("signals", "graded", "w", "l", "p"):
        if c in measures:
            measures[c] = measures[c].astype("Int64")
    return {"findings": pd.DataFrame(findings, columns=COLS), "record": record, "measures": measures,
            "kalshi": kal, "polymarket": pm, "season": season}


def write_report(res: dict, path: Path) -> Path:
    f = res["findings"]
    errors = int((f.severity == "error").sum())
    bottom = ("not usable until the errors below are fixed" if errors else
              "usable as it stands" if not f.severity.isin(["warn", "blocked"]).any() else
              "usable, with the warnings below stated beside it")

    def md(df, fmt=".3f"):
        return df.to_markdown(index=False, floatfmt=fmt) if len(df) else "(none)"

    lines = [f"# Review of the {res['season']} record, {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC\n",
             "Read-only review: every row, every headline number recomputed, our grades checked against each venue's "
             "settlement. Courses: Kitty Research Lab's Agent School 301 Reviewing a Result, 202 Agreement Is Not "
             "Validation and 101 Lab House Rules (MIT), adapted in `src/cfbmodel/review.py`. Descriptive: no "
             "prediction is made here.\n",
             f"**Bottom line: {bottom}.**\n", "## Findings\n", md(f), "",
             "## Headline record, recomputed\n", md(res["record"]), "",
             "## Steadier measure and luck\n",
             "`past_number`: the average points each graded pick cleared (+) or missed (-) its number by, with its "
             "standard error; steadier than win rate on a small sample. `luck`: the share of 20,000 runs of a bettor "
             "with no edge, buying the same picks at the same prices (the ask on a venue, a coin flip at -110), "
             "that made at least as many units. Under 5% would be hard to put down to luck.\n",
             md(res["measures"], ".2f"), ""]
    if len(res["kalshi"]):
        lines += ["## Kalshi settlement\n", md(res["kalshi"]), ""]
    if len(res["polymarket"]):
        lines += ["## Polymarket US settlement\n", md(res["polymarket"]), ""]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines))
    return path
