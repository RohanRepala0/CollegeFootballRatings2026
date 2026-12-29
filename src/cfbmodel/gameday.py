"""One game-day run: price Kalshi and Polymarket US once, save every quote, post frozen picks, grade
what finished.

`scripts/gameday.sh` refreshes scores, lines and projections and runs `cfb check` before this; it is
scheduled before the first kickoff and again mid-afternoon on game days through the title game.

Every quote is kept twice: in `venue_quotes` and in a tracked file under `data/quotes/<season>/`.
The database is not in git and a new machine starts without one, so the files are the history;
`scripts/rebuild_db.sh` loads them back (`cfb load-quotes`).
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from . import config
from .backtest import BacktestConfig

QUOTES_DIR = config.DATA_DIR / "quotes"
GRADED = ("kalshi.csv", "polymarket.csv", "futures.csv", "bets.csv")   # sandbox.csv is paper: not reported as graded
_KEYS = ("season", "week", "game_id", "rule", "market", "ticker", "contract", "side", "line")


def export_quotes(q: pd.DataFrame, season: int, now: pd.Timestamp, root: Path | None = None) -> Path | None:
    if q.empty:
        return None
    out = (root or QUOTES_DIR) / str(season)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{now.strftime('%Y-%m-%dT%H%MZ')}.csv.gz"
    q.to_csv(path, index=False, compression={"method": "gzip", "mtime": 0})
    return path


def load_quotes(con: duckdb.DuckDBPyConnection, root: Path | None = None) -> int:
    """Put every tracked quote file back into `venue_quotes`, skipping captures already there."""
    from .polymarket import QUOTE_COLS

    have = {(pd.Timestamp(t).tz_convert("UTC"), v) for t, v in
            con.execute("SELECT DISTINCT captured_at, venue FROM venue_quotes").fetchall()}
    n = 0
    for path in sorted((root or QUOTES_DIR).glob("*/*.csv.gz")):
        q = pd.read_csv(path, keep_default_na=False, na_values=[""])
        q["captured_at"] = pd.to_datetime(q.captured_at, utc=True, format="ISO8601")
        q = q[[(t, v) not in have for t, v in zip(q.captured_at, q.venue)]].reindex(columns=QUOTE_COLS)
        if q.empty:
            continue
        q["game_id"] = q.game_id.astype("Int64")
        con.register("_q", q)
        con.execute("INSERT INTO venue_quotes SELECT * FROM _q")
        con.unregister("_q")
        have |= set(zip(q.captured_at, q.venue))
        n += len(q)
    return n


def _results(post_dir: Path) -> dict[str, pd.DataFrame]:
    out = {}
    for name in GRADED:
        p = post_dir / name
        if p.exists():
            out[name] = pd.read_csv(p, keep_default_na=False, na_values=[""], dtype=str)
    return out


def newly_graded(before: dict[str, pd.DataFrame], after: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Rows whose result was blank before this run and is set now."""
    rows = []
    for name, new in after.items():
        if "result" not in new:
            continue
        old = before.get(name, pd.DataFrame(columns=new.columns))
        keys = [c for c in _KEYS if c in new and c in old]
        m = new.merge(old[keys + ["result"]], on=keys, how="left", suffixes=("", "_old"))
        done = m[m.result.notna() & m.result_old.isna()]
        label = done.bet if "bet" in done else done.get("pick", done.get("game"))
        for r, lab in zip(done.itertuples(), label):
            rows.append({"file": name, "bet": lab, "result": r.result,
                         "units": getattr(r, "units", None)})
    return pd.DataFrame(rows, columns=["file", "bet", "result", "units"])


def run(con: duckdb.DuckDBPyConnection, season: int, cfg: BacktestConfig | None = None, now=None,
        root: Path | None = None) -> dict:
    from . import bracket as br
    from . import closes, health, kickoffs
    from . import kalshi as k
    from . import polymarket as pm
    from . import sandbox as sb
    from .publish import POST_DIR, publish_postseason, publish_season_index

    cfg = cfg or BacktestConfig.from_settings()
    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC")).tz_convert("UTC")
    post_dir = (root or config.ROOT) / str(season) / POST_DIR
    post_dir.mkdir(parents=True, exist_ok=True)
    before = _results(post_dir)
    errors, warnings, priced, events = [], [], {}, {}

    def kalshi_prices():
        events.update({s: k.fetch_events(s) for s in k.SERIES})
        return k.price_open_contracts(con, cfg, season, events=events, now=now)

    for venue, price in (("kalshi", kalshi_prices), ("polymarket", lambda: pm.price_open(con, season, now))):
        try:
            priced[venue] = price()
        except Exception as e:  # noqa: BLE001 -- one venue down must not stop the other
            errors.append(f"{venue}: {type(e).__name__}: {e}")
    q = pd.concat([pm.quote_rows(priced.get(v), v, now) for v in ("kalshi", "polymarket")], ignore_index=True)
    if len(q):
        con.register("_q", q)
        con.execute("INSERT INTO venue_quotes SELECT * FROM _q")
        con.unregister("_q")
    quote_file = export_quotes(q, season, now, root=(root / "data" / "quotes") if root else None)

    # a pick is posted only on a kickoff ESPN confirms (kickoffs.py); a held game is priced again next run
    chk, warn = kickoffs.run(con, season, post_dir, now)
    if warn:
        warnings.append(warn)
    hold = kickoffs.held(chk)
    new = {}
    for venue, poster, name in (("kalshi", k.post, "kalshi.csv"), ("polymarket", pm.post, "polymarket.csv")):
        if venue in priced:
            p = priced[venue]
            p = p[~p.game_id.isin(hold)] if len(p) and hold else p
            rows = poster(con, cfg, season, post_dir / name, now=now, priced=p)
            new[venue] = rows[rows.posted_at.astype(str) == now.isoformat()] if len(rows) else rows
    if len(priced) == 2:
        pm.write_venues_page(pm.shop(priced["kalshi"], priced["polymarket"]), post_dir / "venues.md", now)

    # the sandbox (R006): paper lanes from the same Kalshi prices, plus the old blend for bowls; never posted
    sandbox_new = pd.DataFrame()
    if "kalshi" in priced:
        try:
            blend = k.price_open_contracts(con, cfg, season, events=events, now=now, market_only=set())
            before_sb = len(pd.read_csv(post_dir / "sandbox.csv")) if (post_dir / "sandbox.csv").exists() else 0
            rows = sb.record(post_dir / "sandbox.csv", sb.lane_picks(priced["kalshi"], blend, cfg.min_ev), season, now,
                             con)
            sandbox_new = rows.iloc[before_sb:]
        except Exception as e:  # noqa: BLE001 -- the sandbox must never stop a posting run
            warnings.append(f"sandbox: {type(e).__name__}: {e}")
    # closing prices (R004) for every pick that has kicked off since the last run
    try:
        cl = closes.update(con, season, root=root, now=now)
        warnings += [f"close not read yet, asked again next run: {b}" for b in cl["blocked"]]
    except Exception as e:  # noqa: BLE001
        warnings.append(f"closes: {type(e).__name__}: {e}")

    fut = post_dir / "futures.csv"
    if fut.exists():
        f = pd.read_csv(fut, keep_default_na=False, na_values=[""], float_precision="round_trip")
        if len(f):
            br.grade_futures(f, con, season, br.CFP_2026).reindex(columns=br.FUT_COLS).to_csv(fut, index=False)
    try:
        sb.write_page(sb.build(con, season, post_dir), post_dir / "sandbox.md", now)
    except Exception as e:  # noqa: BLE001
        warnings.append(f"sandbox page: {type(e).__name__}: {e}")
    try:
        lights = health.check(con, season, post_dir, now)
        health.write(lights, post_dir / "health.md", now)
        warnings += [f"health: {r['check']}: {r['detail']}" for r in lights if r["status"] in ("FAULT", "BLOCKED")]
    except Exception as e:  # noqa: BLE001
        warnings.append(f"health: {type(e).__name__}: {e}")
    if root is None:
        publish_postseason(con, cfg, season)
        publish_season_index(con, season, cfg=cfg)
    unmatched = priced["kalshi"].attrs.get("unmatched", []) if "kalshi" in priced else []
    covered = set(priced["kalshi"].game_id) if "kalshi" in priced and len(priced["kalshi"]) else set()
    no_market = chk[~chk.game_id.isin(covered)].game.tolist() if "kalshi" in priced and len(chk) else []
    return {"now": now, "quotes": q.groupby("venue").size().to_dict() if len(q) else {}, "quote_file": quote_file,
            "new": new, "graded": newly_graded(before, _results(post_dir)), "errors": errors,
            "warnings": warnings, "sandbox_new": sandbox_new, "unmatched": unmatched,
            "held": chk[chk.status.isin(kickoffs.HOLD)], "no_kalshi_market": no_market}
