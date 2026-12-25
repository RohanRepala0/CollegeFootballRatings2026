"""Do big gaps between the books and a prediction market win as often as the books say?

The question from Carson Szeder's "first NFL model" guide (Dec 2026, page 09): his biggest gaps
against Polymarket lost the most, because a huge gap usually means the market knows something the
model does not. Our live picks price prediction-market contracts off the books' de-vigged closing
moneylines, so the gap that matters is books vs venue, and this checks it on every 2026 game the
venue listed.

Written before the 2026 Polymarket US prices were pulled (the guide's rules: say why first, hide
some games until the end, count every try):

* Sample: FBS games in 2026 with a Polymarket US moneyline that settled 0 or 1, a quote in the six
  hours before kickoff (the earlier of our kickoff and theirs, less five minutes, so no in-game
  price), and a books consensus closing moneyline (`odds.consensus`).
* Discovery: kickoffs before SPLIT. Confirmation: SPLIT on, read once, after the rule is fixed.
* H1 (why: book closes are moved by limit bettors; the venue's crowd is mostly retail): the books'
  consensus scores a lower log loss than the venue's mid.
* H2 (the guide's warning): where the two disagree by GAP_BUCKETS, the side the books like more wins
  about as often as the books say, not as often as the venue says. If big gaps follow the venue,
  big gaps are a reason to look closer, not to bet.
* H3 (our rule): buying the venue side with EV >= 2% and edge >= 1.5 points after the taker fee,
  the rule `kalshi.picks` uses, returns more than zero.
"""

from __future__ import annotations

import math
from itertools import pairwise
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

from . import config, odds
from . import polymarket as pm

SPLIT = pd.Timestamp("2026-10-15", tz="UTC")
GAP_BUCKETS = (0.0, 0.02, 0.05, 0.10, 1.0)
EPS = 1e-3
LEAD = pd.Timedelta(minutes=5)


def history(con: duckdb.DuckDBPyConnection, season: int, fetcher=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Every settled Polymarket US game moneyline matched to our games, with its last pre-kickoff
    quote and the books' consensus. Returns (frame, unmatched)."""
    ml = pm.moneylines(pm.list_events(fetcher, closed=True))
    ml = ml[ml.yes_settle.notna()]
    matched, unmatched = pm.match_games(con, ml, season)
    if matched.empty:
        return matched, unmatched
    starts = con.execute("SELECT game_id, start_date FROM games WHERE season = ?", [season]).df()
    starts = starts.set_index("game_id").start_date.map(lambda t: pd.Timestamp(t).tz_convert("UTC"))
    book = odds.consensus(con)
    rows = []
    for r in matched.itertuples():
        cutoff = min(r.kickoff, starts.get(r.game_id, r.kickoff)) - LEAD
        q = pm.price_at(r.slug, cutoff, fetcher)
        if q is None:
            unmatched = pd.concat([unmatched, pd.DataFrame([{"slug": r.slug, "reason": "no quote in 6h before kickoff",
                                                             "yes_team": r.yes_team, "no_team": r.no_team,
                                                             "unresolved": ""}])], ignore_index=True)
            continue
        p_home = float(book.loc[r.game_id, "p_ml"]) if r.game_id in book.index else np.nan
        rows.append({"game_id": r.game_id, "slug": r.slug, "kickoff": cutoff + LEAD, "yes_team": r.yes_team,
                     "no_team": r.no_team, "yes_is_home": r.yes_is_home, "theta": r.theta,
                     "season_type": r.season_type, **q,
                     "minutes_before": (cutoff + LEAD - q["quoted_at"]).total_seconds() / 60,
                     "p_book": p_home if r.yes_is_home else 1 - p_home,
                     "n_books": int(book.loc[r.game_id, "n_books"]) if r.game_id in book.index else 0,
                     "y": int(r.yes_settle)})
    df = pd.DataFrame(rows)
    df["mid"] = (df.yes_ask + 1 - df.no_ask) / 2
    df["width"] = df.yes_ask + df.no_ask - 1
    df["half"] = np.where(df.kickoff < SPLIT, "discovery", "confirmation")
    return df, unmatched


def _ll(p, y):
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def _logit(p):
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    return np.log(p / (1 - p))


def accuracy(df: pd.DataFrame) -> pd.DataFrame:
    """Log loss and Brier of the books and the venue's mid, with the paired difference."""
    rows = []
    for half, d in [("all", df), *df.groupby("half", sort=False)]:
        lb, lv = _ll(d.p_book, d.y), _ll(d.mid, d.y)
        diff = lb - lv
        rows.append({"half": half, "n": len(d), "books_ll": lb.mean(), "venue_ll": lv.mean(),
                     "books_minus_venue": diff.mean(), "se": diff.std(ddof=1) / math.sqrt(len(d)),
                     "books_brier": ((d.p_book - d.y) ** 2).mean(), "venue_brier": ((d.mid - d.y) ** 2).mean()})
    return pd.DataFrame(rows)


def weight_on_books(df: pd.DataFrame) -> tuple[float, float]:
    """w in logit p = w * logit(books) + (1 - w) * logit(venue), by maximum likelihood, and its se.
    w = 1: the venue adds nothing to the books; w = 0: the books add nothing to the venue."""
    lb, lv, y = _logit(df.p_book), _logit(df.mid), df.y.values

    def nll(w):
        return _ll(1 / (1 + np.exp(-(w * lb + (1 - w) * lv))), y).sum()

    w = minimize_scalar(nll, bounds=(-6, 7), method="bounded").x
    h = 1e-3
    curv = (nll(w + h) - 2 * nll(w) + nll(w - h)) / h ** 2
    return float(w), float(1 / math.sqrt(curv)) if curv > 0 else float("nan")


def by_gap(df: pd.DataFrame, buckets=GAP_BUCKETS) -> pd.DataFrame:
    """Take the side the books like more than the venue does. Per size of disagreement: how often
    the books said it wins, the venue said it wins, and it won."""
    d = df.assign(gap=df.p_book - df.mid)
    side_yes = d.gap >= 0
    d = d.assign(p_b=np.where(side_yes, d.p_book, 1 - d.p_book), p_v=np.where(side_yes, d.mid, 1 - d.mid),
                 won=np.where(side_yes, d.y, 1 - d.y), size=d.gap.abs())
    d["bucket"] = pd.cut(d["size"], list(buckets), right=False,
                         labels=[f"{a:.0%}-{b:.0%}" if b < 1 else f"{a:.0%}+" for a, b in pairwise(buckets)])
    out = []
    for (half, b), g in d.groupby(["half", "bucket"], observed=True, sort=False):
        out.append({"half": half, "gap": str(b), "n": len(g), "books_said": g.p_b.mean(), "venue_said": g.p_v.mean(),
                    "won": g.won.mean(), "se": math.sqrt(max(g.won.mean() * (1 - g.won.mean()), 1e-9) / len(g)),
                    "venue_width": g.width.mean()})
    order = {"discovery": 0, "confirmation": 1}
    return pd.DataFrame(out).sort_values(["half", "gap"], key=lambda s: s.map(order) if s.name == "half" else s)


def bets(df: pd.DataFrame, min_ev: float = 0.02, min_edge: float = 0.015, theta: float | None = None,
         max_edge: float = 1.0) -> pd.DataFrame:
    """The live rule: buy the venue side with EV >= min_ev and edge >= min_edge after the taker fee
    (theta: the market's own app coefficient unless given), at most one side per game."""
    rows = []
    for r in df.itertuples():
        th = r.theta if theta is None else theta
        best = None
        for side, ask, p, won in (("yes", r.yes_ask, r.p_book, r.y), ("no", r.no_ask, 1 - r.p_book, 1 - r.y)):
            if not 0 < ask < 1 or np.isnan(p):
                continue
            cost = ask + pm.fee(ask, th)
            edge, ev = p - cost, p / cost - 1
            if ev >= min_ev and min_edge <= edge < max_edge and (best is None or ev > best["ev"]):
                best = {"game_id": r.game_id, "half": r.half, "side": side, "ask": ask, "cost": cost, "p": p,
                        "edge": edge, "ev": ev, "won": won, "profit": (1 / cost - 1) if won else -1.0,
                        "gap": abs(r.p_book - r.mid)}
        if best:
            rows.append(best)
    return pd.DataFrame(rows)


def bet_summary(b: pd.DataFrame, label: str) -> list[dict]:
    rows = []
    for half, g in [("all", b), *(b.groupby("half", sort=False) if len(b) else [])]:
        if g.empty:
            continue
        rows.append({"rule": label, "half": half, "bets": len(g), "won": g.won.mean(), "books_said": g.p.mean(),
                     "avg_cost": g.cost.mean(), "roi": g.profit.mean(),
                     "se": g.profit.std(ddof=1) / math.sqrt(len(g)) if len(g) > 1 else float("nan")})
    return rows


def _md(df: pd.DataFrame, pct=(), fmt: str = ".4f") -> str:
    d = df.copy()
    for c in d.columns:
        if c in pct:
            d[c] = d[c].map(lambda x: "" if pd.isna(x) else f"{x:.1%}")
    return d.to_markdown(index=False, floatfmt=fmt)


def write_report(df: pd.DataFrame, unmatched: pd.DataFrame, tries: list[dict], findings: str = "",
                 path: Path | None = None) -> Path:
    path = path or config.REPORTS_DIR / f"gaps_{pd.Timestamp.now(tz='UTC'):%Y-%m-%d}.md"
    no_books = int(df.p_book.isna().sum())
    df = df[df.p_book.notna()]
    acc = accuracy(df)
    w_all, se_all = weight_on_books(df)
    w_d, se_d = weight_on_books(df[df.half == "discovery"])
    w_c, se_c = weight_on_books(df[df.half == "confirmation"])
    gap = by_gap(df)
    summ = pd.DataFrame([r for t in tries for r in bet_summary(t["bets"], t["rule"])])
    lines = [
        "# Books vs Polymarket US: do big gaps win as often as the books say?\n",
        __doc__.split("\n\n", 2)[2].strip().replace("before SPLIT", f"before {SPLIT:%b %d, %Y}")
        .replace("SPLIT on", f"{SPLIT:%b %d} on").replace(
            "by GAP_BUCKETS", "by 0-2, 2-5, 5-10 or 10+ points") + "\n",
        "## Data\n",
        f"{len(df)} settled 2026 games with a Polymarket US moneyline, a quote before kickoff and a books "
        f"consensus ({(df.half == 'discovery').sum()} discovery, {(df.half == 'confirmation').sum()} confirmation; "
        f"{no_books} more had no books moneyline, nearly all FCS games). "
        f"Quote: the last one-minute observation, a median {df.minutes_before.median():.0f} minutes before kickoff "
        f"(90th percentile {df.minutes_before.quantile(.9):.0f}); median YES+NO ask {1 + df.width.median():.3f} "
        f"(a {df.width.median():.1%} bid-ask spread). Books per game: median {df.n_books.median():.0f}. "
        f"Fee: each market's app taker coefficient (theta {df.theta.median():g}) unless a row says API "
        f"(theta 0.0695 less the 70% API rebate = {pm.API_THETA:.4f}). Both are December 2026's schedule, "
        "applied to the whole season: a market carries only its current coefficient.\n",
        f"{len(unmatched)} settled markets not used; every one is listed in "
        f"`reports/polymarket_unmatched_2026.csv` with its reason (nothing was guessed):\n",
        unmatched.reason.value_counts().rename_axis("reason").reset_index().to_markdown(index=False) + "\n"
        if len(unmatched) else "",
        "## H1: who is more accurate at kickoff?\n",
        "Log loss (lower is better) of the books' consensus and the venue's mid on the same games; "
        "books_minus_venue < 0 favors the books.\n",
        _md(acc) + "\n",
        f"Weight on the books when the two are combined (logit scale, fit by maximum likelihood): "
        f"{w_all:.2f} ± {se_all:.2f} on all games, {w_d:.2f} ± {se_d:.2f} discovery, "
        f"{w_c:.2f} ± {se_c:.2f} confirmation. 1 means the venue's price adds nothing to the books'.\n",
        "## H2: the guide's test, by size of disagreement\n",
        "For each game, the side the books like more than the venue does: how often the books said it "
        "wins, how often the venue said, and how often it won (se is the binomial standard error).\n",
        _md(gap, pct=("books_said", "venue_said", "won", "se", "venue_width")) + "\n",
        "## H3: the live rule, and every variant tried\n",
        "Buy at the ask plus the taker fee; a win pays 1/cost - 1 per $1, a loss -1. Each row is one "
        f"try; {len(tries)} were run, all listed here, so read the best one as the best of {len(tries)}.\n",
        _md(summ, pct=("won", "books_said", "roi", "se")) + "\n",
        *(["## What it means\n", findings.strip() + "\n"] if findings else []),
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines))
    return path


# Written after the confirmation half was read once (Dec 25, 2026); the numbers are in the tables above.
FINDINGS = """
* H1, accuracy: the books' consensus and Polymarket US's mid are close to a tie at kickoff. The books
  are ahead in both halves (log loss -0.0019 ± 0.0014, then -0.0006 ± 0.0012), within noise. The
  combining weight is poorly pinned down (1.0 ± 1.0 on the confirmation half) because the two prices
  nearly coincide; it says the venue's price adds little the books did not have.
* H2, the guide's test: the huge-gap failure it warns about does not occur here. 84% of games were
  within 2 points and the largest gap was 5.8. Where the two differed by 2-5 points, the side the books
  liked won 59.7% ± 5.6% (discovery) and 59.3% ± 4.0% (confirmation), against 55.6% and 57.7% from the
  books and 52.9% and 55.0% from the venue. So a books-vs-venue gap of this size points the right
  way. That is unlike the guide's own model-vs-market gaps, and it is why our prediction-market picks
  are priced off the books' consensus, not off our ratings (the big market prices the small one).
* H3, the live rule: at the app's tier-1 fee (0.11 p(1-p), 2.75¢ at 50¢), 13 contracts in the whole
  season cleared EV >= 2% and edge >= 1.5 points. At the API fee net of the 70% rebate (about 0.5¢ at
  50¢), 180 did. They won 57.8% against the books' 56.8% and returned +5.1% ± 8.0% per $1, near the
  +4.8% the books implied, and +4.0% ± 10.2% on the confirmation half alone. That is consistent with a
  small real edge but well short of proof: two tries, both listed.
* What changes: shop every winner price across Kalshi and Polymarket US (`cfb venues`), because the
  fee, not the forecast, decides what is bettable; trade Polymarket US through the API when
  possible; save every quote (`venue_quotes`), since neither venue keeps bid and ask sizes. These are
  kickoff prices. Our picks are posted earlier in the week, when gaps are larger and untested, and
  this sample cannot test those until our own saved quotes build up.
* Not tested: Kalshi. Its settled-market list is rate-limited on this shared network (cost 100 of a
  600-point budget that other users drain), so the same test on Kalshi is a follow-up.
"""
