"""R002 and R003, run once: in non-playoff bowl games, do SP+ and FEI know anything the close does not?

Definitions, measures and verdicts are fixed in rules/R002_bowl_ratings_spreads.md and
rules/R003_bowl_ratings_totals.md (registered before this script was run). Writes
reports/bowl_ratings_<date>.md.

Run: uv run python scripts/research/r002_r003_bowl_ratings.py
"""

from __future__ import annotations

import math
from datetime import date
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from cfbmodel import publish
from cfbmodel.audit import dedupe, twins_by_result
from cfbmodel.blend import point_in_time_projections, source_matrix
from cfbmodel.market import early_line, retail_consensus
from cfbmodel.totals import consensus_total, early_total

ROOT = Path(__file__).resolve().parents[2]
SEASONS = [2021, 2022, 2023, 2024, 2025]
LIVE = 2026
GAP = 2.0            # |ratings - close| needed for a pick (both rules)
MIN_PICKS = 100      # under this the verdict is TOO FEW (both rules)
RUNS = 20000         # luck yardstick
SHUFFLES = 200       # shuffled-ratings control
SEED = 2029


def load_games(con: duckdb.DuckDBPyConnection, season_type: str, seasons: list[int]) -> pd.DataFrame:
    rows = []
    for s in seasons:
        g = con.execute("""SELECT * FROM games WHERE season = ? AND season_type = ? AND home_division = 'fbs'
                           AND away_division = 'fbs' AND home_points IS NOT NULL AND away_points IS NOT NULL""",
                        [s, season_type]).df()
        notes = publish.game_notes(con, s) if season_type == "postseason" else {}
        g["note"] = g.game_id.map(lambda x, n=notes: n.get(int(x), ""))
        rows.append(g)
    g = pd.concat(rows, ignore_index=True)
    g = dedupe(g, twins_by_result(g))
    if season_type == "postseason":
        low = g.note.str.lower()
        cfp = low.str.contains("playoff") | low.str.startswith("cfp") | low.str.contains("national championship")
        g = g[~cfp & g.neutral_site.astype(bool)]
    return g.reset_index(drop=True)


def frame(con: duckdb.DuckDBPyConnection, g: pd.DataFrame) -> pd.DataFrame:
    proj = point_in_time_projections(con, g, log=False)          # strictly before kickoff
    m = source_matrix(proj, g)                                    # both sources include home field
    t = proj.dropna(subset=["exp_total"]).pivot_table(index="game_id", columns="source", values="exp_total",
                                                      aggfunc="last")
    df = (g.merge(retail_consensus(con, "close")[["game_id", "mkt_margin"]], on="game_id", how="left")
           .merge(consensus_total(con, "close")[["game_id", "mkt_total"]], on="game_id", how="left")
           .merge(early_line(con)[["game_id", "mkt_margin"]].rename(columns={"mkt_margin": "early_margin"}),
                  on="game_id", how="left")
           .merge(early_total(con), on="game_id", how="left"))
    df["r_margin"] = df.game_id.map(m.mean(axis=1))
    df["r_total"] = df.game_id.map(t.mean(axis=1))
    df["margin"] = df.home_points - df.away_points
    df["total"] = df.home_points + df.away_points
    return df


def ratings_side(df: pd.DataFrame, rating: str, close: str, outcome: str) -> pd.DataFrame:
    """Picks with |rating - close| >= GAP; ppn = points past the closing number for the ratings side."""
    d = df.dropna(subset=[rating, close, outcome])
    d = d[(d[rating] - d[close]).abs() >= GAP].copy()
    d["side"] = np.sign(d[rating] - d[close])
    d["ppn"] = d.side * (d[outcome] - d[close])
    return d


def summarize(ppn: np.ndarray, rng: np.random.Generator) -> dict:
    n = len(ppn)
    if n == 0:
        return {"n": 0}
    mean = float(ppn.mean())
    se = float(ppn.std(ddof=1) / math.sqrt(n)) if n > 1 else float("nan")
    w, lo, p = int((ppn > 0).sum()), int((ppn < 0).sum()), int((ppn == 0).sum())
    units = w * 100 / 110 - lo
    hits, a = 0, np.abs(ppn)
    for k in range(0, RUNS, 1000):                                  # a random side in each pick, in chunks
        flips = rng.choice([-1.0, 1.0], size=(min(1000, RUNS - k), n))
        hits += int(((flips * a).mean(axis=1) >= mean).sum())
    luck = hits / RUNS
    return {"n": n, "mean": mean, "se": se, "lo": mean - 1.96 * se, "hi": mean + 1.96 * se,
            "record": f"{w}-{lo}" + (f"-{p}" if p else ""), "units": units, "luck": luck}


def shuffled_control(df: pd.DataFrame, rating: str, close: str, outcome: str, rng: np.random.Generator) -> dict:
    d = df.dropna(subset=[rating, close, outcome]).copy()
    means = []
    for _ in range(SHUFFLES):
        d["_r"] = rng.permutation(d[rating].to_numpy())
        means.append(ratings_side(d, "_r", close, outcome).ppn.mean())
    means = np.asarray(means)
    return {"mean": float(means.mean()), "sd": float(means.std(ddof=1))}


def slope(df: pd.DataFrame, rating: str, close: str, outcome: str) -> dict:
    d = df.dropna(subset=[rating, close, outcome])
    x, y = (d[rating] - d[close]).to_numpy(float), (d[outcome] - d[close]).to_numpy(float)
    b = float(np.sum(x * y) / np.sum(x * x))                      # through the origin: the close is the anchor
    resid = y - b * x
    se = float(math.sqrt(np.sum(resid ** 2) / (len(x) - 1) / np.sum(x * x)))
    return {"n": len(x), "b": b, "se": se}


def early_move(df: pd.DataFrame, rating: str, early: str, close: str) -> dict:
    """Where the ratings differ from the early number by GAP or more: points the close moved towards them."""
    d = df.dropna(subset=[rating, early, close])
    d = d[(d[rating] - d[early]).abs() >= GAP]
    mv = (np.sign(d[rating] - d[early]) * (d[close] - d[early])).to_numpy(float)
    n = len(mv)
    if n < 2:
        return {"n": n}
    return {"n": n, "mean": float(mv.mean()), "se": float(mv.std(ddof=1) / math.sqrt(n)),
            "away": float((mv < 0).mean()), "towards": float((mv > 0).mean())}


def verdict(s: dict) -> tuple[str, str]:
    if s["n"] < MIN_PICKS:
        return "TOO FEW", "none"
    if s["lo"] > 0:
        return "REJECTED: the ratings still help in bowls", "keep the blend as it is"
    if s["hi"] < 0:
        return "SUPPORTED: the ratings hurt in bowls", "price non-playoff bowl games from the market alone"
    return "NO EDGE SHOWN for the ratings in bowls", "price non-playoff bowl games from the market alone"


def run() -> dict:
    con = duckdb.connect(str(ROOT / "data" / "cfb.duckdb"), read_only=True)
    bowls = frame(con, load_games(con, "postseason", SEASONS))
    regular = frame(con, load_games(con, "regular", SEASONS))
    live = frame(con, load_games(con, "postseason", [LIVE]))
    out = {}
    for rule, rating, close, outcome, early in (("R002 spreads", "r_margin", "mkt_margin", "margin", "early_margin"),
                                                ("R003 totals", "r_total", "mkt_total", "total", "early_total")):
        rng = np.random.default_rng(SEED)
        res = {"bowls": summarize(ratings_side(bowls, rating, close, outcome).ppn.to_numpy(float), rng)}
        res["by_season"] = {s: summarize(ratings_side(bowls[bowls.season == s], rating, close, outcome)
                                         .ppn.to_numpy(float), rng) for s in SEASONS}
        res["regular"] = summarize(ratings_side(regular, rating, close, outcome).ppn.to_numpy(float), rng)
        res["live_2026"] = summarize(ratings_side(live, rating, close, outcome).ppn.to_numpy(float), rng)
        res["control"] = shuffled_control(bowls, rating, close, outcome, rng)
        res["slope_bowls"] = slope(bowls, rating, close, outcome)
        res["slope_regular"] = slope(regular, rating, close, outcome)
        res["move_bowls"] = early_move(bowls, rating, early, close)
        res["move_regular"] = early_move(regular, rating, early, close)
        res["verdict"], res["action"] = verdict(res["bowls"])
        out[rule] = res
    return out


def fmt(s: dict) -> str:
    if not s.get("n"):
        return "| 0 | | | | | |"
    return (f"| {s['n']} | {s['mean']:+.2f} ± {1.96 * s['se']:.2f} | {s['record']} | {s['units']:+.2f} | "
            f"{s['luck']:.0%} |")


def write(out: dict, path: Path) -> None:
    lines = ["# R002 and R003: the ratings against the close in bowl games\n",
             "Predictive test, run once as registered in `rules/R002_bowl_ratings_spreads.md` and "
             "`rules/R003_bowl_ratings_totals.md`. Non-playoff, neutral-site FBS bowls 2021-2025; a pick is the side "
             f"SP+ and FEI favour when they differ from the close by {GAP:g} points or more. Script: "
             "`scripts/research/r002_r003_bowl_ratings.py`.\n"]
    for rule, r in out.items():
        b = r["bowls"]
        lines += [f"## {rule}\n",
                  f"**Verdict: {r['verdict']}.** Action fixed in the rule file: {r['action']}.\n",
                  "| Sample | Picks | Points past the closing number (95%) | Record | Units at -110 | Luck did as well |",
                  "|---|---:|---:|---|---:|---:|",
                  "| Bowls 2021-2025 (deciding) " + fmt(b),
                  *[f"| Bowls {s} " + fmt(v) for s, v in r["by_season"].items()],
                  "| Regular season 2021-2025 (beside) " + fmt(r["regular"]),
                  "| Bowls 2026 so far (beside; TOO FEW alone) " + fmt(r["live_2026"]), ""]
        c, sb, sr, mb, mr = r["control"], r["slope_bowls"], r["slope_regular"], r["move_bowls"], r["move_regular"]
        lines += [f"- Shuffled control: ratings shuffled across bowl games {SHUFFLES} times, mean points past the "
                  f"number {c['mean']:+.2f} (SD {c['sd']:.2f} across shuffles): "
                  f"{'ok' if abs(c['mean']) < 1.96 * b['se'] else 'CHECK'} (bar: the deciding measure's own 95% range, "
                  f"±{1.96 * b['se']:.2f}; the shuffles share one set of games, so their spread alone understates it).",
                  f"- Weight the close's miss puts on the ratings gap (all games, no threshold): bowls "
                  f"{sb['b']:+.3f} ± {1.96 * sb['se']:.3f} (n {sb['n']}); regular season {sr['b']:+.3f} ± "
                  f"{1.96 * sr['se']:.3f} (n {sr['n']}).",
                  *([f"- Early number to close, where the ratings differ from the early number by {GAP:g}+: the "
                     f"close moved {mb['mean']:+.2f} ± {1.96 * mb['se']:.2f} points towards the ratings in bowls "
                     f"(n {mb['n']}; away {mb['away']:.0%}, towards {mb['towards']:.0%}); regular season "
                     f"{mr['mean']:+.2f} ± {1.96 * mr['se']:.2f} (n {mr['n']}; away {mr['away']:.0%}, towards "
                     f"{mr['towards']:.0%})."] if mb.get("n", 0) > 1 and mr.get("n", 0) > 1 else
                    ["- Early number to close: too few early numbers to compare."]), ""]
    path.write_text("\n".join(lines))


if __name__ == "__main__":
    res = run()
    out = ROOT / "reports" / f"bowl_ratings_{date.today().isoformat()}.md"
    write(res, out)
    print(out.read_text())
