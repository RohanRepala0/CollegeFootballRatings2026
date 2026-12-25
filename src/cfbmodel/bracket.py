"""College Football Playoff bracket: fair odds for every round, every title matchup and the title.

Lesson 7 of WalrusQuant's sports-modeling-course (simulate the schedule from game chances), built
from the pieces this repo already validated:

* Games with a line (the quarterfinals) use the books' de-vigged moneyline: graded walk-forward
  2022-2026 it ties our model and is better calibrated for mid-range underdogs (`grading`).
* Games without a line yet (semifinals, final) get a neutral-site line from **market ratings**:
  one number per team fit to every closing spread of the season, recent games weighted more
  (`market_ratings`), blended with SP+ at the production alpha like any other game. Their error is
  measured, not assumed: refit week by week, they predict the next week's closing spreads with
  `line_rmse` points of error (`rating_error`).
* A line becomes a win chance through a curve fit to the books' de-vigged moneylines against their
  own spreads (`win_curve`), so the conversion matches how the market prices underdogs.
* The simulation draws every team's rating error once per bracket (so a team that is better than its
  rating stays better in every round), then plays each game from its win chance.

Fair American odds are the odds at which a bet on that outcome breaks even, with no margin.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import duckdb
import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix, vstack
from scipy.sparse.linalg import lsqr

from . import odds



@dataclass
class Bracket:
    """Quarterfinals in bracket order; semifinal i is the winner of quarterfinal 2i vs 2i+1."""
    quarterfinals: list[tuple[str, str]]           # (team, team) as CFBD names
    labels: list[str] = field(default_factory=list)  # e.g. 'Peach Bowl'
    semifinal_labels: list[str] = field(default_factory=list)
    seeds: dict[str, int] = field(default_factory=dict)


# 2026-27: Orange = Rose winner vs Peach winner; Sugar = Cotton winner vs Fiesta winner (no reseeding)
CFP_2026 = Bracket(
    quarterfinals=[("Georgia", "BYU"), ("Wake Forest", "Texas"), ("Notre Dame", "Iowa"), ("Utah", "Miami")],
    labels=["Peach Bowl", "Rose Bowl", "Cotton Bowl", "Fiesta Bowl"],
    semifinal_labels=["Orange Bowl (Jan 14)", "Sugar Bowl (Jan 15)"],
    seeds={"Georgia": 1, "Utah": 2, "Notre Dame": 3, "Wake Forest": 4, "Texas": 5, "Miami": 7, "BYU": 8, "Iowa": 11},
)


def _consensus_spreads(con, season: int) -> pd.DataFrame:
    """Median closing spread across CFBD books per game of `season` (played and upcoming)."""
    return con.execute("""
        WITH l AS (SELECT * FROM lines WHERE snapshot = 'close' AND provider LIKE 'cfbd:%' AND home_spread IS NOT NULL
                   QUALIFY row_number() OVER (PARTITION BY game_id, provider ORDER BY fetched_at DESC) = 1)
        SELECT g.game_id, g.season, g.week, g.season_type, g.start_date, g.home_id, g.away_id, g.neutral_site,
               g.home_team, g.away_team, g.home_points, g.away_points, median(-l.home_spread) AS mkt_margin
        FROM games g JOIN l USING (game_id) WHERE g.season = ?
          AND g.home_division = 'fbs' AND g.away_division = 'fbs'
        GROUP BY ALL""", [season]).df()


def market_ratings(spreads: pd.DataFrame, as_of=None, half_life_days: float = 30.0,
                   ridge: float = 1e-6) -> tuple[dict[int, float], float]:
    """Team ratings r and home edge h with mkt_margin = r_home - r_away + h (non-neutral), weighted
    least squares on closing spreads dated before `as_of`, recent games weighted more; the ratings sum
    to zero. A ridge pull toward zero biases favorites down (it raised the week-ahead bias to +1.7
    points in 2026), so it is off by default. Settings chosen on `rating_error` over Weeks 6-14."""
    d = spreads.copy()
    d["start_date"] = pd.to_datetime(d.start_date, utc=True)
    if as_of is not None:
        d = d[d.start_date < pd.Timestamp(as_of)]
    if d.empty:
        return {}, 0.0
    ref = d.start_date.max()
    w = np.exp(-np.log(2) * (ref - d.start_date).dt.total_seconds().values / 86400 / half_life_days)
    teams = sorted(set(d.home_id) | set(d.away_id))
    ix = {t: i for i, t in enumerate(teams)}
    n = len(teams)
    sw = np.sqrt(w)
    r = np.arange(len(d))
    rows = np.concatenate([r, r, r])
    cols = np.concatenate([[ix[t] for t in d.home_id], [ix[t] for t in d.away_id], np.full(len(d), n)])
    vals = np.concatenate([sw, -sw, sw * (~d.neutral_site.astype(bool)).values])
    A = coo_matrix((vals, (rows, cols)), shape=(len(d), n + 1))
    y = list(sw * d.mkt_margin.values)
    R = coo_matrix(([np.sqrt(ridge)] * n, (range(n), range(n))), shape=(n, n + 1))
    Z = coo_matrix(([10.0] * n, ([0] * n, range(n))), shape=(1, n + 1))
    A = vstack([A, R, Z]).tocsr()
    y += [0.0] * n + [0.0]
    sol = lsqr(A, np.array(y), atol=1e-10, btol=1e-10, iter_lim=50000)[0]
    return {t: float(sol[ix[t]]) for t in teams}, float(sol[n])


def rating_error(spreads: pd.DataFrame, weeks: list[int], **kw) -> dict:
    """Refit before each week and predict that week's closing spreads (FBS-vs-FBS games whose teams
    both have a rating): how far a rating-built line lands from the line the market then posts."""
    errs = []
    for wk in weeks:
        wkg = spreads[(spreads.week == wk) & (spreads.season_type == "regular")]
        if wkg.empty:
            continue
        r, h = market_ratings(spreads, as_of=pd.to_datetime(wkg.start_date, utc=True).min(), **kw)
        for g in wkg.itertuples():
            if g.home_id in r and g.away_id in r:
                pred = r[g.home_id] - r[g.away_id] + (0.0 if g.neutral_site else h)
                errs.append(pred - g.mkt_margin)
    e = np.array(errs)
    return {"n": len(e), "line_rmse": float(np.sqrt(np.mean(e ** 2))) if len(e) else float("nan"),
            "bias": float(e.mean()) if len(e) else float("nan")}


def win_curve(con: duckdb.DuckDBPyConnection, seasons: list[int]) -> float:
    """Slope k of logit(p) = k * line, fit to the books' de-vigged moneylines against the same game's
    consensus spread (the market's own spread-to-win conversion)."""
    from .grading import market_win_probs

    rows = []
    for s in seasons:
        rows.append(_consensus_spreads(con, s))
    d = pd.concat(rows).merge(market_win_probs(con), on="game_id")
    d = d[d.p_ml.between(0.02, 0.98)]
    x, z = d.mkt_margin.values, np.log(d.p_ml / (1 - d.p_ml)).values
    return float((x @ z) / (x @ x))


def p_from_line(line, k: float):
    return 1 / (1 + np.exp(-k * np.asarray(line, float)))


@dataclass
class TeamModel:
    name: str
    team_id: int
    market: float           # market rating (after anchoring to its quarterfinal line)
    sp: float | None        # SP+ rating
    anchor_gap: float = 0.0  # how far the quarterfinal line moved this team from its season rating


def neutral_line(a: TeamModel, b: TeamModel, alpha: float) -> float:
    """Expected neutral-site margin of a over b: market ratings blended with SP+ at alpha."""
    mkt = a.market - b.market
    if a.sp is None or b.sp is None:
        return mkt
    return alpha * mkt + (1 - alpha) * (a.sp - b.sp)


def simulate(bracket: Bracket, teams: dict[str, TeamModel], qf_probs: list[float], k: float, alpha: float,
             line_rmse: float, n: int = 200_000, seed: int = 7) -> dict:
    """Monte Carlo of the bracket. `qf_probs[i]` is the chance the first team of quarterfinal i wins."""
    rng = np.random.default_rng(seed)
    names = sorted(teams)
    idx = {t: i for i, t in enumerate(names)}
    # one rating error per team per bracket; a matchup line then errs by line_rmse
    noise = rng.normal(0, line_rmse / np.sqrt(2), size=(n, len(names)))

    def play(a: np.ndarray, b: np.ndarray) -> np.ndarray:
        """Winners of games between team-index arrays a and b (neutral site, no line yet)."""
        base = np.array([[neutral_line(teams[names[i]], teams[names[j]], alpha) for j in range(len(names))]
                         for i in range(len(names))])
        line = base[a, b] + noise[np.arange(n), a] - noise[np.arange(n), b]
        return np.where(rng.random(n) < p_from_line(line, k), a, b)

    qf_w = []
    for (t1, t2), p in zip(bracket.quarterfinals, qf_probs):
        a, b = np.full(n, idx[t1]), np.full(n, idx[t2])
        qf_w.append(np.where(rng.random(n) < p, a, b))
    sf_w = [play(qf_w[0], qf_w[1]), play(qf_w[2], qf_w[3])]
    champ = play(sf_w[0], sf_w[1])
    won_by = pd.DataFrame({"a": sf_w[0], "b": sf_w[1], "c": champ}).value_counts() / n
    out = {"names": names, "n": n}
    out["semis"] = {t: float(np.mean(np.concatenate([qf_w[i] == idx[t] for i in range(4)]).reshape(4, n).any(0)))
                    for t in names}
    out["final"] = {t: float(np.mean((sf_w[0] == idx[t]) | (sf_w[1] == idx[t]))) for t in names}
    out["title"] = {t: float(np.mean(champ == idx[t])) for t in names}
    pairs = pd.Series(list(zip(sf_w[0], sf_w[1]))).value_counts() / n
    out["matchups"] = {(names[a], names[b]): float(v) for (a, b), v in pairs.items()}
    # (top-half team, bottom-half team, champion) -> probability: who wins each possible title game
    out["final_results"] = {(names[a], names[b], names[c]): float(v) for (a, b, c), v in won_by.items()}
    return out


KALSHI_FUTURES = {"title": ("KXNCAAF-27", 0.07), "final": ("KXNCAAFFINALIST-27", 0.07),
                  "semis": ("KXNCAAFSF-27", 0.07), "matchup": ("KXNCAAFMATCHUP-27NC", 0.07)}
KALSHI_NAMES = {"Miami (FL)": "Miami"}


def kalshi_futures(client=None) -> pd.DataFrame:
    """Open Kalshi quotes for the title, finalist, semifinalist and exact-matchup markets."""
    import httpx

    client = client or httpx.Client(timeout=30)
    rows = []
    for market, (event, rate) in KALSHI_FUTURES.items():
        from .kalshi import get_json

        e = get_json(client, f"https://api.elections.kalshi.com/trade-api/v2/events/{event}",
                     {"with_nested_markets": "true"})
        for m in (e.get("event", {}).get("markets") or e.get("markets") or []):
            sub = m.get("yes_sub_title") or ""
            key = tuple(KALSHI_NAMES.get(x.strip(), x.strip()) for x in sub.split(" vs ")) if market == "matchup" \
                else KALSHI_NAMES.get(sub, sub)
            rows.append({"market": market, "key": key, "ticker": m.get("ticker"),
                         "yes_bid": float(m.get("yes_bid_dollars") or 0), "yes_ask": float(m.get("yes_ask_dollars") or 1),
                         "bid_size": float(m.get("yes_bid_size_fp") or 0), "ask_size": float(m.get("yes_ask_size_fp") or 0),
                         "fee_rate": rate})
    return pd.DataFrame(rows)


def kalshi_games(bracket: Bracket, client=None) -> dict[int, dict]:
    """Kalshi's game-winner quote for the first team of each quarterfinal, by bracket position."""
    from .kalshi import fetch_events

    out = {}
    for e in fetch_events("KXNCAAFGAME", client):
        ms = {KALSHI_NAMES.get(m.get("yes_sub_title"), m.get("yes_sub_title")): m for m in e.get("markets", [])}
        for i, (t1, t2) in enumerate(bracket.quarterfinals):
            if t1 in ms and t2 in ms:
                m = ms[t1]
                out[i] = {"yes_bid": float(m.get("yes_bid_dollars") or 0), "yes_ask": float(m.get("yes_ask_dollars") or 1),
                          "ticker": m.get("ticker")}
    return out


def compare(sim: dict, quotes: pd.DataFrame, min_ev: float = 0.02, min_edge: float = 0.015,
            min_depth: float = 50.0) -> pd.DataFrame:
    """Every quoted Kalshi futures contract next to the simulated probability; the better side of each."""
    rows = []
    for q in quotes.itertuples():
        if q.market == "matchup":
            a, b = q.key if len(q.key) == 2 else (None, None)
            p = sim["matchups"].get((a, b), sim["matchups"].get((b, a)))
        else:
            p = sim[q.market].get(q.key)
        if p is None or not (q.yes_bid > 0 or q.yes_ask < 1):
            continue
        for side, price, prob, depth in (("yes", q.yes_ask, p, q.ask_size), ("no", 1 - q.yes_bid, 1 - p, q.bid_size)):
            if not 0 < price < 1:
                continue
            cost = price + q.fee_rate * price * (1 - price)
            rows.append({"market": q.market, "contract": " vs ".join(q.key) if q.market == "matchup" else q.key,
                         "side": side, "price": price, "depth": depth, "model": prob, "cost": cost,
                         "edge": prob - cost, "ev": prob / cost - 1, "ticker": q.ticker,
                         "pick": (prob / cost - 1 >= min_ev) and (prob - cost >= min_edge) and depth >= min_depth})
    d = pd.DataFrame(rows)
    return d.sort_values("ev", ascending=False).groupby(["market", "contract"]).head(1).sort_values(
        ["market", "model"], ascending=[True, False]).reset_index(drop=True) if len(d) else d


def fair_american(p: float) -> str:
    if p <= 0:
        return "—"
    if p >= 1:
        return "—"
    return f"{-100 * p / (1 - p):+.0f}" if p >= 0.5 else f"+{100 * (1 - p) / p:.0f}"


def build(con: duckdb.DuckDBPyConnection, season: int, bracket: Bracket, params: dict, n: int = 200_000) -> dict:
    """Everything the playoff page needs: inputs, checks and simulated odds."""
    from .kalshi import book_win_probs
    from .teams import TeamResolver

    spreads = _consensus_spreads(con, season)
    ratings, hfa = market_ratings(spreads)
    err = rating_error(spreads, list(range(6, 15)))
    k = win_curve(con, [s for s in range(2022, season + 1)])
    res = TeamResolver.from_db(con)
    sp = con.execute("""SELECT team_id, rating FROM source_ratings WHERE source = 'sp_plus_rating' AND season = ?
                        QUALIFY row_number() OVER (PARTITION BY team_id ORDER BY week DESC, fetched_at DESC) = 1""",
                     [season]).df().set_index("team_id").rating
    teams = {}
    for pair in bracket.quarterfinals:
        for t in pair:
            tid = res.resolve("*", t)
            teams[t] = TeamModel(t, tid, ratings.get(tid, 0.0), float(sp[tid]) if tid in sp.index else None)
    ml = book_win_probs(con)            # quarterfinal chances: every book's moneyline, combined
    per_book = odds.book_probs(odds.book_lines(con))
    games = con.execute("""SELECT game_id, home_id, away_id, neutral_site FROM games WHERE season = ?
                           AND season_type = 'postseason'""", [season]).df()
    # Anchor each quarterfinal pair to its own line: bowl lines carry news the season's lines do not
    # (opt-outs, injuries), so the gap is split between the two teams before later rounds are built.
    for t1, t2 in bracket.quarterfinals:
        a, b = teams[t1].team_id, teams[t2].team_id
        g = games[((games.home_id == a) & (games.away_id == b)) | ((games.home_id == b) & (games.away_id == a))]
        mkt = spreads[spreads.game_id == int(g.game_id.iloc[0])].mkt_margin if len(g) else pd.Series(dtype=float)
        if len(mkt):
            line = float(mkt.iloc[0]) * (1 if int(g.home_id.iloc[0]) == a else -1)
            gap = line - (teams[t1].market - teams[t2].market)
            teams[t1].market += gap / 2
            teams[t2].market -= gap / 2
            teams[t1].anchor_gap, teams[t2].anchor_gap = gap / 2, -gap / 2
    qf_rows, qf_probs = [], []
    for (t1, t2), label in zip(bracket.quarterfinals, bracket.labels):
        a, b = teams[t1].team_id, teams[t2].team_id
        g = games[((games.home_id == a) & (games.away_id == b)) | ((games.home_id == b) & (games.away_id == a))]
        gid = int(g.game_id.iloc[0]) if len(g) else None
        line = neutral_line(teams[t1], teams[t2], params["alpha"])
        mkt = spreads[spreads.game_id == gid].mkt_margin if gid else pd.Series(dtype=float)
        if gid and len(mkt):
            home_is_t1 = int(g.home_id.iloc[0]) == a
            line = float(mkt.iloc[0]) * (1 if home_is_t1 else -1)
        t1_home = len(g) > 0 and int(g.home_id.iloc[0]) == a
        if gid and gid in ml.index:
            p_home = float(ml.loc[gid, "p_ml"])
            p = p_home if t1_home else 1 - p_home
            src = f"{ml.loc[gid, 'book']} moneyline"
        else:
            p, src = float(p_from_line(line, k)), "consensus spread through the curve"
        each = per_book[per_book.game_id == gid] if gid else per_book.iloc[0:0]
        qf_probs.append(p)
        qf_rows.append({"game": label, "game_id": gid, "team": t1, "opponent": t2, "line": line, "p": p, "source": src,
                        "p_from_line": float(p_from_line(line, k)),
                        "books": {r.book: float(r.p if t1_home else 1 - r.p) for r in each.itertuples()}})
    sim = simulate(bracket, teams, qf_probs, k, params["alpha"], err["line_rmse"], n=n)
    return {"teams": teams, "hfa": hfa, "error": err, "k": k, "qf": pd.DataFrame(qf_rows), "sim": sim,
            "alpha": params["alpha"]}


def robust_compare(con, season: int, bracket: Bracket, params: dict, quotes: pd.DataFrame, n: int = 200_000,
                   alt: str = "multiplicative") -> tuple[dict, pd.DataFrame]:
    """Build with the production de-vig and again with `alt`; a contract is a pick only if it clears the
    bar both ways. Futures edges are a few points, the same size as the swing from that one choice."""
    out = build(con, season, bracket, params, n=n)
    cmp = compare(out["sim"], quotes)
    keep = odds.METHOD
    try:
        odds.METHOD = alt
        out_alt = build(con, season, bracket, params, n=n)
    finally:
        odds.METHOD = keep
    c2 = compare(out_alt["sim"], quotes)[["market", "contract", "side", "model", "ev", "pick"]]
    cmp = cmp.merge(c2, on=["market", "contract", "side"], how="left", suffixes=("", "_alt"))
    cmp["pick_one"] = cmp.pick
    cmp["pick"] = cmp.pick & cmp.pick_alt.fillna(False).astype(bool)
    out["alt"] = {"method": alt, "title": out_alt["sim"]["title"], "k": out_alt["k"], "sim": out_alt["sim"]}
    return out, cmp


def _pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def write_page(out: dict, cmp: pd.DataFrame, quotes: pd.DataFrame, path, bracket: Bracket = CFP_2026,
               now=None) -> None:
    from pathlib import Path

    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC")).tz_convert("America/New_York")
    sim, teams = out["sim"], out["teams"]
    q = {(r.market, r.key): r for r in quotes.itertuples()} if len(quotes) else {}

    def kq(market, key):
        r = q.get((market, key))
        return "—" if r is None or not (r.yes_bid > 0 or r.yes_ask < 1) else f"{r.yes_bid * 100:.0f}–{r.yes_ask * 100:.0f}¢"

    lines = ["# College Football Playoff: fair odds\n",
             f"Built {now:%a %b %-d, %-I:%M %p ET} from {sim['n']:,} simulated brackets. Fair odds are the price at "
             "which a bet breaks even, with no margin. **Kalshi** shows the bid–ask when this was built.\n",
             "## How it is built\n",
             "- **Quarterfinals:** every book's moneyline with its margin removed (additive), combined by averaging "
             "log-odds. On 2022–2026 closing lines that combination scored at least as well as any single book and "
             "the additive de-vig beat the proportional one ([odds report](../../reports/odds_2026-12-25.md)). The "
             "Fiesta Bowl has no moneyline yet, so it uses the consensus spread. Kalshi's own game price is shown "
             "beside it as a second venue, not mixed in.",
             f"- **Semifinals and final (no lines yet):** a neutral-site line from *market ratings*, one number per team "
             f"fit to every FBS closing spread of 2026 (recent weeks weighted more), each quarterfinal pair anchored to "
             f"its own line, then blended with SP+ at the production weight ({out['alpha']:.0%} market).",
             f"- **Line error:** refit before each of Weeks 6–14, the ratings predicted the next week's closing spreads "
             f"within {out['error']['line_rmse']:.1f} points (RMSE, {out['error']['n']} games, bias "
             f"{out['error']['bias']:+.2f}). Each simulated bracket draws every team's error once.",
             f"- **Line to win chance:** a curve fit to the books' de-vigged moneylines against their own spreads, "
             f"2022–2026 (a {7:.0f}-point favorite wins {p_from_line(7, out['k']):.0%}).\n",
             "## Bracket\n", "| Quarterfinal | Matchup | Line | Each book | Combined | Kalshi | From |",
             "|---|---|---|---|---:|---|---|"]
    kg = out.get("kalshi_games", {})
    for i, r in enumerate(out["qf"].itertuples()):
        fav, dog = (r.team, r.opponent) if r.line >= 0 else (r.opponent, r.team)
        each = ", ".join(f"{b} {_pct(v)}" for b, v in sorted(r.books.items())) or "no moneyline"
        kq_ = kg.get(i)
        kal = f"{kq_['yes_bid'] * 100:.0f}–{kq_['yes_ask'] * 100:.0f}¢" if kq_ else "—"
        lines.append(f"| {r.game} | {r.team} vs {r.opponent} | {fav} −{abs(r.line):g} | {each} | {r.team} {_pct(r.p)} "
                     f"| {kal} | {r.source} |")
    lines += ["", f"Semifinals: {bracket.semifinal_labels[0]}: {bracket.labels[0]} winner vs {bracket.labels[1]} winner; "
              f"{bracket.semifinal_labels[1]}: {bracket.labels[2]} winner vs {bracket.labels[3]} winner. No reseeding. "
              "Championship: Jan 25, Las Vegas.\n",
              "## Team odds\n",
              "| Team | Rating | Semifinal | Kalshi | Final | Fair | Kalshi | Title | Fair | Kalshi |",
              "|---|---:|---:|---|---:|---:|---|---:|---:|---|"]
    order = sorted(sim["names"], key=lambda t: -sim["title"][t])
    for t in order:
        lines.append(f"| {t} | {teams[t].market:+.1f} | {_pct(sim['semis'][t])} | {kq('semis', t)} | "
                     f"{_pct(sim['final'][t])} | {fair_american(sim['final'][t])} | {kq('final', t)} | "
                     f"{_pct(sim['title'][t])} | {fair_american(sim['title'][t])} | {kq('title', t)} |")
    lines += ["", "Rating: market rating in points per game against an average FBS team, after the quarterfinal "
              "anchor. Neutral-site lines in the next table are their differences blended with SP+.\n",
              "## Title-game matchups\n",
              "| Title game | Line | Matchup | Fair | Kalshi | First team wins it | Fair | Second team wins it | Fair |",
              "|---|---|---:|---:|---|---:|---:|---:|---:|"]
    fr = sim["final_results"]
    for (a, b), v in sorted(sim["matchups"].items(), key=lambda x: -x[1]):
        pa, pb = fr.get((a, b, a), 0.0), fr.get((a, b, b), 0.0)
        ln = neutral_line(teams[a], teams[b], out["alpha"])
        fav, dog = (a, b) if ln >= 0 else (b, a)
        lines.append(f"| {a} vs {b} | {fav} −{abs(ln):.1f} | {_pct(v)} | {fair_american(v)} | {kq('matchup', (a, b))} | "
                     f"{a} {_pct(pa)} | {fair_american(pa)} | {b} {_pct(pb)} | {fair_american(pb)} |")
    picks = cmp[cmp.pick] if len(cmp) else cmp
    lines += ["", "## Kalshi contracts that clear the bar\n",
              "The same bar as the game picks: at least +2% EV after Kalshi's fee (0.07 × p × (1 − p)), the model's "
              "chance beating the cost by 1.5 points, and 50 contracts at the price. Futures also have to clear it "
              f"with the {out.get('alt', {}).get('method', 'alternative')} de-vig, because that one modeling choice moves "
              "these odds by as much as the edges themselves (Georgia's title chance: "
              + (f"{_pct(sim['title']['Georgia'])} vs {_pct(out['alt']['title']['Georgia'])}" if 'alt' in out and 'Georgia' in sim['title'] else "—")
              + ").\n"]
    if len(picks):
        lines += ["| Market | Contract | Side | Price | Model | Edge | EV |", "|---|---|---|---:|---:|---:|---:|"]
        for r in picks.itertuples():
            lines.append(f"| {r.market} | {r.contract} | {r.side.upper()} | {r.price * 100:.0f}¢ | {_pct(r.model)} | "
                         f"{100 * r.edge:+.1f} pts | {r.ev:+.1%} |")
    else:
        lines.append("None right now.")
    near = cmp[(~cmp.pick) & (cmp.ev >= 0.0) & (cmp.depth >= 50)].sort_values("ev", ascending=False).head(6) \
        if len(cmp) else cmp
    if len(near):
        alt = "ev_alt" in near
        lines += ["", "Closest misses (50+ contracts at the price):", "",
                  "| Market | Contract | Side | Price | Model | Edge | EV | EV, other de-vig |",
                  "|---|---|---|---:|---:|---:|---:|---:|"]
        for r in near.itertuples():
            lines.append(f"| {r.market} | {r.contract} | {r.side.upper()} | {r.price * 100:.0f}¢ | {_pct(r.model)} | "
                         f"{100 * r.edge:+.1f} pts | {r.ev:+.1%} | {f'{r.ev_alt:+.1%}' if alt and pd.notna(r.ev_alt) else '—'} |")
    fut = out.get("futures")
    if fut is not None and len(fut):
        lines += ["", "## Posted futures\n",
                  "Frozen when posted (`futures.csv`), 1 unit each, graded as the bracket plays out.\n",
                  "| Posted | Bet | Side | Price | Model | Other de-vig | EV | Result | Units |",
                  "|---|---|---|---:|---:|---:|---:|---|---:|"]
        for r in fut.itertuples():
            res = r.result if isinstance(r.result, str) and r.result else "pending"
            u = "" if res == "pending" else f"{r.units:+.2f}"
            lines.append(f"| {pd.Timestamp(r.posted_at).tz_convert('America/New_York'):%b %-d} | {r.bet} | {r.side.upper()} | "
                         f"{r.price * 100:.0f}¢ | {_pct(r.model)} | {_pct(r.model_alt)} | {r.ev:+.1%} | {res} | {u} |")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines) + "\n")


# --- posted futures: frozen when posted, graded as the bracket plays out -------------------------------

FUT_COLS = ["season", "market", "contract", "side", "bet", "ticker", "price", "depth", "fee", "cost", "model",
            "model_alt", "edge", "ev", "ev_alt", "posted_at", "status", "result", "units"]
_ROUND = {"semis": ("reaches a semifinal", "misses the semifinals"),
          "final": ("reaches the title game", "misses the title game"),
          "title": ("wins the title", "does not win the title")}


def futures_bet(market: str, contract: str, side: str) -> str:
    if market == "matchup":
        return f"{contract} title game" if side == "yes" else f"No {contract} title game"
    yes, no = _ROUND[market]
    return f"{contract} {yes if side == 'yes' else no}"


def bracket_results(con, season: int, bracket: Bracket) -> dict:
    """Who is through each round so far: {'semis': set | None, 'final': ..., 'champion': str | None,
    'out': set}. A round's set is None until every game of it is final."""
    g = con.execute("""SELECT home_team, away_team, home_points, away_points FROM games
                       WHERE season = ? AND season_type = 'postseason' AND home_points IS NOT NULL""",
                    [season]).df()

    def winner(a, b):
        hit = g[((g.home_team == a) & (g.away_team == b)) | ((g.home_team == b) & (g.away_team == a))]
        if hit.empty or a is None or b is None:
            return None
        r = hit.iloc[-1]
        return r.home_team if r.home_points > r.away_points else r.away_team

    out: set[str] = set()
    qf = [winner(a, b) for a, b in bracket.quarterfinals]
    for (a, b), w in zip(bracket.quarterfinals, qf):
        if w:
            out.add(b if w == a else a)
    sf = [winner(qf[0], qf[1]), winner(qf[2], qf[3])]
    for (a, b), w in zip([(qf[0], qf[1]), (qf[2], qf[3])], sf):
        if w:
            out.add(b if w == a else a)
    champ = winner(sf[0], sf[1])
    if champ:
        out.add(sf[1] if champ == sf[0] else sf[0])
    return {"qf": qf, "sf": sf, "champion": champ, "out": out}


def futures_outcome(market: str, contract: str, res: dict) -> bool | None:
    """True/False once a contract's YES outcome is decided, else None."""
    qf, sf, champ, out = res["qf"], res["sf"], res["champion"], res["out"]
    if market == "semis":
        return True if contract in qf else (False if contract in out else None)
    if market == "final":
        return True if contract in sf else (False if contract in out else None)
    if market == "title":
        return True if contract == champ else (False if contract in out else None)
    a, b = (x.strip() for x in contract.split(" vs "))
    if a in out or b in out:
        return False
    if a in sf and b in sf:
        return True
    return None


def grade_futures(df: pd.DataFrame, con, season: int, bracket: Bracket) -> pd.DataFrame:
    if df.empty:
        return df
    res = bracket_results(con, season, bracket)
    out = df.copy()
    results, units = [], []
    for r in out.itertuples():
        yes = futures_outcome(r.market, r.contract, res)
        if yes is None:
            results.append(None); units.append(None)
            continue
        won = yes == (r.side == "yes")
        results.append("win" if won else "loss")
        units.append(round((1 - r.cost) / r.cost, 4) if won else -1.0)
    out["result"], out["units"] = results, units
    out["status"] = np.where(out.result.isna(), "posted", "graded")
    return out


def post_futures(cmp: pd.DataFrame, con, season: int, bracket: Bracket, path, now=None) -> pd.DataFrame:
    """Append the contracts that clear the bar (under both de-vig methods) to `path`. A contract already
    posted is never re-posted or changed; every row is re-graded."""
    from pathlib import Path

    path = Path(path)
    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC")).tz_convert("UTC")
    old = (pd.read_csv(path, keep_default_na=False, na_values=[""], float_precision="round_trip")
           if path.exists() else pd.DataFrame(columns=FUT_COLS))
    have = set(zip(old.market, old.contract))
    new = []
    for r in (cmp[cmp.pick].itertuples() if len(cmp) else []):
        if (r.market, r.contract) in have:
            continue
        fee = 0.07 * r.price * (1 - r.price)
        new.append({"season": season, "market": r.market, "contract": r.contract, "side": r.side,
                    "bet": futures_bet(r.market, r.contract, r.side), "ticker": r.ticker, "price": r.price,
                    "depth": r.depth, "fee": round(fee, 4), "cost": round(r.price + fee, 4), "model": round(r.model, 4),
                    "model_alt": round(getattr(r, "model_alt", np.nan), 4), "edge": round(r.edge, 4), "ev": round(r.ev, 4),
                    "ev_alt": round(getattr(r, "ev_alt", np.nan), 4), "posted_at": now.isoformat(), "status": "posted",
                    "result": None, "units": None})
    rows = pd.concat([old, pd.DataFrame(new, columns=FUT_COLS)], ignore_index=True) if new else old
    rows = grade_futures(rows[FUT_COLS], con, season, bracket) if len(rows) else rows
    if len(rows):
        path.parent.mkdir(parents=True, exist_ok=True)
        rows.to_csv(path, index=False)
    return rows
