"""Closing prices (rule R004): where the venue priced our side in the minutes before kickoff.

A game-day run sees prices hours before most kickoffs, so a closing price taken from our own runs would be
stale. Kalshi publishes 1-minute candles for every market, so the close is read after the game has started,
from the venue itself: the last candle that ends at or before kickoff and no more than 10 minutes before it,
its YES bid and ask, and their midpoint for our side. Polymarket US has no public price history here, so its
close is our own saved quote, and only when one was taken in the 60 minutes before kickoff.

Closes are written once to `<season>/postseason/closes.csv` and never changed. A venue that cannot be read
leaves no row (it is asked again next run); a venue that answers with no candle in the window leaves a
"no close" row, which is final.

Closing-line value (CLV) = the close minus the ask the pick was posted at, in dollars per $1 contract.
The idea is adapted from aliu2298/edge-machine (credited in `docs/PROCESS.md`).
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from . import config

COLS = ["venue", "market_id", "side", "game_id", "kickoff", "close", "close_ask", "yes_bid", "yes_ask",
        "close_at", "lead_min", "source", "status", "fetched_at"]
KALSHI_WINDOW_S = 600
POLY_WINDOW_MIN = 60
FILES = {"kalshi.csv": "kalshi", "polymarket.csv": "polymarket", "sandbox.csv": "kalshi"}
KEY = ["venue", "market_id", "side"]


def _num(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if 0 <= v <= 1 else None


def kalshi_candle_close(payload: dict, kickoff_ts: int, window_s: int = KALSHI_WINDOW_S) -> dict | None:
    """The last 1-minute candle ending at or before kickoff and within the window: its YES bid and ask."""
    best = None
    for c in payload.get("candlesticks") or []:
        end = c.get("end_period_ts")
        if end is None or not (kickoff_ts - window_s <= end <= kickoff_ts):
            continue
        bid = _num((c.get("yes_bid") or {}).get("close_dollars"))
        ask = _num((c.get("yes_ask") or {}).get("close_dollars"))
        if best is None or end > best["end"]:
            best = {"end": int(end), "yes_bid": bid, "yes_ask": ask}
    return best


def side_close(yes_bid: float | None, yes_ask: float | None, side: str) -> tuple[float | None, float | None]:
    """(mid, ask) for our side: YES as quoted; NO is 1 minus the YES mid, and its ask is 1 minus the YES bid."""
    if yes_bid is None or yes_ask is None or yes_ask < yes_bid:
        return None, None
    mid = (yes_bid + yes_ask) / 2
    return (mid, yes_ask) if side == "yes" else (1 - mid, 1 - yes_bid)


def fetch_kalshi(ticker: str, kickoff: pd.Timestamp, client) -> dict:
    """A close row for one Kalshi market. Raises on a network or API error, so the market is asked again."""
    from .kalshi import BASE, get_json

    ko = int(pd.Timestamp(kickoff).timestamp())
    series = ticker.split("-")[0]
    payload = get_json(client, f"{BASE}/series/{series}/markets/{ticker}/candlesticks",
                       params={"start_ts": ko - 3600, "end_ts": ko + 60, "period_interval": 1})
    c = kalshi_candle_close(payload, ko)
    if c is None or c["yes_bid"] is None or c["yes_ask"] is None:
        return {"status": "no close", "source": "kalshi candlesticks"}
    return {"status": "ok", "source": "kalshi candlesticks", "yes_bid": c["yes_bid"], "yes_ask": c["yes_ask"],
            "close_at": pd.Timestamp(c["end"], unit="s", tz="UTC").isoformat(),
            "lead_min": round((ko - c["end"]) / 60, 1)}


def polymarket_close(con: duckdb.DuckDBPyConnection, market_id: str, side: str, kickoff: pd.Timestamp) -> dict:
    """Our own last Polymarket US quote for this market in the hour before kickoff, as a close."""
    ko = pd.Timestamp(kickoff).tz_convert("UTC")
    q = con.execute("""SELECT captured_at, side, ask FROM venue_quotes WHERE venue = 'polymarket' AND market_id = ?
                       AND captured_at < ? AND captured_at >= ?""",
                    [market_id, ko.to_pydatetime(), (ko - pd.Timedelta(minutes=POLY_WINDOW_MIN)).to_pydatetime()]).df()
    if q.empty:
        return {"status": "no close", "source": "own quote"}
    last = q[q.captured_at == q.captured_at.max()]
    asks = dict(zip(last.side, last.ask))
    if side not in asks or pd.isna(asks[side]):
        return {"status": "no close", "source": "own quote"}
    other = "no" if side == "yes" else "yes"
    ask = float(asks[side])
    mid = (ask + 1 - float(asks[other])) / 2 if other in asks and pd.notna(asks[other]) else ask
    at = pd.Timestamp(last.captured_at.iloc[0]).tz_convert("UTC")
    return {"status": "ok", "source": "own quote", "close": round(mid, 4), "close_ask": ask, "close_at": at.isoformat(),
            "lead_min": round((ko - at).total_seconds() / 60, 1)}


def read(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame(columns=COLS)
    return pd.read_csv(path, keep_default_na=False, na_values=[""], dtype={"market_id": str})


def picks_needing_close(post_dir: Path, have: pd.DataFrame, now: pd.Timestamp) -> pd.DataFrame:
    """Every posted or sandbox pick whose game started at least a minute ago and has no close row yet."""
    frames = []
    for name, venue in FILES.items():
        p = post_dir / name
        if not p.exists():
            continue
        df = pd.read_csv(p, keep_default_na=False, na_values=[""], dtype={"ticker": str})
        if df.empty:
            continue
        frames.append(pd.DataFrame({"venue": venue, "market_id": df.ticker.astype(str), "side": df.side,
                                    "game_id": df.game_id, "kickoff": pd.to_datetime(df.kickoff, utc=True)}))
    if not frames:
        return pd.DataFrame(columns=KEY + ["game_id", "kickoff"])
    need = pd.concat(frames, ignore_index=True).drop_duplicates(KEY)
    need = need[need.kickoff <= now - pd.Timedelta(minutes=1)]
    if len(have):
        done = set(zip(have.venue, have.market_id.astype(str), have.side))
        need = need[[k not in done for k in zip(need.venue, need.market_id, need.side)]]
    return need.reset_index(drop=True)


def update(con: duckdb.DuckDBPyConnection, season: int, root: Path | None = None, now=None, client=None,
           fetch=None) -> dict:
    """Add a close for every pick that has kicked off and has none. Returns {"added", "blocked", "path"}."""
    import httpx

    from .publish import POST_DIR

    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC")).tz_convert("UTC")
    post_dir = (root or config.ROOT) / str(season) / POST_DIR
    path = post_dir / "closes.csv"
    have = read(path)
    need = picks_needing_close(post_dir, have, now)
    if need.empty:
        return {"added": 0, "blocked": [], "path": path}
    client = client or httpx.Client(timeout=30)
    fetch = fetch or (lambda ticker, ko: fetch_kalshi(ticker, ko, client))
    rows, blocked = [], []
    for r in need.itertuples():
        try:
            c = fetch(r.market_id, r.kickoff) if r.venue == "kalshi" else polymarket_close(con, r.market_id, r.side,
                                                                                           r.kickoff)
        except Exception as e:  # noqa: BLE001 -- one unreadable market is asked again next run
            blocked.append(f"{r.venue} {r.market_id}: {type(e).__name__}")
            continue
        if c["status"] == "ok" and "close" not in c:
            c["close"], c["close_ask"] = (round(v, 4) if v is not None else None
                                          for v in side_close(c["yes_bid"], c["yes_ask"], r.side))
        rows.append({"venue": r.venue, "market_id": r.market_id, "side": r.side, "game_id": int(r.game_id),
                     "kickoff": r.kickoff.isoformat(), **c, "fetched_at": now.isoformat()})
    if rows:
        out = pd.concat([have, pd.DataFrame(rows).reindex(columns=COLS)], ignore_index=True) if len(have) else \
            pd.DataFrame(rows).reindex(columns=COLS)
        path.parent.mkdir(parents=True, exist_ok=True)
        out.reindex(columns=COLS).to_csv(path, index=False)
    return {"added": len(rows), "blocked": blocked, "path": path}


def with_clv(picks: pd.DataFrame, closes: pd.DataFrame, venue: str) -> pd.DataFrame:
    """The picks with their close, closing ask and CLV (close minus the ask paid; NaN with no close)."""
    out = picks.copy()
    if out.empty:
        return out.assign(close=pd.Series(dtype=float), close_ask=pd.Series(dtype=float),
                          clv=pd.Series(dtype=float), clv_ask=pd.Series(dtype=float))
    c = closes[(closes.venue == venue) & (closes.status == "ok")] if len(closes) else closes
    c = c[["market_id", "side", "close", "close_ask"]] if len(c) else pd.DataFrame(
        columns=["market_id", "side", "close", "close_ask"])
    m = out.assign(market_id=out.ticker.astype(str)).merge(c.assign(market_id=c.market_id.astype(str)),
                                                           on=["market_id", "side"], how="left")
    m.index = out.index
    out["close"] = pd.to_numeric(m.close, errors="coerce")
    out["close_ask"] = pd.to_numeric(m.close_ask, errors="coerce")
    out["clv"] = out.close - out.ask.astype(float)
    out["clv_ask"] = out.close_ask - out.ask.astype(float)
    return out
