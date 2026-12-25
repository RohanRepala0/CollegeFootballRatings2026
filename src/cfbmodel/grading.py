"""Grade the model's win chances the way a forecaster is graded.

Lessons 8 and 9 of WalrusQuant's sports-modeling-course: walk forward, score every game's home-win
chance with log loss and the Brier score, set the model next to simple baselines, and set both next
to the closing moneyline with the book's margin removed.

    p_model    the bet card's center (sources blended with the closing spread), through the margin
               distribution fit on earlier seasons
    p_spread   the closing spread alone, through the same distribution
    p_sources  the sources alone (no market)
    p_ml       the closing moneylines, de-vigged per book (multiplicative) and the median across books
    home_rate  home-win rate of earlier seasons at non-neutral sites; 0.5 at a neutral site
    coin       0.5

`combined` asks whether the model adds anything to the moneyline: a logistic fit of the result on
logit(p_ml) and logit(p_model), fit on earlier seasons only and scored on the next.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from . import config
from .backtest import BacktestConfig, distribution_frame, pick_distribution
from .distribution.base import SUPPORT
from .db import utcnow

EPS = 1e-3
FORECASTS = ["p_model", "p_spread", "p_sources", "p_ml", "home_rate", "coin"]


def implied(american: float) -> float:
    return 100 / (american + 100) if american > 0 else -american / (-american + 100)


def no_vig_home(ml_home: float, ml_away: float) -> float:
    h, a = implied(ml_home), implied(ml_away)
    return h / (h + a)


def market_win_probs(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Median de-vigged home-win price across books with both closing moneylines."""
    lines = con.execute("""SELECT game_id, provider, ml_home, ml_away FROM lines
                           WHERE snapshot = 'close' AND provider LIKE 'cfbd:%' AND ml_home IS NOT NULL
                           AND ml_away IS NOT NULL
                           QUALIFY row_number() OVER (PARTITION BY game_id, provider ORDER BY fetched_at DESC) = 1
                        """).df()
    if lines.empty:
        return pd.DataFrame(columns=["game_id", "p_ml", "n_books"])
    ok = (lines.ml_home.abs() >= 100) & (lines.ml_away.abs() >= 100)
    lines = lines[ok]
    lines["p"] = [no_vig_home(h, a) for h, a in zip(lines.ml_home, lines.ml_away)]
    return lines.groupby("game_id").agg(p_ml=("p", "median"), n_books=("p", "size")).reset_index()


def _home_win(pmf_rows: np.ndarray) -> np.ndarray:
    return pmf_rows[:, SUPPORT > 0].sum(axis=1)


def win_prob_frame(con: duckdb.DuckDBPyConnection, cfg: BacktestConfig, result=None) -> pd.DataFrame:
    """One row per tested game: the result and every forecast's home-win chance (walk-forward)."""
    from . import backtest as bt

    result = result or bt.run(con, cfg)
    df = result.frame.copy()
    if df.empty:
        return df
    dist_df = distribution_frame(con, cfg)
    parts = []
    for s, d in df.groupby("season"):
        dist = pick_distribution(dist_df, cfg, s)
        d = d.copy()
        for col, src in (("p_model", "M"), ("p_spread", "mkt_margin"), ("p_sources", "F")):
            centers = d[src].astype(float)
            p = np.full(len(d), np.nan)
            ok = centers.notna().values
            if ok.any():
                p[ok] = _home_win(dist.pmf_matrix(centers.values[ok]))
            d[col] = p
        prior = df[(df.season < s) & ~df.neutral_site.astype(bool)]
        rate = float((prior.home_margin > 0).mean()) if len(prior) else 0.5
        d["home_rate"] = np.where(d.neutral_site.astype(bool), 0.5, rate)
        parts.append(d)
    out = pd.concat(parts, ignore_index=True)
    out = out.merge(market_win_probs(con), on="game_id", how="left")
    out["coin"] = 0.5
    out["y"] = (out.home_margin > 0).astype(float)
    return out[out.home_margin != 0]


def log_loss(p: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def brier(p: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean((np.asarray(p, float) - y) ** 2))


def scores(df: pd.DataFrame, cols: list[str] = FORECASTS) -> pd.DataFrame:
    """Every forecast scored on the same games (those where all of them exist)."""
    common = df.dropna(subset=cols)
    rows = []
    for c in cols:
        rows.append({"forecast": c, "n": len(common), "log_loss": log_loss(common[c], common.y),
                     "brier": brier(common[c], common.y)})
    t = pd.DataFrame(rows)
    ref = t.set_index("forecast").log_loss.get("p_ml", np.nan)
    t["vs_moneyline"] = t.log_loss - ref
    return t


def paired_se(df: pd.DataFrame, a: str, b: str) -> tuple[float, float]:
    """Mean log-loss difference a - b per game and its standard error (same games)."""
    d = df.dropna(subset=[a, b])
    la = -(d.y * np.log(np.clip(d[a], EPS, 1 - EPS)) + (1 - d.y) * np.log(np.clip(1 - d[a], EPS, 1 - EPS)))
    lb = -(d.y * np.log(np.clip(d[b], EPS, 1 - EPS)) + (1 - d.y) * np.log(np.clip(1 - d[b], EPS, 1 - EPS)))
    diff = la - lb
    return float(diff.mean()), float(diff.std(ddof=1) / np.sqrt(len(diff))) if len(diff) > 1 else float("nan")


def calibration(df: pd.DataFrame, col: str, edges=(0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0)) -> pd.DataFrame:
    d = df.dropna(subset=[col])
    b = pd.cut(d[col], list(edges), include_lowest=True)
    return d.groupby(b, observed=True).agg(n=("y", "size"), predicted=(col, "mean"), observed=("y", "mean")).reset_index()


def _logit(p):
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    return np.log(p / (1 - p))


def combined(df: pd.DataFrame, a: str = "p_ml", b: str = "p_model") -> pd.DataFrame:
    """Walk-forward logistic stack of two forecasts; scored per season next to `a` alone."""
    from scipy.optimize import minimize

    d = df.dropna(subset=[a, b])
    rows = []
    for s in sorted(d.season.unique()):
        train, test = d[d.season < s], d[d.season == s]
        if len(train) < 200 or test.empty:
            continue
        X = np.column_stack([np.ones(len(train)), _logit(train[a]), _logit(train[b])])

        def nll(w):
            z = X @ w
            return float(np.sum(np.logaddexp(0, z) - train.y.values * z))

        w = minimize(nll, np.array([0.0, 1.0, 0.0]), method="BFGS").x
        Xt = np.column_stack([np.ones(len(test)), _logit(test[a]), _logit(test[b])])
        p = 1 / (1 + np.exp(-(Xt @ w)))
        rows.append({"season": s, "n": len(test), "w_const": w[0], f"w_{a}": w[1], f"w_{b}": w[2],
                     "ll_stack": log_loss(p, test.y.values), f"ll_{a}": log_loss(test[a], test.y.values)})
    return pd.DataFrame(rows)


def _md(df: pd.DataFrame) -> str:
    return df.to_markdown(index=False, floatfmt=".4f") + "\n"


def write_report(df: pd.DataFrame, path: Path | None = None) -> Path:
    path = path or config.REPORTS_DIR / f"grading_{utcnow():%Y-%m-%d}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    seasons = sorted(df.season.unique())
    parts = [f"# Win chances graded like a forecast ({utcnow():%Y-%m-%d})\n",
             f"Walk-forward over {seasons[0]}–{seasons[-1]}: every season scored by distributions, weights and "
             "alphas fit on earlier seasons only. Home-win chance per FBS game, ties excluded. Log loss: smaller is "
             "better; `vs_moneyline` is the gap to the de-vigged closing moneyline on the same games.\n",
             "## All seasons\n", _md(scores(df))]
    for s in seasons:
        parts += [f"### {s}\n", _md(scores(df[df.season == s]))]
    rows = []
    for a, b in (("p_model", "p_ml"), ("p_spread", "p_ml"), ("p_sources", "p_ml"), ("p_model", "p_spread")):
        m, se = paired_se(df, a, b)
        rows.append({"a": a, "b": b, "mean_ll_diff": m, "se": se, "z": m / se if se else np.nan})
    parts += ["## Paired differences (a minus b, per game)\n", _md(pd.DataFrame(rows)),
              "## Does the model add to the moneyline?\n",
              "Logistic stack fit on earlier seasons, scored on the next. A stack that does not beat the moneyline "
              "alone means the model's win chances carry nothing the closing price lacks.\n",
              _md(combined(df)),
              "## Calibration: model vs moneyline\n", _md(calibration(df, "p_model").assign(forecast="p_model")),
              _md(calibration(df, "p_ml").assign(forecast="p_ml"))]
    path.write_text("\n".join(parts))
    return path
