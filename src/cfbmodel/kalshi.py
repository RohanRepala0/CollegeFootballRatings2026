"""Kalshi college football contracts, priced by the model (public market data API, no login).

Series: KXNCAAFGAME ("Auburn" = Auburn wins), KXNCAAFSPREAD ("Auburn wins by over 7.5 points"),
KXNCAAFTOTAL ("Over 49.5 points"). Event titles read "<team> vs <team>". Every strike is a half
point and overtime counts, so a contract never pushes. NO on a contract wins exactly when YES loses
(NO on "Auburn" is Louisville to win; NO on "Over 54.5" is under 54.5).

Pricing. The margin center is the bet card's (latest consensus spread blended with the sources at
the production alpha); the total center is the latest consensus total blended with the sources at
the totals closing alpha; in non-playoff bowl games both are the market alone (rules R002 and R003:
the ratings showed no edge there). Both lean on the market, so an edge here mostly means Kalshi's price
differs from the sportsbook consensus as read through the model's distributions, whose tails were
checked out of sample to about one probability point. Cost = ask + Kalshi's taker fee,
0.07 * p * (1 - p) per contract (series fee_type quadratic_with_maker_fees).

Winner contracts are priced off the books' de-vigged moneyline instead (DraftKings, else the median
book): graded walk-forward 2022-2026 it is as accurate as the model overall, and closer for 3-10.5
point underdogs, whose chance the spread-to-win conversion overstates by about 1.5 points
(`cfbmodel.grading`). The model's margin distribution still prices spread and total rungs.

Margin contracts that pay when the market's underdog does better than expected need DOG_EDGE (3
points) instead: graded walk-forward, the margin distribution overstates 3-10.5 point underdogs by
about 1.5 points and the dog-side tails by up to a point.

A pick needs EV >= min_ev per $1 after the fee, an edge of at least MIN_EDGE in probability, and at
least MIN_DEPTH contracts offered at that price; at most one margin and one total pick per game.
"""

from __future__ import annotations

import re
import time
from copy import copy

import duckdb
import httpx
import numpy as np
import pandas as pd

from . import bowls, totals
from .backtest import BacktestConfig
from .blend import combine, fit_weights
from .distribution.base import SUPPORT

BASE = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = {"KXNCAAFGAME": "winner", "KXNCAAFSPREAD": "spread", "KXNCAAFTOTAL": "total"}
FAMILY = {"winner": "margin", "spread": "margin", "total": "total"}
TAKER, MAKER = 0.07, 0.0175
MIN_EDGE = 0.015
DOG_EDGE = 0.03     # underdog-side margin contracts: the distribution runs 1-1.5 points rich there
MIN_DEPTH = 50
MAX_DIST = 10.0     # rungs farther than this from the center are not priced (tails not checked)


def fee(price: float, rate: float = TAKER) -> float:
    """Per contract on a large order (Kalshi rounds each order's fee up to the cent)."""
    return rate * price * (1 - price)


def get_json(client: httpx.Client, url: str, params: dict | None = None, tries: int = 8) -> dict:
    """GET with backoff on 429: Kalshi meters reads in points per window (a nested events page costs
    100 of 600), and on a shared network other callers spend the same budget."""
    for i in range(tries):
        r = client.get(url, params=params)
        if r.status_code == 429 and i < tries - 1:
            wait = _f(r.headers.get("x-ratelimit-reset")) or 0
            time.sleep(max(wait, 1.0) + i * 2)
            continue
        return r.raise_for_status().json()
    return {}


def fetch_events(series: str, client: httpx.Client | None = None) -> list[dict]:
    client = client or httpx.Client(timeout=30)
    out, cursor = [], None
    while True:
        params = {"series_ticker": series, "status": "open", "with_nested_markets": "true", "limit": 200}
        if cursor:
            params["cursor"] = cursor
        page = get_json(client, f"{BASE}/events", params)
        out += page.get("events", [])
        cursor = page.get("cursor")
        if not cursor or not page.get("events"):
            return out


def _f(x) -> float | None:
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _resolver(con, source: str = "kalshi"):
    from .teams import TeamResolver

    res = TeamResolver.from_db(con)

    def team_id(name: str) -> int | None:
        before = dict(res.unmatched)
        for cand in dict.fromkeys((name, re.sub(r"\bSt\.$", "State", name))):    # 'Iowa St.'
            t = res.resolve(source, cand)
            if t is not None:
                res.unmatched.clear()
                res.unmatched.update(before)
                return t
        return None

    return team_id


def book_win_probs(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Home-win price from every book's closing moneyline with the margin removed, combined
    (`odds.consensus`: chosen on 2022-2025 and confirmed on 2026 over any single book)."""
    from .odds import consensus

    return consensus(con)


def contract_outcome(market: str, strike: float, team_is_home: bool | None, side: str,
                     home_points: int, away_points: int) -> str:
    if market == "total":
        yes = home_points + away_points > strike
    else:
        margin = home_points - away_points if team_is_home else away_points - home_points
        yes = margin > (0.0 if market == "winner" else strike)
    return "win" if yes == (side == "yes") else "loss"


def price_open_contracts(con: duckdb.DuckDBPyConnection, cfg: BacktestConfig, season: int,
                         events: dict[str, list[dict]] | None = None, now=None,
                         market_only: set[int] | None = None) -> pd.DataFrame:
    """Every open Kalshi winner/spread/total contract on an upcoming FBS postseason game, both sides.

    `market_only` overrides which games are priced from the market alone (default: the live rule's,
    `bowls.market_only_ids`); the sandbox's `blend_bowls` lane passes an empty set. Kalshi events that match
    no game are listed in the frame's `attrs["unmatched"]`, never dropped silently."""
    from .record import week_picks
    from .weekly import bet_card, load_production

    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC")).tz_convert("UTC")
    cp = copy(cfg)
    cp.include_postseason = True
    params, dist = load_production()
    c2 = copy(cp)
    c2.seasons = [s for s in cp.seasons if s < season]
    frame, sources = totals.totals_frame(con, c2)
    a_close = totals._alpha(combine(frame[sources], fit_weights(frame[sources], frame.total)),
                            frame.mkt_total.values, frame.total.values, c2).alpha
    dd = totals.distribution_frame(con, c2)
    dd = dd[dd.season < season]
    tdist = totals.make(totals.best_model(dd, c2.distribution_metric, min_train=max(1, dd.season.nunique() - 2))).fit(
        dd.center.values, dd.total.values)
    if market_only is None:
        market_only = bowls.market_only_ids(con, season, "postseason")
    wp = week_picks(con, cp, season, 1, "postseason", market_only=market_only)
    wp = wp.set_index("game_id") if len(wp) else wp
    card = bet_card(con, season, 1, params, dist, season_type="postseason", market_only=market_only)
    home = card[(card.side == "home") & (card.status == "upcoming")].set_index("game_id")
    games = con.execute("""SELECT game_id, home_id, away_id, home_team, away_team, neutral_site, start_date FROM games
                           WHERE season = ? AND season_type = 'postseason' AND home_division = 'fbs'
                           AND away_division = 'fbs'""", [season]).df().set_index("game_id")
    team_id = _resolver(con)
    ml = book_win_probs(con)
    events = events or {s: fetch_events(s) for s in SERIES}
    rows, unmatched = [], []
    for series, evs in events.items():
        market = SERIES[series]
        for e in evs:
            names = [x.strip() for x in re.sub(r":.*$", "", e.get("title", "")).split(" vs ")]
            ids = {team_id(n) for n in names}
            gid = next((g for g, r in games.iterrows() if {int(r.home_id), int(r.away_id)} == ids), None)
            if gid is None:
                unmatched.append({"series": series, "event": e.get("event_ticker", ""), "title": e.get("title", ""),
                                  "why": "no FBS postseason game with these two teams"})
                continue
            if gid not in home.index or pd.Timestamp(games.loc[gid, "start_date"]) <= now:
                continue
            g = games.loc[gid]
            M = float(home.loc[gid, "model_margin"])
            pmf = dist.pmf(M)
            T = None
            if len(wp) and gid in wp.index and pd.notna(wp.loc[gid, "current_total"]):
                now_total = float(wp.loc[gid, "current_total"])
                # non-playoff bowls: the market alone (rule R003); the spread center M already is (R002)
                T = now_total if gid in market_only else a_close * now_total + (1 - a_close) * float(wp.loc[gid, "F"])
            tpmf = tdist.pmf(T) if T is not None else None
            for mk in e.get("markets", []):
                sub = mk.get("yes_sub_title") or ""
                strike, team, is_home, anchor = None, None, None, "model"
                if market == "total":
                    strike = _f(mk.get("floor_strike"))
                    if tpmf is None or strike is None or abs(strike - T) > MAX_DIST:
                        continue
                    p_yes, center = float(tpmf[totals.T_SUPPORT > strike].sum()), T
                else:
                    team = re.sub(r" wins.*$", "", sub).strip()
                    t = team_id(team)
                    if t not in (int(g.home_id), int(g.away_id)):
                        continue
                    is_home = t == int(g.home_id)
                    strike = 0.0 if market == "winner" else _f(mk.get("floor_strike"))
                    # the tail check guards the margin distribution; a winner priced off the moneyline
                    # does not use it, so a big favorite's winner contract is still priced
                    from_ml = market == "winner" and gid in ml.index
                    if strike is None or (not from_ml and abs(strike - (M if is_home else -M)) > MAX_DIST):
                        continue
                    p_yes, center = float(pmf[(SUPPORT if is_home else -SUPPORT) > strike].sum()), M
                    anchor = "model"
                    if market == "winner" and gid in ml.index:
                        # winner contracts are priced off the books' de-vigged moneyline: graded walk-forward,
                        # it is as accurate as the model overall and better calibrated for 3-10.5 point
                        # underdogs, where the spread-to-win conversion runs about 1.5 points rich
                        p_home = float(ml.loc[gid, "p_ml"])
                        p_yes, anchor = (p_home if is_home else 1 - p_home), f"moneyline ({ml.loc[gid, 'book']})"
                # buying NO costs 1 - YES bid, with the YES bid's size behind it
                quotes = (("yes", _f(mk.get("yes_ask_dollars")), _f(mk.get("yes_ask_size_fp")), p_yes),
                          ("no", _f(mk.get("no_ask_dollars")), _f(mk.get("yes_bid_size_fp")), 1 - p_yes))
                for side, ask, size, p in quotes:
                    if ask is None or not 0 < ask < 1:
                        continue
                    cost = ask + fee(ask)
                    rows.append({
                        "game_id": int(gid), "kickoff": pd.Timestamp(g.start_date).tz_convert("UTC"),
                        "game": f"{g.away_team} {'vs' if g.neutral_site else 'at'} {g.home_team}",
                        "home_team": g.home_team, "away_team": g.away_team,
                        "market": market, "family": FAMILY[market], "ticker": mk.get("ticker"),
                        "contract": sub, "side": side, "strike": strike, "team": team, "team_is_home": is_home,
                        "ask": ask, "depth": size, "fee": round(fee(ask), 4), "cost": round(cost, 4),
                        "model": round(p, 4), "edge": round(p - cost, 4), "ev": round(p / cost - 1, 4),
                        "center": round(center, 2), "anchor": anchor,
                        # the bet pays when the market's underdog does better than expected
                        "dog_side": bool(market != "total" and anchor == "model"
                                         and ((M if is_home else -M) < 0) == (side == "yes"))})
    out = pd.DataFrame(rows)
    out.attrs["unmatched"] = unmatched
    return out


def picks(priced: pd.DataFrame, min_ev: float = 0.02, min_edge: float = MIN_EDGE,
          min_depth: float = MIN_DEPTH) -> pd.DataFrame:
    if priced.empty:
        return priced
    need = np.where(priced.get("dog_side", pd.Series(False, index=priced.index)).fillna(False).astype(bool),
                    max(min_edge, DOG_EDGE), min_edge)
    ok = priced[(priced.ev >= min_ev) & (priced.edge >= need) & (priced.depth.fillna(0) >= min_depth)]
    return (ok.sort_values("ev", ascending=False).groupby(["game_id", "family"]).head(1)
              .sort_values(["kickoff", "game_id"]).reset_index(drop=True))


def bet_text(r) -> str:
    """'Louisville to win', 'Over 42.5', 'Wake Forest -2.5' from a Kalshi contract and side."""
    if r.market == "total":
        return f"{'Over' if r.side == 'yes' else 'Under'} {r.strike:g}"
    team, opp = (r.home_team, r.away_team) if bool(r.team_is_home) else (r.away_team, r.home_team)
    if r.market == "winner":
        return f"{team if r.side == 'yes' else opp} to win"
    return f"{team} -{r.strike:g}" if r.side == "yes" else f"{opp} +{r.strike:g}"


COLS = ["season", "game_id", "kickoff", "game", "home_team", "away_team", "market", "ticker", "contract", "side",
        "strike", "team_is_home", "bet", "ask", "depth", "fee", "cost", "model", "edge", "ev", "center", "posted_at",
        "status", "final", "result", "units", "anchor"]


def grade(df: pd.DataFrame, con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """1 unit risked per contract pick: a win pays (1 - cost) / cost units, a loss costs 1."""
    if df.empty:
        return df
    if "anchor" not in df:
        df = df.assign(anchor="model")      # rows posted before winner contracts were priced off the moneyline
    scores = con.execute(f"""SELECT game_id, home_points, away_points FROM games
                             WHERE game_id IN ({','.join(str(int(g)) for g in df.game_id)})""").df().set_index("game_id")
    out = df.copy()
    finals, results, units = [], [], []
    for r in out.itertuples():
        s = scores.loc[r.game_id] if r.game_id in scores.index else None
        if s is None or pd.isna(s.home_points):
            finals.append(""); results.append(""); units.append(np.nan)
            continue
        home = None if pd.isna(r.team_is_home) else str(r.team_is_home).lower() in ("true", "1")
        res = contract_outcome(r.market, float(r.strike), home, r.side, int(s.home_points), int(s.away_points))
        finals.append(f"{r.away_team} {int(s.away_points)}, {r.home_team} {int(s.home_points)}")
        results.append(res)
        units.append((1 - r.cost) / r.cost if res == "win" else -1.0)
    out["final"], out["result"], out["units"] = finals, results, units
    return out


def post(con: duckdb.DuckDBPyConnection, cfg: BacktestConfig, season: int, path, now=None,
         events: dict | None = None, priced: pd.DataFrame | None = None) -> pd.DataFrame:
    """Append this pull's picks to `path` (frozen rows: a game/market already picked is never re-picked
    or changed), then grade every row. Returns the file's rows."""
    from pathlib import Path

    path = Path(path)
    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC")).tz_convert("UTC")
    old = (pd.read_csv(path, keep_default_na=False, na_values=[""], float_precision="round_trip")
           if path.exists() else pd.DataFrame(columns=COLS))
    if len(old) and "anchor" not in old:
        old["anchor"] = "model"          # rows posted before winner contracts were priced off the moneyline
    if priced is None:
        priced = price_open_contracts(con, cfg, season, events=events, now=now)
    new = picks(priced, cfg.min_ev)
    if len(new) and len(old):
        seen = set(zip(old.game_id.astype(int), old.market.map(FAMILY)))
        new = new[[(int(g), f) not in seen for g, f in zip(new.game_id, new.family)]]
    if len(new):
        new = new.assign(season=season, bet=[bet_text(r) for r in new.itertuples()], posted_at=now.isoformat(),
                         status="posted")
    rows = pd.concat([old, new.reindex(columns=COLS)], ignore_index=True) if len(new) else old
    rows = grade(rows, con) if len(rows) else rows
    path.parent.mkdir(parents=True, exist_ok=True)
    rows.reindex(columns=COLS).to_csv(path, index=False)
    return rows
