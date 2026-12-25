"""The odds-and-edges dashboard: one self-contained HTML page built from the same numbers as playoff.md.

`build_data` collects everything the page draws (playoff odds under both de-vig methods, Kalshi's
quotes, every futures edge, the quarterfinal books, open and posted bowl contracts) into plain JSON;
`write` drops that JSON into `dashboard_template.html`. The page needs no server: open the file, or
publish it as an artifact.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

TEMPLATE = Path(__file__).with_name("dashboard_template.html")


def _num(x, nd=4):
    if x is None:
        return None
    try:
        f = float(x)
    except (TypeError, ValueError):
        return None
    return None if np.isnan(f) else round(f, nd)


def _quote(quotes: pd.DataFrame, market: str, key) -> dict | None:
    if quotes is None or quotes.empty:
        return None
    hit = quotes[(quotes.market == market) & quotes.key.apply(lambda k: k == key)]
    if hit.empty:
        return None
    r = hit.iloc[0]
    if not (r.yes_bid > 0 or r.yes_ask < 1):
        return None
    return {"bid": _num(r.yes_bid), "ask": _num(r.yes_ask), "bid_size": _num(r.bid_size, 0),
            "ask_size": _num(r.ask_size, 0)}


def build_data(out: dict, cmp: pd.DataFrame, quotes: pd.DataFrame, bracket, bowls: pd.DataFrame | None = None,
               posted: pd.DataFrame | None = None, futures: pd.DataFrame | None = None, now=None) -> dict:
    from .bracket import neutral_line

    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC")).tz_convert("America/New_York")
    sim, alt = out["sim"], out.get("alt", {}).get("sim", out["sim"])
    teams = out["teams"]
    half = {t: (0 if i < 2 else 1) for i, pair in enumerate(bracket.quarterfinals) for t in pair}
    qf_of = {t: bracket.labels[i] for i, pair in enumerate(bracket.quarterfinals) for t in pair}
    data = {
        "built": f"{now:%a %b %-d, %Y, %-I:%M %p} ET",
        "sims": sim["n"],
        "method": {"main": "additive", "alt": out.get("alt", {}).get("method", "multiplicative")},
        "checks": {"line_rmse": _num(out["error"]["line_rmse"], 2), "n": out["error"]["n"],
                   "bias": _num(out["error"]["bias"], 2), "k": _num(out["k"]), "alpha": _num(out["alpha"], 3)},
        "semis_labels": bracket.semifinal_labels,
        "teams": [{"name": t, "seed": bracket.seeds.get(t), "half": half[t], "qf": qf_of[t],
                   "rating": _num(teams[t].market, 2), "sp": _num(teams[t].sp, 1)} for t in sim["names"]],
        "rounds": {r: {t: _num(sim[r][t]) for t in sim["names"]} for r in ("semis", "final", "title")},
        "rounds_alt": {r: {t: _num(alt[r][t]) for t in sim["names"]} for r in ("semis", "final", "title")},
        "kalshi": {r: {t: _quote(quotes, r, t) for t in sim["names"]} for r in ("semis", "final", "title")},
    }
    fr, fr_alt = sim["final_results"], alt["final_results"]
    data["matchups"] = [
        {"a": a, "b": b, "p": _num(v), "pa": _num(fr.get((a, b, a), 0.0)), "pb": _num(fr.get((a, b, b), 0.0)),
         "p_alt": _num(alt["matchups"].get((a, b), 0.0)), "pa_alt": _num(fr_alt.get((a, b, a), 0.0)),
         "pb_alt": _num(fr_alt.get((a, b, b), 0.0)),
         "line": _num(neutral_line(teams[a], teams[b], out["alpha"]), 1), "kalshi": _quote(quotes, "matchup", (a, b))}
        for (a, b), v in sorted(sim["matchups"].items(), key=lambda x: -x[1])]
    data["edges"] = [
        {"market": r.market, "contract": r.contract, "side": r.side, "price": _num(r.price), "depth": _num(r.depth, 0),
         "model": _num(r.model), "edge": _num(r.edge), "ev": _num(r.ev),
         "model_alt": _num(getattr(r, "model_alt", None)), "ev_alt": _num(getattr(r, "ev_alt", None)),
         "pick": bool(r.pick), "pick_one": bool(getattr(r, "pick_one", r.pick)), "ticker": r.ticker}
        for r in cmp.itertuples()] if len(cmp) else []
    kg = out.get("kalshi_games", {})
    data["qf"] = [
        {"game": r.game, "team": r.team, "opponent": r.opponent, "line": _num(r.line, 2), "p": _num(r.p),
         "source": r.source, "books": {b: _num(v) for b, v in r.books.items()},
         "kalshi": ({"bid": _num(kg[i]["yes_bid"]), "ask": _num(kg[i]["yes_ask"])} if i in kg else None)}
        for i, r in enumerate(out["qf"].itertuples())]
    data["bowls"] = _bowls(bowls)
    data["posted"] = _futures(futures) + _posted(posted)
    return data


def _futures(df: pd.DataFrame | None) -> list[dict]:
    if df is None or df.empty:
        return []
    rows = []
    for r in df.itertuples():
        res = r.result if isinstance(r.result, str) and r.result else "pending"
        rows.append({"kickoff": "Futures, posted " + pd.Timestamp(r.posted_at).tz_convert("America/New_York").strftime("%b %-d"),
                     "game": "College Football Playoff", "bet": f"{r.bet} ({r.side.upper()})", "price": _num(r.price),
                     "model": _num(r.model), "ev": _num(r.ev), "result": res,
                     "units": _num(r.units, 2) if res != "pending" else None})
    return rows


def _bowls(priced: pd.DataFrame | None) -> list[dict]:
    """Best side of every open bowl contract with real depth: the closest calls, picks flagged."""
    if priced is None or priced.empty:
        return []
    from .kalshi import bet_text, picks

    chosen = set(picks(priced).ticker + "|" + picks(priced).side) if len(picks(priced)) else set()
    d = priced[priced.depth.fillna(0) >= 50].copy()
    d["bet"] = [bet_text(r) for r in d.itertuples()]
    # one row per game and bet: YES on one team and NO on the other are the same bet
    d = d.sort_values("ev", ascending=False).groupby(["game", "bet"]).head(1).head(14)
    rows = []
    for r in d.itertuples():
        rows.append({"kickoff": pd.Timestamp(r.kickoff).tz_convert("America/New_York").strftime("%a %b %-d, %-I:%M %p"),
                     "game": r.game, "bet": r.bet, "market": r.market, "price": _num(r.ask), "model": _num(r.model),
                     "edge": _num(r.edge), "ev": _num(r.ev), "depth": _num(r.depth, 0), "anchor": r.anchor,
                     "pick": f"{r.ticker}|{r.side}" in chosen})
    return rows


def _posted(df: pd.DataFrame | None) -> list[dict]:
    if df is None or df.empty:
        return []
    rows = []
    for r in df.sort_values("kickoff").itertuples():
        res = r.result if isinstance(r.result, str) and r.result else "pending"
        rows.append({"kickoff": pd.Timestamp(r.kickoff).tz_convert("America/New_York").strftime("%a %b %-d"),
                     "game": r.game, "bet": r.bet, "price": _num(r.ask), "model": _num(r.model), "ev": _num(r.ev),
                     "result": res, "units": _num(r.units, 2) if res != "pending" else None})
    return rows


def write(data: dict, path) -> Path:
    html = TEMPLATE.read_text()
    blob = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html.replace("/*__DATA__*/null", blob, 1))
    return path
