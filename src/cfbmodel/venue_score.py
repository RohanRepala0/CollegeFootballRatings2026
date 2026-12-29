"""R005: where the model and Kalshi disagree by 3 points or more, is the model closer to the result?

Every game-day run saves each Kalshi quote with the model's fair probability (`data/quotes/`). This module
takes, per market, the last capture before kickoff with both asks quoted and a spread of 10 cents or less,
Kalshi's YES midpoint and the model's YES probability, and scores both against Kalshi's own settlement.

Until the read (once, after the 2026 title game) only counts are shown: how many markets and games qualify
and how many have settled. `read()` computes the deciding measure and refuses to run while any FBS
postseason game is unplayed or before the read date the rule names. The rule is `rules/R005_model_vs_venue.md`;
the idea of scoring a source against the venue's midpoint only where they differ is adapted from
aliu2298/edge-machine (credited in `docs/PROCESS.md`).
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from . import config

DISAGREE = 0.03
MAX_SPREAD = 1.10            # YES ask + NO ask
CLIP = (0.01, 0.99)
MIN_GAMES = 30
READ_AFTER = pd.Timestamp("2027-01-20T12:00Z")   # the day after the 2026 season's title game
SERIES = ("KXNCAAFGAME", "KXNCAAFSPREAD", "KXNCAAFTOTAL")
CACHE = config.ROOT / "data" / "settlements" / "kalshi_2026.csv"


def load_quotes(root: Path | None = None, season: int = 2026) -> pd.DataFrame:
    files = sorted(((root or config.ROOT) / "data" / "quotes" / str(season)).glob("*.csv.gz"))
    frames = [pd.read_csv(f, dtype={"market_id": str}) for f in files]
    q = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if len(q):
        q = q[q.venue == "kalshi"].copy()
        q["captured_at"] = pd.to_datetime(q.captured_at, utc=True, format="mixed")
    return q


def eligible(quotes: pd.DataFrame, kickoffs: pd.Series) -> pd.DataFrame:
    """One row per market: its last pre-kickoff capture with both asks and a spread of 10 cents or less."""
    if quotes.empty:
        return pd.DataFrame(columns=["market_id", "game_id", "market", "captured_at", "kalshi_p", "model_p", "gap"])
    q = quotes.copy()
    q["kickoff"] = q.game_id.map(kickoffs)
    q = q[q.kickoff.notna() & (q.captured_at < q.kickoff)]
    y = q[q.side == "yes"].set_index(["market_id", "captured_at"])
    n = q[q.side == "no"].set_index(["market_id", "captured_at"])
    both = y.join(n[["ask"]].rename(columns={"ask": "no_ask"}), how="inner")
    both = both[both.ask.notna() & both.no_ask.notna() & (both.ask + both.no_ask <= MAX_SPREAD + 1e-9)]
    both = both.reset_index().sort_values("captured_at").groupby("market_id").tail(1)
    out = pd.DataFrame({"market_id": both.market_id, "game_id": both.game_id.astype(int), "market": both.market,
                        "captured_at": both.captured_at, "kalshi_p": (both.ask + 1 - both.no_ask) / 2,
                        "model_p": both.fair})
    out["gap"] = out.model_p - out.kalshi_p
    return out.reset_index(drop=True)


def fetch_settled(client=None) -> pd.DataFrame:
    """Every settled market in the three college football series: ticker and result (yes/no)."""
    import httpx

    from .kalshi import BASE, get_json

    client = client or httpx.Client(timeout=30)
    rows = []
    for s in SERIES:
        cursor = None
        while True:
            params = {"series_ticker": s, "status": "settled", "limit": 1000, **({"cursor": cursor} if cursor else {})}
            j = get_json(client, f"{BASE}/markets", params=params)
            rows += [{"market_id": m["ticker"], "result": (m.get("result") or "").lower()} for m in j.get("markets", [])
                     if (m.get("result") or "").lower() in ("yes", "no")]
            cursor = j.get("cursor")
            if not cursor or not j.get("markets"):
                break
    return pd.DataFrame(rows, columns=["market_id", "result"]).drop_duplicates("market_id")


def settlements(path: Path = CACHE, client=None, refresh: bool = True, keep: set[str] | None = None) -> pd.DataFrame:
    """Cached Kalshi settlements of the markets in `keep` (those we saved a quote for); a refresh adds newly
    settled markets and never changes a stored one."""
    have = pd.read_csv(path, dtype=str) if path.exists() else pd.DataFrame(columns=["market_id", "result"])
    if refresh:
        new = fetch_settled(client)
        new = new[~new.market_id.isin(have.market_id) & (new.market_id.isin(keep) if keep is not None else True)]
        have = pd.concat([have, new], ignore_index=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        have.sort_values("market_id").to_csv(path, index=False)
    return have


def counts(el: pd.DataFrame, settled: pd.DataFrame) -> dict:
    """What can be said before the read: sizes only, no outcome."""
    d = el[el.gap.abs() >= DISAGREE]
    s = d[d.market_id.isin(settled.market_id)]
    return {"markets": len(el), "games": el.game_id.nunique(), "disagree_markets": len(d),
            "disagree_games": d.game_id.nunique(), "settled_markets": len(s), "settled_games": s.game_id.nunique(),
            "verdict": "TOO FEW" if s.game_id.nunique() < MIN_GAMES else "not read until after the title game"}


def _ll(p, y):
    p = np.clip(p, *CLIP)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def _game_mean(df: pd.DataFrame, a: str, b: str, kind: str) -> dict:
    f = _ll if kind == "log" else (lambda p, y: (p - y) ** 2)
    diff = f(df[a].to_numpy(), df.y.to_numpy()) - f(df[b].to_numpy(), df.y.to_numpy())
    g = pd.Series(diff, index=df.game_id.to_numpy()).groupby(level=0).mean()
    n = len(g)
    se = g.std(ddof=1) / np.sqrt(n) if n > 1 else np.nan
    from scipy import stats

    t = stats.t.ppf(0.975, n - 1) if n > 1 else np.nan
    return {"games": n, "contracts": len(df), "mean": float(g.mean()) if n else np.nan,
            "lo": float(g.mean() - t * se) if n > 1 else np.nan, "hi": float(g.mean() + t * se) if n > 1 else np.nan}


def verdict(m: dict) -> str:
    if m["games"] < MIN_GAMES:
        return "TOO FEW"
    return "SUPPORTED (the model closer)" if m["hi"] < 0 else "REJECTED (Kalshi closer)" if m["lo"] > 0 else "NO EDGE SHOWN"


def score(el: pd.DataFrame, settled: pd.DataFrame, seed: int = 20261229) -> dict:
    """The deciding measure and everything beside it. Only `read()` should call this on the real record."""
    df = el.merge(settled, on="market_id")
    df["y"] = (df.result == "yes").astype(float)
    d = df[df.gap.abs() >= DISAGREE]
    rng = np.random.default_rng(seed)
    shuf = d.copy()
    shuf["model_p"] = shuf.groupby("market").model_p.transform(lambda s: rng.permutation(s.to_numpy()))
    out = {"deciding": _game_mean(d, "model_p", "kalshi_p", "log"),
           "brier": _game_mean(d, "model_p", "kalshi_p", "brier"),
           "every_contract": _game_mean(df, "model_p", "kalshi_p", "log"),
           "by_market": {m: _game_mean(x, "model_p", "kalshi_p", "log") for m, x in d.groupby("market")},
           "shuffled_control": _game_mean(shuf, "model_p", "kalshi_p", "log")}
    out["verdict"] = verdict(out["deciding"])
    bands = pd.cut(d.model_p, [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0], include_lowest=True)
    out["calibration"] = (d.groupby(bands, observed=True)
                          .agg(contracts=("y", "size"), model=("model_p", "mean"), kalshi=("kalshi_p", "mean"),
                               happened=("y", "mean")).reset_index().rename(columns={"model_p": "band"}))
    return out


def read(con: duckdb.DuckDBPyConnection, season: int, now=None, settled: pd.DataFrame | None = None,
         quotes: pd.DataFrame | None = None) -> dict:
    """The one read. Refused while any FBS postseason game is unplayed, or before the date the rule names."""
    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC")).tz_convert("UTC")
    left = con.execute("""SELECT count(*) FROM games WHERE season = ? AND season_type = 'postseason'
                          AND home_division = 'fbs' AND away_division = 'fbs' AND home_points IS NULL""",
                       [season]).fetchone()[0]
    if left or now < READ_AFTER:
        raise RuntimeError(f"R005 is read once, after the title game: {left} FBS postseason games unplayed, "
                           f"read date {READ_AFTER:%Y-%m-%d}")
    el = eligible(load_quotes(season=season) if quotes is None else quotes, kickoffs(con, season))
    return score(el, settlements() if settled is None else settled)


def kickoffs(con: duckdb.DuckDBPyConnection, season: int) -> pd.Series:
    g = con.execute("SELECT game_id, start_date FROM games WHERE season = ? AND season_type = 'postseason'",
                    [season]).df()
    return pd.Series(pd.to_datetime(g.start_date, utc=True).to_numpy(), index=g.game_id.astype(int))
