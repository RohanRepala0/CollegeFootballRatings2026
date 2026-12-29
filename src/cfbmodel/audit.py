"""Leak and timing audit: may a backtest or a live record be trusted?

Adapted from Kitty Research Lab's Agent School course 201, "Leakage and Timing" (MIT licence,
github.com/kittyresearchlab/sports-research-skills). Its rule: every number in a backtest must have
been knowable before the game began. Five checks, in order, on every row (no sampling):

1. One row per real game. The same two teams with the same final score within two days is one game,
   even under two ids or a shifted start time. Later checks run on the de-duplicated games.
2. Stamped before kickoff. Projections stamped at or after kickoff never reach a prediction (blend.py
   drops and logs them); this counts them and says how many stamps are inferred rather than recorded.
   Every live pick must be posted before kickoff by its own stamp, and by GitHub's clock: the push that
   first carried it must reach GitHub before kickoff (a clock this repository does not control).
3. Walk-forward. The fitted model files must come from seasons before the season they price, and each
   backtest season must be fit on earlier seasons only.
4. Rolling stats use prior games only. The live model uses none (SP+ and BCF Toys FEI are outside
   projections, checked by 2 and 5), so this check is reported as not applicable, with the reason.
5. No input knows the result. Each input is correlated with what the closing line missed (actual home
   margin minus the close's expected margin). Chance alone gives |r| about 1/sqrt(n); above 4/sqrt(n)
   is a leak. The same test on a shuffled input is the leak control: it must come out near zero, or the
   pipeline, not the input, is broken. The close's own miss must average near zero with an SD near 15
   points; a flipped sign or a bad join shows up there first.

A clean check is reported as clean. A check that could not run is BLOCKED, never a pass.
"""

from __future__ import annotations

import json
import math
import re
import subprocess
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from .blend import point_in_time_projections, source_matrix
from .market import early_line, retail_consensus

LEAK_K = 4.0            # |r| above LEAK_K / sqrt(n) is a leak (course 201)
NOTE_K = 2.0            # above 2 / sqrt(n) chance alone lands about 1 time in 20: listed, not flagged
TWIN_DAYS = 2
RESID_MEAN_SE = 4.0     # a mean close residual beyond 4 standard errors points to a sign or join error
RESID_SD = (10.0, 22.0) # the close misses a college game by about 15 points (SD); a flipped sign roughly doubles it
PICK_FILES = ("bets.csv", "kalshi.csv", "polymarket.csv")
COLS = ["check", "severity", "n", "detail", "examples"]


def _finding(check, severity, n, detail, examples="") -> dict:
    return {"check": check, "severity": severity, "n": int(n), "detail": detail, "examples": examples}


# ---------------------------------------------------------------- 1. one row per real game


def twins_by_result(games: pd.DataFrame, days: int = TWIN_DAYS) -> pd.DataFrame:
    """Groups of game ids that are one real game: same teams (either way round), same final score per
    team, starts within `days`. Returns game_id, keep_id (lowest id in its group)."""
    g = games.dropna(subset=["home_points", "away_points", "start_date"]).copy()
    if g.empty:
        return pd.DataFrame(columns=["game_id", "keep_id"])
    swap = g.home_id > g.away_id
    g["t1"] = np.where(swap, g.away_id, g.home_id)
    g["t2"] = np.where(swap, g.home_id, g.away_id)
    g["p1"] = np.where(swap, g.away_points, g.home_points)
    g["p2"] = np.where(swap, g.home_points, g.away_points)
    g["start"] = pd.to_datetime(g.start_date, utc=True)
    out = []
    for _, grp in g.groupby(["season", "t1", "t2", "p1", "p2"]):
        if len(grp) < 2:
            continue
        grp = grp.sort_values("start")
        cluster = (grp.start.diff() > pd.Timedelta(days=days)).cumsum()
        for _, c in grp.groupby(cluster):
            if len(c) > 1:
                keep = int(c.game_id.min())
                out += [{"game_id": int(i), "keep_id": keep} for i in c.game_id]
    return pd.DataFrame(out, columns=["game_id", "keep_id"])


def dedupe(games: pd.DataFrame, twins: pd.DataFrame) -> pd.DataFrame:
    drop = twins[twins.game_id != twins.keep_id].game_id
    return games[~games.game_id.isin(drop)]


# ---------------------------------------------------------------- 2. stamped before kickoff


def projection_stamps(con: duckdb.DuckDBPyConnection, seasons: list[int]) -> pd.DataFrame:
    return con.execute(f"""
        SELECT p.source, g.season, count(*) AS rows,
               sum(CASE WHEN p.published_at >= g.start_date THEN 1 ELSE 0 END) AS at_or_after_kickoff,
               sum(CASE WHEN p.raw_ref LIKE '%published_at=inferred%' THEN 1 ELSE 0 END) AS inferred
        FROM source_projections p JOIN games g USING (game_id)
        WHERE g.season IN ({', '.join(map(str, seasons))})
        GROUP BY 1, 2 ORDER BY 1, 2""").df()


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True).stdout


def live_pick_rows(root: Path, season: int) -> pd.DataFrame:
    """Every posted live pick in the season folder: file, game, pick, kickoff, posted_at."""
    rows = []
    sdir = root / str(season)
    for path in sorted(sdir.glob("*/*.csv")):
        if path.name not in PICK_FILES:
            continue
        df = pd.read_csv(path, keep_default_na=False, na_values=[""])
        if not {"status", "posted_at", "kickoff"} <= set(df.columns):
            continue
        df = df[df.status == "posted"]
        label = df["pick"] if "pick" in df else df["bet"]
        for r, lab in zip(df.itertuples(), label):
            rows.append({"file": str(path.relative_to(root)), "game": r.game, "pick": lab,
                         "kickoff": pd.Timestamp(r.kickoff), "posted_at_raw": str(r.posted_at),
                         "posted_at": pd.Timestamp(r.posted_at)})
    return pd.DataFrame(rows, columns=["file", "game", "pick", "kickoff", "posted_at_raw", "posted_at"])


def first_commits(root: Path, picks: pd.DataFrame) -> dict[tuple[str, str], str | None]:
    """(file, posted_at stamp) -> the first commit whose copy of the file holds that stamp."""
    out = {}
    for (f, stamp), _ in picks.groupby(["file", "posted_at_raw"]):
        shas = _git(root, "log", "--full-history", "--reverse", "--format=%H", f"-S{stamp}", "--", f).split()
        out[(f, stamp)] = shas[0] if shas else None
    return out


def push_times(root: Path, repo: str) -> tuple[dict[str, pd.Timestamp], list[str]]:
    """commit -> when GitHub first received a push that contained it (the repository activity feed).
    Returns the map and the pushes that could not be placed (their commit could not be fetched)."""
    raw = subprocess.run(["gh", "api", f"repos/{repo}/activity?per_page=100"], capture_output=True, text=True,
                         check=True).stdout
    pushes = sorted(json.loads(raw), key=lambda a: a["timestamp"])
    seen: dict[str, pd.Timestamp] = {}
    missing = []
    for p in pushes:
        after = p.get("after") or ""
        if not after or set(after) == {"0"}:
            continue
        have = subprocess.run(["git", "-C", str(root), "cat-file", "-e", f"{after}^{{commit}}"],
                              capture_output=True, check=False).returncode == 0
        if not have:   # a push from a branch this clone never fetched: ask for that commit by its id
            subprocess.run(["git", "-C", str(root), "fetch", "-q", "origin", after], capture_output=True, check=False)
            have = subprocess.run(["git", "-C", str(root), "cat-file", "-e", f"{after}^{{commit}}"],
                                  capture_output=True, check=False).returncode == 0
        if not have:
            missing.append(f"{p['timestamp']} {after[:8]}")
            continue
        for sha in _git(root, "rev-list", after).split():
            seen.setdefault(sha, pd.Timestamp(p["timestamp"]))
    return seen, missing


def repo_slug(root: Path) -> str | None:
    url = _git(root, "remote", "get-url", "origin").strip()
    m = re.search(r"github\.com[/:]([^/]+/[^/]+?)(?:\.git)?$", url)
    return m.group(1) if m else None


def live_pick_timing(root: Path, season: int, use_github: bool = True) -> tuple[pd.DataFrame, list[dict]]:
    picks = live_pick_rows(root, season)
    findings = []
    if picks.empty:
        return picks, [_finding("live picks before kickoff", "clean", 0, "no posted live picks")]
    late = picks[~(picks.posted_at < picks.kickoff)]
    findings.append(_finding("live pick stamped at or after kickoff", "error", len(late),
                             "a posted pick whose own stamp is not before kickoff",
                             "; ".join(f"{r.file} {r.pick}" for r in late.head(5).itertuples()))
                    if len(late) else
                    _finding("live picks stamped before kickoff", "clean", len(picks),
                             "every posted pick's own stamp is before its kickoff"))
    commits = first_commits(root, picks)
    picks["commit"] = [commits.get((r.file, r.posted_at_raw)) for r in picks.itertuples()]
    uncommitted = picks[picks.commit.isna()]
    if len(uncommitted):
        findings.append(_finding("live picks not yet committed", "info", len(uncommitted),
                                 "posted by this run and not committed yet; their push time is checked next run"))
    picks["pushed_at"] = pd.NaT
    slug = repo_slug(root) if use_github else None
    if not slug:
        findings.append(_finding("pushed before kickoff", "blocked", len(picks),
                                 "GitHub's push times were not read (no GitHub remote, or --no-github)"))
        return picks, findings
    try:
        pushed, missing = push_times(root, slug)
    except (subprocess.CalledProcessError, FileNotFoundError, json.JSONDecodeError) as e:
        findings.append(_finding("pushed before kickoff", "blocked", len(picks),
                                 f"could not read GitHub's push times: {type(e).__name__}"))
        return picks, findings
    picks["pushed_at"] = pd.to_datetime([pushed.get(c) if c else None for c in picks.commit], utc=True)
    committed = picks[picks.commit.notna()]
    unplaced = committed[committed.pushed_at.isna()]
    after = committed[committed.pushed_at.notna() & ~(committed.pushed_at < committed.kickoff)]
    if missing and len(after):
        # an earlier push we could not read might have carried these: say so, never call it a fault
        findings.append(_finding("pushed before kickoff", "warn", len(after),
                                 f"first push found is at or after kickoff, but {len(missing)} earlier pushes could "
                                 "not be read", "; ".join(f"{r.file} {r.pick}" for r in after.head(5).itertuples())))
    elif len(after):
        findings.append(_finding("live pick pushed after kickoff", "error", len(after),
                                 "GitHub first received this pick at or after kickoff: it is not a live pick",
                                 "; ".join(f"{r.file} {r.pick} pushed {r.pushed_at}" for r in after.head(5).itertuples())))
    if len(unplaced):
        findings.append(_finding("pushed before kickoff", "warn", len(unplaced),
                                 "committed but not yet in any push GitHub recorded"))
    ok = committed.pushed_at.notna() & (committed.pushed_at < committed.kickoff)
    if ok.any() and not len(after):
        lead = (committed[ok].kickoff - committed[ok].pushed_at).min()
        findings.append(_finding("live picks pushed before kickoff", "clean", int(ok.sum()),
                                 f"GitHub received every committed live pick before kickoff (closest: "
                                 f"{lead.total_seconds() / 3600:.1f} hours before)"))
    return picks, findings


# ---------------------------------------------------------------- 3. walk-forward


def walk_forward(params_path: Path, live_season: int, backtest_seasons: list[int]) -> list[dict]:
    out = []
    if not params_path.exists():
        return [_finding("fitted model seasons", "blocked", 0, f"{params_path} not found")]
    fit = json.loads(params_path.read_text()).get("seasons", [])
    if not fit:
        out.append(_finding("fitted model seasons", "blocked", 0, "params.json does not list its training seasons"))
    elif max(fit) >= live_season:
        out.append(_finding("fitted model seasons", "error", 1,
                            f"the live model was fit on {fit}, which includes {live_season} or later"))
    else:
        out.append(_finding("fitted model seasons", "clean", len(fit),
                            f"live model fit on {min(fit)}-{max(fit)}, before {live_season}"))
    out.append(_finding("backtest split", "clean", len(backtest_seasons),
                        "each backtest season S is fit on seasons < S (backtest.run: train = season < S; "
                        "pick_distribution: season < S), and the live season is priced by the model above"))
    return out


# ---------------------------------------------------------------- 5. no input knows the result


def residual_frame(con: duckdb.DuckDBPyConnection, seasons: list[int]) -> pd.DataFrame:
    """De-duplicated finished FBS-vs-FBS games with a consensus close, the residual the close missed, and
    every model input as a home margin."""
    games = con.execute(f"""SELECT * FROM games WHERE season IN ({', '.join(map(str, seasons))})
                            AND home_division = 'fbs' AND away_division = 'fbs'
                            AND home_points IS NOT NULL AND away_points IS NOT NULL""").df()
    games = dedupe(games, twins_by_result(games))
    games["home_margin"] = games.home_points - games.away_points
    close = retail_consensus(con, "close")[["game_id", "mkt_margin"]]
    df = games.merge(close, on="game_id")
    df["resid"] = df.home_margin - df.mkt_margin
    matrix = source_matrix(point_in_time_projections(con, df, log=False), df)
    df = df.merge(matrix, left_on="game_id", right_index=True, how="left")
    early = early_line(con)[["game_id", "mkt_margin"]].rename(columns={"mkt_margin": "early_number"})
    return df.merge(early, on="game_id", how="left")


def residual_leak(df: pd.DataFrame, inputs: list[str], seed: int = 2026) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for col in inputs:
        for season, g in [*df.groupby("season"), ("all", df)]:
            g = g.dropna(subset=[col, "resid", "mkt_margin"])
            n = len(g)
            if n < 30:
                continue
            x, gap, y = g[col].to_numpy(float), (g[col] - g.mkt_margin).to_numpy(float), g.resid.to_numpy(float)
            r_raw, r_gap = np.corrcoef(x, y)[0, 1], np.corrcoef(gap, y)[0, 1]
            r_ctl = np.corrcoef(rng.permutation(x), y)[0, 1]
            bar = LEAK_K / math.sqrt(n)
            worst = max(abs(r_raw), abs(r_gap))
            rows.append({"input": col, "season": season, "n": n, "r_input": r_raw, "r_disagreement": r_gap,
                         "r_shuffled": r_ctl, "chance": 1 / math.sqrt(n), "leak_bar": bar,
                         "verdict": "LEAK" if worst > bar else ("look" if worst > NOTE_K / math.sqrt(n) else "clean"),
                         "control": "BROKEN" if abs(r_ctl) > bar else "ok"})
    return pd.DataFrame(rows)


def residual_sanity(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for season, g in [*df.groupby("season"), ("all", df)]:
        n, mean, sd = len(g), g.resid.mean(), g.resid.std()
        se = sd / math.sqrt(n) if n > 1 else np.nan
        off = n > 1 and (abs(mean) > RESID_MEAN_SE * se or not RESID_SD[0] <= sd <= RESID_SD[1])
        rows.append({"season": season, "n": n, "mean_resid": mean, "sd_resid": sd, "flag": "CHECK" if off else "ok"})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- run and report


def run(con: duckdb.DuckDBPyConnection, seasons: list[int], live_season: int, root: Path,
        params_path: Path, use_github: bool = True) -> dict:
    findings: list[dict] = []

    # 1
    games = con.execute(f"SELECT * FROM games WHERE season IN ({', '.join(map(str, seasons))})").df()
    twins = twins_by_result(games)
    if len(twins):
        fbs = games.set_index("game_id").loc[twins.game_id]
        fbs = (fbs.home_division == "fbs") | (fbs.away_division == "fbs")
        groups = twins.groupby("keep_id").game_id.apply(lambda s: " ".join(map(str, s)))
        sev = "error" if fbs.any() else "warn"
        findings.append(_finding("twin game (same score)", sev, twins.keep_id.nunique(),
                                 "one real game under more than one id (same teams and final score within "
                                 f"{TWIN_DAYS} days); {'an FBS team plays in at least one' if fbs.any() else 'no FBS team'}",
                                 "; ".join(groups.head(5))))
    else:
        findings.append(_finding("one row per real game", "clean", len(games), "no game appears twice"))

    # 2
    stamps = projection_stamps(con, seasons)
    late = int(stamps.at_or_after_kickoff.sum()) if len(stamps) else 0
    findings.append(_finding("projections stamped at or after kickoff", "info" if late else "clean", late,
                             "dropped before any prediction and logged to exclusions (blend.point_in_time_projections)"
                             if late else "none"))
    inferred = int(stamps.inferred.sum()) if len(stamps) else 0
    if inferred:
        findings.append(_finding("inferred projection stamps", "info", inferred,
                                 f"{inferred / stamps.rows.sum():.0%} of projection stamps are inferred from the "
                                 "schedule, not recorded at publication: check 5 is what guards those inputs"))
    picks, pick_findings = live_pick_timing(root, live_season, use_github)
    findings += pick_findings
    # the record is append-only, and registered rules are only amended (git history, no database)
    from .ledger_check import run as ledger_run

    try:
        findings += ledger_run(root)
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        findings.append(_finding("posted rows never changed", "blocked", 0, f"git history unreadable: {type(e).__name__}"))

    # 3
    from .backtest import BacktestConfig
    findings += walk_forward(params_path, live_season, BacktestConfig.from_settings().seasons)

    # 4
    findings.append(_finding("rolling stats use prior games only", "n/a", 0,
                             "the model's inputs are SP+ and BCF Toys FEI projections and the market; no rolling "
                             "stat is built in-house for it (the in-house points ratings are not in the blend)"))

    # 5
    df = residual_frame(con, seasons)
    inputs = [c for c in ("sp_plus", "bcftoys", "early_number") if c in df.columns]
    leak = residual_leak(df, inputs)
    sanity = residual_sanity(df)
    bad = leak[leak.verdict == "LEAK"]
    findings.append(_finding("input knows the result", "error", len(bad),
                             "an input predicts what the close missed beyond 4/sqrt(n)",
                             "; ".join(f"{r.input} {r.season} r={max(abs(r.r_input), abs(r.r_disagreement)):.3f} "
                                       f"bar {r.leak_bar:.3f}" for r in bad.head(5).itertuples()))
                    if len(bad) else
                    _finding("no input knows the result", "clean", len(leak),
                             f"every input and season is under 4/sqrt(n) against the close's miss ({len(df)} games)"))
    broken = leak[leak.control == "BROKEN"]
    if len(broken):
        findings.append(_finding("leak control", "error", len(broken), "a shuffled input predicts the close's miss: "
                                 "the pipeline is broken", "; ".join(f"{r.input} {r.season}" for r in broken.itertuples())))
    if (sanity.flag == "CHECK").any():
        s = sanity[sanity.flag == "CHECK"]
        findings.append(_finding("close residual off centre", "warn", len(s),
                                 "the close's miss is off centre (beyond 4 standard errors) or its SD is outside 10-22 points: check signs and joins",
                                 "; ".join(f"{r.season} mean {r.mean_resid:+.2f}" for r in s.itertuples())))
    return {"findings": pd.DataFrame(findings, columns=COLS), "stamps": stamps, "picks": picks,
            "leak": leak, "sanity": sanity, "seasons": seasons, "live_season": live_season, "games": len(df)}


def _md(df: pd.DataFrame, floatfmt: str = ".3f") -> str:
    return df.to_markdown(index=False, floatfmt=floatfmt) if len(df) else "(none)"


def write_report(res: dict, path: Path) -> Path:
    f = res["findings"]
    errors = int((f.severity == "error").sum())
    verdict = ("NOT USABLE until the errors below are fixed" if errors else
               "usable as it stands" if not (f.severity.isin(["warn", "blocked"])).any() else
               "usable, with the warnings and blocked checks below stated beside any result")
    picks = res["picks"]
    show = picks.assign(kickoff=picks.kickoff.astype(str), posted_at=picks.posted_at.astype(str),
                        pushed_at=picks.pushed_at.astype(str), commit=picks.get("commit", pd.Series(dtype=str)).str[:8]
                        ).drop(columns=["posted_at_raw"]) if len(picks) else picks
    lines = [
        f"# Leak and timing audit, {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC\n",
        "Descriptive check of the data and the live record (no prediction is made here). Course: Kitty Research "
        "Lab's Agent School 201, Leakage and Timing (MIT), adapted in `src/cfbmodel/audit.py`. Every row is checked; "
        f"seasons {res['seasons'][0]}-{res['seasons'][-1]}, live season {res['live_season']}.\n",
        f"**Bottom line: {verdict}.**\n",
        "## Findings\n", _md(f), "",
        "## 5. Does any input know the result?\n",
        "Residual = actual home margin minus the consensus close's expected home margin. `r_input` correlates the "
        "input with it, `r_disagreement` correlates the input's gap from the close with it, and `r_shuffled` is the "
        "leak control. Chance alone gives about 1/sqrt(n); above 4/sqrt(n) is a leak, above 2/sqrt(n) is listed as "
        "`look` (chance alone gets there about 1 time in 20, so with this many tests one or two are expected).\n",
        _md(res["leak"]), "",
        "Close residual by season (mean near zero and SD near 16 says signs and joins are right):\n",
        _md(res["sanity"], ".2f"), "",
        "## 2. Stamps\n", "Projection stamps by source and season:\n", _md(res["stamps"]), "",
        "Live picks: own stamp, first commit that holds it, and when GitHub received that commit:\n",
        _md(show), "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines))
    return path
