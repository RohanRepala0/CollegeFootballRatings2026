"""Moneylines from every book, with the margin removed, combined into one price per game.

Best practice is not to trust a single book: each book's price is noisy (stale lines, its own
customers, its own margin), and the average of several books is a better forecast than any one.
`evaluate` checks that on 2022-2026 closing moneylines instead of assuming it: every de-vig method
and every way of combining books is scored by log loss on games played, chosen on 2022-2025 and then
confirmed on 2026, which none of the choices saw.

De-vig methods for a two-way market with implied chances q_home + q_away = S > 1:

* multiplicative: p = q / S (the margin is spread in proportion to price)
* additive:       p = q - (S - 1) / 2 (the same margin taken from both sides)
* power:          p = q ** k with k chosen so the two add to 1 (more margin taken from the underdog)
* shin:           Shin's (1993) model of a book facing some informed money (also leans on the underdog)
"""

from __future__ import annotations

import duckdb
import numpy as np
import pandas as pd
from scipy.optimize import brentq

METHODS = ("multiplicative", "additive", "power", "shin")
COMBINE = ("median", "mean", "logit_mean")
# chosen by `evaluate` on 2022-2025 and confirmed on 2026 (reports/odds_<date>.md)
METHOD = "additive"      # equal to Shin for a two-way market
HOW = "logit_mean"


def implied(american: float) -> float:
    return 100 / (american + 100) if american > 0 else -american / (-american + 100)


def devig(ml_home: float, ml_away: float, method: str | None = None) -> float:
    """Home-win chance from a two-way moneyline with the book's margin removed."""
    method = method or METHOD
    h, a = implied(ml_home), implied(ml_away)
    s = h + a
    if method == "multiplicative" or s <= 1:
        return h / s
    if method == "additive":
        return float(np.clip(h - (s - 1) / 2, 1e-4, 1 - 1e-4))
    if method == "power":
        k = brentq(lambda k: h ** k + a ** k - 1, 1e-6, 50)
        return h ** k
    if method == "shin":
        def p(z, q):
            return (np.sqrt(z * z + 4 * (1 - z) * q * q / s) - z) / (2 * (1 - z))
        z = brentq(lambda z: p(z, h) + p(z, a) - 1, 0.0, 0.999)
        return float(p(z, h))
    raise ValueError(method)


# A book's moneyline must agree with its own spread: the moneyline's implied line (logit / K_CHECK)
# within MAX_GAP points of the spread. K_CHECK is the slope fit to every CFBD book 2022-2026. On
# upcoming games CFBD's Bovada moneylines lag its spreads (Louisiana Tech an 8-point underdog at -142,
# Dec 2026), and averaging them in manufactured Kalshi "edges". On finished games 1-4 points all score
# alike (within noise); 2.5 was best on 2022-2025 and held on 2026. It drops 14% of Bovada's closing
# moneylines and 4% of DraftKings'.
K_CHECK = 0.1153
MAX_GAP = 2.5


def own_spread_gap(ml_home: float, ml_away: float, home_spread: float) -> float:
    """Points between the line a moneyline implies and the same book's spread (nan without a spread)."""
    if home_spread is None or pd.isna(home_spread):
        return float("nan")
    p = np.clip(devig(ml_home, ml_away), 1e-4, 1 - 1e-4)
    return float(np.log(p / (1 - p)) / K_CHECK + home_spread)


def book_lines(con: duckdb.DuckDBPyConnection, snapshot: str = "close", check: bool = True) -> pd.DataFrame:
    """Latest moneyline per game and book (CFBD's books), both sides present and well formed, and (with
    `check`) agreeing with the book's own spread."""
    d = con.execute("""SELECT game_id, provider, ml_home, ml_away, home_spread FROM lines
                       WHERE snapshot = ? AND provider LIKE 'cfbd:%' AND ml_home IS NOT NULL AND ml_away IS NOT NULL
                       QUALIFY row_number() OVER (PARTITION BY game_id, provider ORDER BY fetched_at DESC) = 1""",
                    [snapshot]).df()
    d = d[(d.ml_home.abs() >= 100) & (d.ml_away.abs() >= 100)].copy()
    # a sound two-way price has a small positive margin; anything else is a data error
    s = [implied(h) + implied(a) for h, a in zip(d.ml_home, d.ml_away)]
    d = d[[1.0 < x < 1.15 for x in s]].copy()
    d["book"] = d.provider.str.replace("cfbd:", "", regex=False)
    if check and len(d):
        gap = np.array([own_spread_gap(h, a, sp) for h, a, sp in zip(d.ml_home, d.ml_away, d.home_spread)])
        d = d[~(np.abs(gap) > MAX_GAP)].copy()
    return d


def book_probs(lines: pd.DataFrame, method: str | None = None) -> pd.DataFrame:
    out = lines.copy()
    out["p"] = [devig(h, a, method) for h, a in zip(out.ml_home, out.ml_away)]
    return out


def combine(p: pd.Series, how: str | None = None) -> float:
    how = how or HOW
    p = p.clip(1e-4, 1 - 1e-4)
    if how == "median":
        return float(p.median())
    if how == "mean":
        return float(p.mean())
    if how == "logit_mean":
        z = np.log(p / (1 - p)).mean()
        return float(1 / (1 + np.exp(-z)))
    raise ValueError(how)


def consensus(con: duckdb.DuckDBPyConnection, method: str | None = None, how: str | None = None,
              snapshot: str = "close") -> pd.DataFrame:
    """One home-win chance per game from every book that has a moneyline, indexed by game_id:
    p_ml, n_books, books (names) and the per-book spread of opinion (lo, hi)."""
    d = book_probs(book_lines(con, snapshot), method)
    if d.empty:
        return pd.DataFrame(columns=["p_ml", "n_books", "books", "lo", "hi", "book"])
    g = d.groupby("game_id")
    out = pd.DataFrame({
        "p_ml": g.p.apply(lambda s: combine(s, how)),
        "n_books": g.p.size(),
        "books": g.book.apply(lambda s: ", ".join(sorted(s))),
        "lo": g.p.min(), "hi": g.p.max()})
    out["book"] = np.where(out.n_books > 1, "consensus of " + out.n_books.astype(str) + " books",
                           out.books)
    out.index = out.index.astype(int)
    return out


def _results(con, seasons) -> pd.DataFrame:
    return con.execute(f"""SELECT game_id, season, (home_points > away_points)::INT AS y FROM games
                           WHERE season IN ({','.join(map(str, seasons))}) AND home_points IS NOT NULL
                           AND home_points <> away_points""").df()


def _ll_each(p, y):
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def _ll(p, y):
    p = np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def evaluate(con: duckdb.DuckDBPyConnection, seasons=range(2022, 2027), holdout: int = 2026) -> dict:
    """Score every de-vig method, every single book and every combination on games played.

    `methods`: each method on all games with any book (median across books).
    `sources`: on games every book priced, each book alone vs each combination (paired, same games),
    with the paired standard error of the gap to the best single book.
    """
    res = _results(con, list(seasons))
    lines = book_lines(con).merge(res, on="game_id")
    raw = book_lines(con, check=False).merge(res, on="game_id")
    chk = []
    for name, frame in (("every moneyline", raw), ("moneylines that agree with their spread", lines)):
        c = consensus_frame(frame, METHOD, HOW)
        for part, sub in (("2022-2025", c[c.season < holdout]), (str(holdout), c[c.season == holdout])):
            chk.append({"lines": name, "games": part, "n": len(sub), "log_loss": _ll(sub.p, sub.y)})
    # paired on the games both versions price
    a_ = consensus_frame(raw, METHOD, HOW).merge(consensus_frame(lines, METHOD, HOW), on=["game_id", "season", "y"],
                                                  suffixes=("_raw", "_chk"))
    for part, sub in (("2022-2025", a_[a_.season < holdout]), (str(holdout), a_[a_.season == holdout])):
        g = _ll_each(sub.p_chk, sub.y) - _ll_each(sub.p_raw, sub.y)
        chk.append({"lines": "gap, checked minus every (same games)", "games": part, "n": len(sub),
                    "log_loss": float(g.mean()), "se": float(g.std(ddof=1) / np.sqrt(len(g)))})
    check = pd.DataFrame(chk)
    rows, per_game = [], {}
    for m in METHODS:
        d = book_probs(lines, m)
        per_game[m] = d.groupby(["game_id", "season", "y"]).p.median().reset_index()
    for m, c in per_game.items():
        base = per_game["multiplicative"]
        for part, keep in (("2022-2025", c.season < holdout), (str(holdout), c.season == holdout)):
            sub, ref = c[keep], base[keep]
            y = sub.y.values
            gap = _ll_each(sub.p, y) - _ll_each(ref.p, y)
            rows.append({"method": m, "games": part, "n": len(sub), "log_loss": _ll(sub.p, y),
                         "brier": float(np.mean((sub.p - y) ** 2)), "vs_multiplicative": float(gap.mean()),
                         "se": float(gap.std(ddof=1) / np.sqrt(len(gap)))})
    methods = pd.DataFrame(rows)

    d = book_probs(lines, METHOD)
    books = sorted(d.book.unique())
    old = "DraftKings"          # the single book the bracket and Kalshi winners used before
    wide = d.pivot_table(index=["game_id", "season", "y"], columns="book", values="p").reset_index()
    full = wide.dropna(subset=books)
    two = wide[wide[books].notna().sum(axis=1) >= 2]
    srcs = []
    for name, frame in (("all books priced", full), ("two or more books priced", two)):
        for part, sub in (("2022-2025", frame[frame.season < holdout]), (str(holdout), frame[frame.season == holdout])):
            if sub.empty:
                continue
            preds = {b: sub[b] for b in books}
            for how in COMBINE:
                preds[how] = sub[books].apply(lambda r: combine(r.dropna(), how), axis=1)
            y = sub.y.values
            per = {k: -(y * np.log(np.clip(v, 1e-6, 1)) + (1 - y) * np.log(np.clip(1 - v, 1e-6, 1)))
                   for k, v in preds.items()}
            ok = sub[old].notna()
            for k, v in per.items():
                if v.isna().any():
                    continue
                gap = (v - per[old])[ok]
                srcs.append({"sample": name, "games": part, "n": len(sub), "source": k, "log_loss": float(v.mean()),
                             "vs_draftkings": float(gap.mean()), "se": float(gap.std(ddof=1) / np.sqrt(ok.sum())),
                             "n_dk": int(ok.sum())})
    sources = pd.DataFrame(srcs)

    # calibration of the chosen consensus on underdogs (the bias the spread-based chance had)
    c = consensus_frame(lines, METHOD, HOW)
    c["dog_p"] = np.minimum(c.p, 1 - c.p)
    c["dog_won"] = np.where(c.p < 0.5, c.y, 1 - c.y)
    bins = pd.cut(c.dog_p, [0, 0.1, 0.2, 0.3, 0.4, 0.5])
    calib = c.groupby(bins, observed=True).agg(n=("y", "size"), predicted=("dog_p", "mean"),
                                               won=("dog_won", "mean")).reset_index()
    calib["dog_p"] = calib.dog_p.astype(str)
    return {"methods": methods, "sources": sources, "calibration": calib, "books": books, "check": check}


def consensus_frame(lines: pd.DataFrame, method: str, how: str) -> pd.DataFrame:
    d = book_probs(lines, method)
    return d.groupby(["game_id", "season", "y"]).p.apply(lambda s: combine(s, how)).reset_index()


def write_report(ev: dict, path) -> None:
    from pathlib import Path

    def md(df):
        return df.to_markdown(index=False, floatfmt=".4f")

    text = f"""# Which moneyline to trust: one book or all of them

Closing moneylines from CFBD's books ({', '.join(ev['books'])}), FBS and FCS games 2022-2026 that
were played. Every choice below was made on 2022-2025; 2026 is the check. Lower log loss is better.
A coin flip scores 0.6931.

## De-vig method (median across books)

`vs_multiplicative` is the paired log-loss gap to the multiplicative method used before.

{md(ev['methods'])}

## One book or the combination

Paired on the same games. `vs_draftkings` is the log-loss gap to DraftKings alone, the single book
used before (negative = better than DraftKings), with its paired standard error over `n_dk` games.

{md(ev['sources'])}

## Dropping moneylines that disagree with their own spread

A book's moneyline is dropped when the line it implies sits more than {MAX_GAP:g} points from the same
book's spread (stale moneylines next to a moved spread). Every table above already uses the check.

{md(ev['check'])}

## Calibration of the combined price on underdogs

{md(ev['calibration'])}
"""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text)
