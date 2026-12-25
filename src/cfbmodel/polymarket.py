"""Polymarket US college football moneylines (public gateway API, no login).

League `cfb` on https://gateway.polymarket.us. Each game is an event with one moneyline market whose
slug reads `aec-cfb-<away>-<home>-<date>`; its two sides are the two teams (`long` is the YES side,
listed first, normally the away team). A market settles at 1 or 0 on the winner, overtime included,
so it never pushes. Prices are dollars per contract.

Price history (`/v1/price-history`) is book-derived: `longPrice` is the YES ask, `shortPrice` the NO
ask (one minus the YES bid). The last observation at or before kickoff is the price a taker could
have paid.

Taker fee per contract = theta * p * (1 - p). The app charges theta 0.11 below $10k of 30-day taker
volume (0.10, 0.09, 0.0695 above); the API charges 0.0695 and rebates 70% of it from Nov 21, 2026
(docs.polymarket.us/fees). Each market carries its app coefficient as `feeCoefficient`.
"""

from __future__ import annotations

import json
import time

import duckdb
import httpx
import pandas as pd

GATEWAY = "https://gateway.polymarket.us"
LEAGUE = "cfb"
WINNER = "football_team_full_game_winner"
APP_THETA = 0.11                  # app taker coefficient, tier 1
API_THETA = 0.0695 * (1 - 0.70)   # API taker coefficient net of the 70% API taker rebate


def fee(price: float, theta: float = APP_THETA) -> float:
    return theta * price * (1 - price)


def _get(client: httpx.Client, path: str, params: dict | None = None, tries: int = 6) -> dict:
    """GET with backoff: the 20 requests/second limit is per IP, and on a shared network other callers
    spend it too. Waits as long as Retry-After asks when it is sent, else 1, 2, 4, ... seconds."""
    for i in range(tries):
        r = client.get(f"{GATEWAY}{path}", params=params)
        if r.status_code in (429, 500, 502, 503, 504) and i < tries - 1:
            try:
                wait = float(r.headers.get("retry-after", ""))
            except ValueError:
                wait = 2.0 ** i
            time.sleep(min(max(wait, 1.0), 30.0))
            continue
        return r.raise_for_status().json()
    return {}


def _cached(fetcher, path: str, params: dict, fresh: bool) -> dict:
    """Through the immutable raw-snapshot cache (history), or straight from the API (fetcher None)."""
    if fetcher is None:
        return _get(httpx.Client(timeout=30), path, params)
    return json.loads(fetcher.get("polymarket", f"{GATEWAY}{path}", params=params, fresh=fresh, ext="json"))


def series_id(fetcher=None, fresh: bool = False) -> int:
    page = _cached(fetcher, f"/v2/leagues/{LEAGUE}/events", {"limit": 1}, fresh)
    return int(page["league"]["activeSeriesId"])


def list_events(fetcher=None, closed: bool = False, fresh: bool = False) -> list[dict]:
    sid, out, offset = series_id(fetcher, fresh), [], 0
    while True:
        page = _cached(fetcher, "/v1/events", {"seriesId": sid, "closed": str(closed).lower(),
                                               "limit": 100, "offset": offset}, fresh)
        evs = page.get("events", [])
        out += evs
        if len(evs) < 100:
            return out
        offset += 100


def _px(q) -> float | None:
    try:
        return float(q["value"]) if isinstance(q, dict) else float(q)
    except (TypeError, ValueError, KeyError):
        return None


def moneylines(events: list[dict]) -> pd.DataFrame:
    """One row per game moneyline market: who YES and NO are, kickoff, fee, live quote, settlement."""
    rows = []
    for e in events:
        for m in e.get("markets", []):
            if m.get("sportsMarketType") != WINNER or len(m.get("marketSides", [])) != 2:
                continue
            yes = next(s for s in m["marketSides"] if s.get("long"))
            no = next(s for s in m["marketSides"] if not s.get("long"))
            settle = None
            if m.get("status") == "MARKET_STATUS_RESOLVED":
                p = json.loads(m.get("outcomePrices") or "[]")
                settle = float(p[0]) if p and float(p[0]) in (0.0, 1.0) else None
            rows.append({
                "slug": m["slug"], "event": e.get("slug"),
                "kickoff": pd.Timestamp(m.get("gameStartTime") or e.get("startTime")),
                "yes_team": yes["team"]["name"], "no_team": no["team"]["name"],
                "yes_is_home": (yes["team"].get("ordering") == "home"),
                "theta": float(m.get("feeCoefficient") or APP_THETA),
                "yes_bid": _px(m.get("bestBidQuote")), "yes_ask": _px(m.get("bestAskQuote")),
                "status": m.get("status"), "yes_settle": settle})
    return pd.DataFrame(rows)


def price_at(slug: str, ts: pd.Timestamp, fetcher=None, window_hours: float = 6) -> dict | None:
    """Last book-derived quote at or before `ts`: YES ask, NO ask (1 - YES bid) and when."""
    end = int(pd.Timestamp(ts).timestamp())
    page = _cached(fetcher, "/v1/price-history", {"symbol": slug, "fidelity": 1,
                                                  "timestamp.startTimestamp": end - int(window_hours * 3600),
                                                  "timestamp.endTimestamp": end}, False)
    pts = [p for p in page.get("history", []) if p.get("timestamp", end + 1) <= end
           and p.get("longPrice") is not None and p.get("shortPrice") is not None]
    if not pts:
        return None
    p = max(pts, key=lambda p: p["timestamp"])
    return {"yes_ask": float(p["longPrice"]), "no_ask": float(p["shortPrice"]),
            "quoted_at": pd.Timestamp(p["timestamp"], unit="s", tz="UTC")}


def match_games(con: duckdb.DuckDBPyConnection, ml: pd.DataFrame, season: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Attach our game_id to each market by team ids and kickoff (within 36 hours). Returns
    (matched, unmatched); nothing is guessed, and every miss is listed with its reason."""
    from .kalshi import _resolver

    team_id = _resolver(con, "polymarket")
    games = con.execute("""SELECT game_id, start_date, home_id, away_id, home_team, away_team, home_points,
                                  away_points, neutral_site, season_type
                           FROM games WHERE season = ?""", [season]).df()
    games["start_date"] = pd.to_datetime(games.start_date, utc=True)
    by_pair: dict[frozenset, list] = {}
    for g in games.itertuples():
        by_pair.setdefault(frozenset((int(g.home_id), int(g.away_id))), []).append(g)
    out, miss = [], []
    for r in ml.itertuples():
        y, n = team_id(r.yes_team), team_id(r.no_team)
        if y is None or n is None:
            miss.append({"slug": r.slug, "reason": "team name", "yes_team": r.yes_team, "no_team": r.no_team,
                         "unresolved": ", ".join(t for t, i in ((r.yes_team, y), (r.no_team, n)) if i is None)})
            continue
        cands = [g for g in by_pair.get(frozenset((y, n)), [])
                 if abs((g.start_date - r.kickoff).total_seconds()) <= 36 * 3600]
        if len(cands) != 1:
            miss.append({"slug": r.slug, "reason": f"{len(cands)} games for this pair and date",
                         "yes_team": r.yes_team, "no_team": r.no_team, "unresolved": ""})
            continue
        g = cands[0]
        out.append({**r._asdict(), "game_id": int(g.game_id), "yes_is_home": y == int(g.home_id),
                    "home_team": g.home_team, "away_team": g.away_team, "neutral_site": bool(g.neutral_site),
                    "season_type": g.season_type, "home_points": g.home_points, "away_points": g.away_points})
    matched = pd.DataFrame(out).drop(columns=["Index"], errors="ignore")
    return matched, pd.DataFrame(miss, columns=["slug", "reason", "yes_team", "no_team", "unresolved"])


def top_of_book(slug: str, client: httpx.Client | None = None) -> dict:
    """Best YES ask and its size; best NO ask (1 - best YES bid) and the bid's size behind it."""
    md = _get(client or httpx.Client(timeout=30), f"/v1/markets/{slug}/book").get("marketData", {})
    bids, offers = md.get("bids") or [], md.get("offers") or []
    out = {"yes_ask": None, "yes_depth": None, "no_ask": None, "no_depth": None}
    if offers:
        out["yes_ask"], out["yes_depth"] = _px(offers[0]["px"]), float(offers[0]["qty"])
    if bids:
        out["no_ask"], out["no_depth"] = 1 - _px(bids[0]["px"]), float(bids[0]["qty"])
    return out


def price_open(con: duckdb.DuckDBPyConnection, season: int, now=None, events: list[dict] | None = None,
               books: dict | None = None) -> pd.DataFrame:
    """Both sides of every open Polymarket US moneyline on an upcoming game we can match, priced off
    the books' de-vigged consensus (the same anchor as Kalshi's winner contracts), in Kalshi's row
    layout so `kalshi.picks`, `bet_text` and `grade` apply unchanged. `books` (slug -> top_of_book)
    skips the order-book requests, for tests."""
    from .odds import consensus

    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC")).tz_convert("UTC")
    ml = moneylines(events if events is not None else list_events(closed=False))
    if ml.empty:
        return pd.DataFrame()
    ml = ml[ml.kickoff > now]
    matched, _ = match_games(con, ml, season)
    if matched.empty:
        return pd.DataFrame()
    book = consensus(con)
    client = httpx.Client(timeout=30)
    rows = []
    for r in matched.itertuples():
        if r.game_id not in book.index:
            continue
        q = (books or {}).get(r.slug)
        if q is None:
            time.sleep(0.5)        # well under the 20 requests/second public limit
            try:
                q = top_of_book(r.slug, client)
            except httpx.HTTPError:
                # the book could not be read: the listing's best prices, size unknown, so the quote is
                # kept and shown but never posted (a pick needs MIN_DEPTH contracts at the price)
                q = {"yes_ask": r.yes_ask, "yes_depth": None, "no_depth": None,
                     "no_ask": None if pd.isna(r.yes_bid) else round(1 - r.yes_bid, 4)}
        p_home = float(book.loc[r.game_id, "p_ml"])
        p_yes = p_home if r.yes_is_home else 1 - p_home
        for side, ask, depth, p in (("yes", q["yes_ask"], q["yes_depth"], p_yes),
                                    ("no", q["no_ask"], q["no_depth"], 1 - p_yes)):
            if ask is None or not 0 < ask < 1:
                continue
            f_app, f_api = fee(ask, r.theta), fee(ask, API_THETA)
            rows.append({
                "game_id": int(r.game_id), "kickoff": r.kickoff.tz_convert("UTC"),
                "game": f"{r.away_team} {'vs' if r.neutral_site else 'at'} {r.home_team}",
                "home_team": r.home_team, "away_team": r.away_team, "market": "winner", "family": "margin",
                "ticker": r.slug, "contract": r.yes_team, "side": side, "strike": 0.0, "team": r.yes_team,
                "team_is_home": bool(r.yes_is_home), "ask": ask, "depth": depth,
                "fee": round(f_app, 4), "cost": round(ask + f_app, 4), "model": round(p, 4),
                "edge": round(p - ask - f_app, 4), "ev": round(p / (ask + f_app) - 1, 4),
                "fee_api": round(f_api, 4), "ev_api": round(p / (ask + f_api) - 1, 4),
                "center": float("nan"), "anchor": f"moneyline ({book.loc[r.game_id, 'book']})", "dog_side": False})
    return pd.DataFrame(rows)


def post(con: duckdb.DuckDBPyConnection, cfg, season: int, path, now=None, priced: pd.DataFrame | None = None
         ) -> pd.DataFrame:
    """Append this pull's Polymarket US picks to `path` under the same rule and freezing as Kalshi's
    (`kalshi.picks` at the app fee: a game already picked is never re-picked or changed), then grade
    every row on final scores."""
    from pathlib import Path

    from .kalshi import COLS, bet_text, grade, picks

    path = Path(path)
    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC")).tz_convert("UTC")
    old = (pd.read_csv(path, keep_default_na=False, na_values=[""], float_precision="round_trip")
           if path.exists() else pd.DataFrame(columns=COLS))
    priced = price_open(con, season, now) if priced is None else priced
    new = picks(priced, cfg.min_ev) if len(priced) else priced
    if len(new) and len(old):
        new = new[~new.game_id.astype(int).isin(set(old.game_id.astype(int)))]
    if len(new):
        new = new.assign(season=season, bet=[bet_text(r) for r in new.itertuples()], posted_at=now.isoformat(),
                         status="posted")
    rows = pd.concat([old, new.reindex(columns=COLS)], ignore_index=True) if len(new) else old
    rows = grade(rows, con) if len(rows) else rows
    path.parent.mkdir(parents=True, exist_ok=True)
    rows.reindex(columns=COLS).to_csv(path, index=False)
    return rows


QUOTE_COLS = ["captured_at", "venue", "market_id", "game_id", "market", "contract", "side", "ask", "depth", "fee",
              "fair", "fair_source"]


def quote_rows(priced: pd.DataFrame, venue: str, now=None) -> pd.DataFrame:
    """`venue_quotes` rows for one venue's priced frame."""
    if priced is None or priced.empty:
        return pd.DataFrame(columns=QUOTE_COLS)
    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC")).tz_convert("UTC")
    return pd.DataFrame({"captured_at": now, "venue": venue, "market_id": priced.ticker.astype(str),
                         "game_id": priced.game_id.astype("Int64"), "market": priced.market,
                         "contract": priced.contract.astype(str), "side": priced.side, "ask": priced.ask,
                         "depth": priced.depth, "fee": priced.fee, "fair": priced.model,
                         "fair_source": priced.anchor.astype(str)})


def save_quotes(con: duckdb.DuckDBPyConnection, priced: pd.DataFrame, venue: str, now=None) -> int:
    """Keep every priced quote (`venue_quotes`): our own history of what could have been bought, when."""
    q = quote_rows(priced, venue, now)
    if q.empty:
        return 0
    con.register("_q", q)
    con.execute("INSERT INTO venue_quotes SELECT * FROM _q")
    con.unregister("_q")
    return len(q)


def shop(kalshi_priced: pd.DataFrame, pm_priced: pd.DataFrame) -> pd.DataFrame:
    """One row per team to win in each upcoming game: the books' fair price and what it costs on each
    venue (ask plus taker fee), cheapest first. Kalshi's winner contracts only; its spread and total
    rungs have no Polymarket US counterpart."""
    from .kalshi import bet_text

    parts = []
    k = kalshi_priced[kalshi_priced.market == "winner"] if len(kalshi_priced) else kalshi_priced
    for venue, d, cost_col, ev_col in (("kalshi", k, "cost", "ev"), ("polymarket", pm_priced, "cost", "ev"),
                                       ("polymarket_api", pm_priced, None, "ev_api")):
        if d is None or d.empty:
            continue
        cost = d[cost_col] if cost_col else d.ask + d.fee_api
        parts.append(pd.DataFrame({"game_id": d.game_id, "kickoff": d.kickoff, "game": d.game,
                                   "bet": [bet_text(r) for r in d.itertuples()], "venue": venue, "ask": d.ask,
                                   "cost": cost.round(4), "depth": d.depth, "fair": d.model, "ev": d[ev_col],
                                   "fair_from": d.anchor.astype(str).str.replace(r" \(.*$", "", regex=True)}))
    if not parts:
        return pd.DataFrame()
    allv = pd.concat(parts, ignore_index=True)
    wide = allv.pivot_table(index=["kickoff", "game_id", "game", "bet"], columns="venue", values="cost",
                            aggfunc="min").reset_index()
    fair = allv.groupby(["game_id", "bet"]).agg(fair=("fair", "first"), fair_from=("fair_from", "first")).reset_index()
    out = wide.merge(fair, on=["game_id", "bet"])
    venues = [c for c in ("kalshi", "polymarket", "polymarket_api") if c in out]
    out["best"] = out[[c for c in venues if c != "polymarket_api"]].idxmin(axis=1)
    out["best_cost"] = out[[c for c in venues if c != "polymarket_api"]].min(axis=1)
    out["best_ev"] = out.fair / out.best_cost - 1
    if "polymarket_api" in out:
        out["api_ev"] = out.fair / out.polymarket_api - 1
    return out.sort_values(["kickoff", "game_id", "best_ev"], ascending=[True, True, False]).reset_index(drop=True)


def write_venues_page(shopped: pd.DataFrame, path, now=None) -> None:
    from pathlib import Path

    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC")).tz_convert("UTC")
    path = Path(path)
    lines = ["# Shop the price: Kalshi vs Polymarket US\n",
             f"Pulled {now:%Y-%m-%d %H:%M} UTC. Each row is one team to win: the books' de-vigged consensus "
             "(fair) and what one contract costs on each venue, the ask plus the taker fee. Kalshi charges "
             "0.07 p(1-p); Polymarket US charges 0.11 p(1-p) in the app below $10k of monthly volume, and "
             "0.0695 p(1-p) less a 70% rebate through the API (the `polymarket_api` column, EV in `api_ev`). "
             "Best venue and its EV use the app fee. `fair_from`: the books' moneyline, or the model's margin "
             "distribution where no book posts a moneyline.\n",
             "Why it matters (`reports/gaps_2026-12-25.md`): on 1,418 games in 2026 Polymarket US's price five "
             "minutes before kickoff sat within 2 points of the books 84% of the time, and where the two "
             "differed by 2-5 points the books' side won about as often as the books said. The edge is small "
             "and the fee decides whether it survives, so the cheaper venue is worth checking every time.\n"]
    if shopped.empty:
        lines.append("No upcoming game is open on both venues.\n")
    else:
        d = shopped.copy()
        d["kickoff"] = pd.to_datetime(d.kickoff).dt.tz_convert("America/New_York").dt.strftime("%b %d %I:%M %p")
        for c in ("fair", "kalshi", "polymarket", "polymarket_api", "best_cost"):
            if c in d:
                d[c] = d[c].map(lambda x: "" if pd.isna(x) else f"{x * 100:.1f}¢")
        for c in ("best_ev", "api_ev"):
            if c in d:
                d[c] = d[c].map(lambda x: "" if pd.isna(x) else f"{x:+.1%}")
        cols = [c for c in ("kickoff", "game", "bet", "fair", "fair_from", "kalshi", "polymarket", "polymarket_api",
                            "best", "best_ev", "api_ev") if c in d]
        lines.append(d[cols].to_markdown(index=False) + "\n")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines))
