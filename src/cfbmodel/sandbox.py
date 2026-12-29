"""The sandbox (rule R006): paper lanes that run beside the live rule, at the same prices, on the same games.

Every game-day run prices every open Kalshi contract once. The live rule (R001) posts its picks from those
prices; the lanes below write down what they would have bought from the very same prices, frozen the first
run they appear, in `<season>/postseason/sandbox.csv`. Nothing here is posted or bought.

    blend_bowls   the live thresholds, with the ratings kept in non-playoff bowl centers (the form before R002/R003)
    ev_positive   any contract with EV above 0 after the fee and 50 contracts at the ask
    favourite     YES on the books' moneyline favourite's winner contract (baseline)
    underdog      YES on the books' moneyline underdog's winner contract (baseline)

Each lane is read with the same measures as the live rule, plus the evidence test and the promotion gate fixed
in R006. Passing the gate makes a lane eligible to be proposed; nothing promotes itself, and baselines never
do. The Sandbox and Production split, the blind baselines and the gate are adapted from aliu2298/edge-machine
(credited in `docs/PROCESS.md`).
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from . import evidence
from .kalshi import COLS as KCOLS
from .kalshi import MIN_DEPTH, bet_text, grade, picks

LANES = {"blend_bowls": "rule", "ev_positive": "rule", "favourite": "baseline", "underdog": "baseline"}
COLS = ["lane", "kind", "family"] + [c for c in KCOLS if c not in ("posted_at", "status")] + ["logged_at"]


def lane_picks(priced: pd.DataFrame, blend: pd.DataFrame | None, min_ev: float = 0.02) -> pd.DataFrame:
    """This run's candidate picks for every lane (at most one per game and family per lane)."""
    out = []
    if blend is not None and len(blend):
        out.append(picks(blend, min_ev).assign(lane="blend_bowls"))
    if len(priced):
        pos = priced[(priced.ev > 0) & (priced.depth.fillna(0) >= MIN_DEPTH)]
        out.append(pos.sort_values("ev", ascending=False).groupby(["game_id", "family"]).head(1)
                   .assign(lane="ev_positive"))
        w = priced[(priced.market == "winner") & (priced.side == "yes") & priced.ask.notna()
                   & priced.anchor.astype(str).str.startswith("moneyline")]
        for _gid, g in w.groupby("game_id"):
            if len(g) != 2 or g.model.iloc[0] == g.model.iloc[1]:
                continue                                    # both teams' contracts, and a favourite, or no baseline
            out.append(g.loc[[g.model.idxmax()]].assign(lane="favourite"))
            out.append(g.loc[[g.model.idxmin()]].assign(lane="underdog"))
    if not out:
        return pd.DataFrame(columns=COLS)
    c = pd.concat(out, ignore_index=True)
    c["kind"] = c.lane.map(LANES)
    return c


def record(path: Path, cands: pd.DataFrame, season: int, now: pd.Timestamp, con=None) -> pd.DataFrame:
    """Append this run's new lane picks (a lane's game and family, once picked, is never re-picked or changed),
    grade every row, write the file, and return it."""
    old = (pd.read_csv(path, keep_default_na=False, na_values=[""], float_precision="round_trip", dtype={"ticker": str})
           if path.exists() else pd.DataFrame(columns=COLS))
    new = cands.copy()
    if len(new) and len(old):
        seen = set(zip(old.lane, old.game_id.astype(int), old.family))
        new = new[[(lane, int(g), f) not in seen for lane, g, f in zip(new.lane, new.game_id, new.family)]]
    if len(new):
        new = new.assign(season=season, bet=[bet_text(r) for r in new.itertuples()], logged_at=now.isoformat())
    rows = pd.concat([old, new.reindex(columns=COLS)], ignore_index=True) if len(new) else old
    if len(rows) and con is not None:
        rows = grade(rows, con)
    path.parent.mkdir(parents=True, exist_ok=True)
    rows.reindex(columns=COLS).to_csv(path, index=False)
    return rows


# ---------------------------------------------------------------- reading the lanes


def _prepare(df: pd.DataFrame, sc: pd.DataFrame, closes: pd.DataFrame) -> pd.DataFrame:
    from .closes import with_clv
    from .review import past_number

    if df.empty:
        return with_clv(df.assign(payout=pd.Series(dtype=float), past_number=pd.Series(dtype=float),
                                  units=pd.Series(dtype=float)), closes, "kalshi")
    d = df.copy()
    d["kickoff"] = pd.to_datetime(d.kickoff, utc=True)
    d["cost"] = d.cost.astype(float)
    d["payout"] = (1 - d.cost) / d.cost
    d["units"] = np.where(d.result.isin(["win", "loss"]), d.units, np.nan)
    d["past_number"] = past_number(d, sc)
    return with_clv(d, closes, "kalshi")


def lane_read(df: pd.DataFrame) -> dict:
    """Every measure the sandbox page shows for one lane, on its graded picks."""
    g = df[df.units.notna()]
    ev = evidence.evidence(g, value="units")
    pn = g.past_number.dropna()
    pn_m, pn_se = evidence.mean_se(pn, g.loc[pn.index, "game_id"]) if len(pn) else (np.nan, np.nan)
    c = df[df.clv.notna()]
    clv_m, clv_se = evidence.mean_se(c.clv, c.game_id) if len(c) else (np.nan, np.nan)
    return {"picks": len(df), "graded": len(g), "games": ev["games"], "w": int((g.result == "win").sum()),
            "l": int((g.result == "loss").sum()), "units": float(g.units.sum()) if len(g) else 0.0,
            "return": ev["mean"], "score": ev["score"], "past_number": pn_m, "past_number_se": pn_se,
            "clv": clv_m, "clv_se": clv_se, "closes": len(c), "evidence": ev,
            "p": evidence.one_sided_p(ev["score"], ev["games"])}


def baseline_return(base: pd.DataFrame, games: set) -> float:
    g = base[base.units.notna() & base.game_id.isin(games)]
    return float(g.units.mean()) if len(g) else np.nan


def gate(read: dict, df: pd.DataFrame, baselines: dict[str, pd.DataFrame]) -> dict:
    """R006's promotion gate for a rule lane: {check: passed}."""
    games = set(df[df.units.notna()].game_id)
    beat = all(not np.isnan(baseline_return(b, games)) and read["return"] > baseline_return(b, games)
               for b in baselines.values()) if games else False
    return {"return after fees above 0": bool(read["return"] > 0), "evidence test passed": evidence.passes(read["evidence"]),
            "closing-line value 0+ on 20+ closes": bool(read["closes"] >= 20 and read["clv"] >= 0),
            "beats both baselines on its games": bool(beat)}


def build(con: duckdb.DuckDBPyConnection, season: int, post_dir: Path) -> dict:
    """Read every lane, the live rule beside them, and the many-lanes checks."""
    from .closes import read as read_closes
    from .review import scores

    sc = scores(con, season)
    closes = read_closes(post_dir / "closes.csv")
    sb = (pd.read_csv(post_dir / "sandbox.csv", keep_default_na=False, na_values=[""], dtype={"ticker": str})
          if (post_dir / "sandbox.csv").exists() else pd.DataFrame(columns=COLS))
    live = (pd.read_csv(post_dir / "kalshi.csv", keep_default_na=False, na_values=[""], dtype={"ticker": str})
            if (post_dir / "kalshi.csv").exists() else pd.DataFrame(columns=KCOLS))
    frames = {"live (R001)": _prepare(live, sc, closes)}
    for lane in LANES:
        frames[lane] = _prepare(sb[sb.lane == lane] if len(sb) else sb, sc, closes)
    reads = {name: lane_read(df) for name, df in frames.items()}
    baselines = {b: frames[b] for b in ("favourite", "underdog")}
    gates = {name: gate(reads[name], frames[name], baselines) for name in ("live (R001)", "blend_bowls", "ev_positive")}
    tested = ["live (R001)", "blend_bowls", "ev_positive"]
    qs = evidence.bh([reads[n]["p"] for n in tested])
    null = evidence.max_score_null({n: frames[n] for n in tested})
    for n, q in zip(tested, qs):
        reads[n]["q"] = q
        reads[n]["adj_p"] = evidence.adjusted_p(reads[n]["score"], null)
    return {"frames": frames, "reads": reads, "gates": gates, "baselines": baselines}


def _pm(x, se, scale=1.0, unit="", digits=1) -> str:
    if x is None or np.isnan(x):
        return "—"
    s = f"{x * scale:+.{digits}f}{unit}"
    return s + (f" ± {1.96 * se * scale:.{digits}f}" if se is not None and not np.isnan(se) and se > 0 else "")


def write_page(res: dict, path: Path, now: pd.Timestamp) -> Path:
    from .publish import _et

    r = res["reads"]
    lines = [f"# {path.parent.parent.name} · Sandbox lanes\n",
             "Paper picks that run beside the live rule, at the same Kalshi prices on the same games, frozen the first "
             "game-day run they appear (rule [R006](../../rules/R006_sandbox_lanes.md)). Nothing here is posted or "
             "bought. Every figure is **running, not read**: the lanes are read once, after the title game, and each "
             "reads TOO FEW until it has 30 graded picks on 10 games.\n",
             f"Updated {_et(now.isoformat())}. Picks: [sandbox.csv](sandbox.csv); closing prices: "
             "[closes.csv](closes.csv).\n",
             "| Lane | Kind | Picks | Graded | Games | Record | Units | Return per pick | Score | Points past the number "
             "| Closing-line value | Closes |",
             "|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|"]
    for name in r:
        x = r[name]
        kind = "live" if name.startswith("live") else LANES[name]
        lines.append(f"| {name} | {kind} | {x['picks']} | {x['graded']} | {x['games']} | {x['w']}–{x['l']} | "
                     f"{x['units']:+.2f} | {_pm(x['return'], None, 100, '%')} | "
                     f"{_pm(x['score'], None, digits=2)} | "
                     f"{_pm(x['past_number'], x['past_number_se'])} | {_pm(x['clv'], x['clv_se'], 100, '¢')} | "
                     f"{x['closes']} |")
    lines += ["", "**Return per pick** is units won per unit risked at the ask plus Kalshi's taker fee. **Score** is "
              "that return over its standard error, counting a game once and never letting the error fall under a fair "
              "lane's at the same prices. **Closing-line value** is Kalshi's mid for our side in the minute before "
              "kickoff minus the ask paid (rule [R004](../../rules/R004_closing_line_value.md)).\n",
              "## The promotion gate\n",
              "A rule lane may be proposed for the live rule only when every check passes (R006). Passing makes it "
              "eligible; the owner decides, and the change is a dated amendment to R001. The live rule is shown "
              "against the same gate.\n",
              "| Lane | " + " | ".join(next(iter(res["gates"].values())).keys()) + " | Evidence test is short of | q "
              "| Best-of-lanes p |",
              "|---|" + "---|" * (len(next(iter(res["gates"].values()))) + 3)]
    for name, gt in res["gates"].items():
        ev = r[name]["evidence"]
        failed = [k for k, v in ev["checks"].items() if not v] if ev["checks"] else ["no graded picks"]
        q, ap = r[name].get("q", np.nan), r[name].get("adj_p", np.nan)
        lines.append(f"| {name} | " + " | ".join("✅" if v else "—" for v in gt.values()) +
                     f" | {'nothing' if not failed else ', '.join(failed)} | "
                     f"{'—' if np.isnan(q) else f'{q:.2f}'} | {'—' if np.isnan(ap) else f'{ap:.2f}'} |")
    lines += ["", "**q** is each lane's false-discovery q-value across the lanes read together (Benjamini-Hochberg); "
              "**best-of-lanes p** is how often the best lane of a sandbox where nobody has an edge (every pick winning "
              "at the chance its ask implies) scores as well.", ""]
    open_n = {n: int(((df.units.isna()) & (df.result.fillna("") == "")).sum()) for n, df in res["frames"].items()}
    lines.append("Open picks by lane: " + ", ".join(f"{n} {k}" for n, k in open_n.items()) + ".\n")
    path.write_text("\n".join(lines))
    return path
