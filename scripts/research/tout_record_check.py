"""Check a third party's moneyline record before tailing it (descriptive; no pick or price changes).

Reads a picks file (team picked, opponent, American odds as shown, the result the source claims) and,
against the database:
  - regrades every pick from the final score (the source's claim is MATCH or MISMATCH);
  - units at the source's own odds, 1 unit risked per pick;
  - the luck yardstick: how often a bettor with no edge, at the same prices, wins as many picks or makes
    as many units (exact for wins, simulated for units), with the no-edge chance taken as the price's
    implied probability (vig left in, which flatters the no-edge bettor) and as our de-vigged close;
  - closing-line value: our de-vigged closing moneyline consensus for the side, minus the probability
    implied by the source's odds, in cents. The source's odds have no capture time, so this is PARTIAL.

Run: uv run python scripts/research/tout_record_check.py scripts/research/tout_covers_2026-12-31.csv
Writes reports/tout_covers_<date>.md.
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from cfbmodel.odds import consensus


def implied(o: float) -> float:
    return 100 / (o + 100) if o > 0 else -o / (-o + 100)


def payout(o: float) -> float:
    return o / 100 if o > 0 else 100 / -o


def tail_at_least(p: np.ndarray, k: int) -> float:
    dist = np.zeros(len(p) + 1)
    dist[0] = 1.0
    for q in p:
        dist[1:] = dist[1:] * (1 - q) + dist[:-1] * q
        dist[0] *= 1 - q
    return float(dist[k:].sum())


def main(picks_path: str, db: str = "data/cfb.duckdb", season: int = 2026) -> None:
    picks = pd.read_csv(picks_path)
    con = duckdb.connect(db, read_only=True)
    games = con.execute(
        "SELECT game_id, home_team, away_team, home_points, away_points FROM games "
        "WHERE season = ? AND season_type = 'postseason'", [season]).df()
    cons = consensus(con)
    rows = []
    for r in picks.itertuples():
        m = games[((games.home_team == r.pick) & (games.away_team == r.opponent))
                  | ((games.away_team == r.pick) & (games.home_team == r.opponent))]
        if len(m) != 1:
            raise SystemExit(f"{r.pick} vs {r.opponent}: {len(m)} games found, expected 1")
        g = m.iloc[0]
        home = g.home_team == r.pick
        mine, theirs = (g.home_points, g.away_points) if home else (g.away_points, g.home_points)
        result = "pending" if pd.isna(mine) else ("W" if mine > theirs else "L")
        close = np.nan
        if g.game_id in cons.index:
            c = cons.loc[g.game_id]
            close = c.p_ml if home else 1 - c.p_ml
        rows.append(dict(pick=r.pick, opponent=r.opponent, odds=r.odds, claimed=r.claimed, result=result,
                         score="" if result == "pending" else f"{mine:.0f}-{theirs:.0f}",
                         implied=implied(r.odds), close_fair=close,
                         units=np.nan if result == "pending" else (payout(r.odds) if result == "W" else -1.0)))
    d = pd.DataFrame(rows)
    claimed = d[d.claimed.isin(["W", "L"])]
    mismatches = claimed[claimed.claimed != claimed.result]
    done = d[d.result != "pending"].reset_index(drop=True)
    wins = int((done.result == "W").sum())
    units = float(done.units.sum())
    rng = np.random.default_rng(7)
    sims = 200_000
    pay = done.odds.map(payout).to_numpy()
    yard = {}
    for label, p in (("implied by the source's odds (vig in)", done.implied.to_numpy()),
                     ("our de-vigged close", done.close_fair.fillna(done.implied).to_numpy())):
        hit = rng.random((sims, len(p))) < p
        u = np.where(hit, pay, -1.0).sum(1)
        yard[label] = (p.sum(), tail_at_least(p, wins), float((u >= units - 1e-9).mean()))
    clv = (done.close_fair - done.implied).dropna()
    out = Path("reports") / f"tout_covers_{date.today():%Y-%m-%d}.md"
    lines = [
        f"# Third-party moneyline record check ({Path(picks_path).name})",
        "",
        "Descriptive: a look back at someone else's picks. It changes no pick, price or rule of ours.",
        f"Database: {db}. Odds and claimed results as the source shows them.",
        "",
        f"- Claimed results that match the final score: {len(claimed) - len(mismatches)} of {len(claimed)}"
        + (f"; mismatches: {mismatches[['pick', 'claimed', 'result']].values.tolist()}" if len(mismatches) else ""),
        f"- Record from final scores: {wins}-{len(done) - wins}, {units:+.2f} units on {len(done)} risked "
        f"({units / len(done):+.1%})",
    ]
    for label, (mean, p_wins, p_units) in yard.items():
        lines.append(f"- No-edge bettor, chance = {label}: expected wins {mean:.1f}; "
                     f"P(at least {wins} wins) = {p_wins:.4f}; P(at least {units:+.2f} units) = {p_units:.4f}")
    lines += [
        f"- Closing-line value against our de-vigged close ({len(clv)} picks with a close): mean "
        f"{clv.mean() * 100:+.1f} cents (standard error {clv.std(ddof=1) / np.sqrt(len(clv)) * 100:.1f}), "
        f"median {clv.median() * 100:+.1f}, beat the close on {(clv > 0).sum()} of {len(clv)}. PARTIAL: the "
        "source gives no time for its odds.",
        "- Not checked: whether each pick was public before its kickoff. The page carries one 'Updated' "
        "time and no time per pick.",
        "",
        "| Pick | vs | Odds | Claimed | From score | Score | Implied | Our close | Units |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in d.itertuples():
        lines.append(f"| {r.pick} | {r.opponent} | {r.odds:+d} | {r.claimed} | {r.result} | {r.score} | "
                     f"{r.implied:.3f} | {'' if pd.isna(r.close_fair) else f'{r.close_fair:.3f}'} | "
                     f"{'' if pd.isna(r.units) else f'{r.units:+.2f}'} |")
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:12]))
    print(f"wrote {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
