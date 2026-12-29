"""`cfb` command line (Typer)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import pandas as pd
import typer

from . import config, db
from .backtest import BacktestConfig

app = typer.Typer(no_args_is_help=True, help="College football spread model.")
line_app = typer.Typer(help="Manual line entry.")
app.add_typer(line_app, name="line")


def _con():
    con = db.connect()
    db.init_db(con)
    return con


def _resolver(con):
    from .teams import TeamResolver

    return TeamResolver.from_db(con)


@app.command("init-db")
def init_db():
    """Create the DuckDB schema."""
    tables = db.init_db(db.connect())
    typer.echo(f"{config.DB_PATH}: {', '.join(tables)}")


@app.command()
def status():
    """Row counts and this month's CFBD call count."""
    from .fetch import calls_this_month

    con = _con()
    for t in ("games", "teams", "lines", "source_projections", "source_ratings", "bets", "exclusions",
              "csc_releases", "csc_percentiles"):
        typer.echo(f"{t:20s} {con.execute(f'SELECT count(*) FROM {t}').fetchone()[0]:>8}")
    budget = config.sources()["cfbd"].get("monthly_call_budget", 1000)
    typer.echo(f"CFBD calls this month: {calls_this_month(con)} / {budget}")


@app.command("backfill-cfbd")
def backfill_cfbd(seasons: list[int] = typer.Option(None, "--season", help="Repeatable; default from config."),
                  fresh: bool = typer.Option(False, help="Take new snapshots instead of using the cache.")):
    """Phase 1: teams, games, lines (and pregame Elo) from CFBD."""
    from .fetch import Fetcher
    from .sources import cfbd

    con = _con()
    client = cfbd.CFBDClient(Fetcher(con), config.require(config.secrets().cfbd_api_key, "CFBD_API_KEY"))
    typer.echo(f"teams: {cfbd.ingest_teams(con, client, fresh=fresh)}")
    issues = []
    for s in seasons or config.sources()["cfbd"]["seasons"]:
        r = cfbd.ingest_season(con, client, s, fresh=fresh)
        issues += r.pop("issues")
        typer.echo(r)
    if issues:
        path = config.REPORTS_DIR / "cfbd_line_issues.csv"
        pd.DataFrame(issues).to_csv(path, index=False)
        typer.echo(f"{len(issues)} line sign disagreements written to {path}")


@app.command("validate-sp")
def validate_sp(season: list[int] = typer.Option(..., help="Repeatable."),
                xlsx: list[Path] = typer.Option(None, help="Workbook per --season, same order. Omit to read the "
                                                             "live sheets (needs GOOGLE_API_KEY or docs.google.com).")):
    """SP+ acceptance test from the sheets alone (no CFBD needed)."""
    from .fetch import Fetcher
    from .reports import sp_validation_report
    from .sources.sp_plus import fetch_season, read_workbook

    if xlsx:
        seasons = [read_workbook(p, s) for p, s in zip(xlsx, season)]
    else:
        fetcher = Fetcher(_con())
        seasons = [fetch_season(fetcher, s, config.secrets().google_api_key)[0] for s in season]
    typer.echo(f"wrote {sp_validation_report(seasons)}")


@app.command("validate-sp-db")
def validate_sp_db(xlsx: Path = typer.Option(...), season: int = typer.Option(...)):
    """SP+ acceptance test graded with CFBD scores (after backfill-cfbd and ingest-sp)."""
    from .reports import sp_validation_from_db
    from .sources.sp_plus import read_workbook

    rep = sp_validation_from_db(_con(), season, read_workbook(xlsx, season).performance)
    path = config.REPORTS_DIR / f"sp_plus_validation_db_{season}.md"
    path.write_text(f"# SP+ acceptance test, {season}, CFBD scores\n\nWeeks passing: {int(rep.ok.sum())} / {len(rep)}\n\n"
                    + rep.to_markdown(index=False) + "\n")
    typer.echo(rep.to_string(index=False))
    typer.echo(f"wrote {path}")


@app.command("ingest-sp")
def ingest_sp(season: int = typer.Option(...), xlsx: Optional[Path] = typer.Option(None, help="Use a downloaded workbook."),
              download: bool = typer.Option(False, help="Download the season workbook (.xlsx export, no API key) "
                                                        "and ingest it. Use this each week."),
              live_week: Optional[int] = typer.Option(None, help="Snapshot this week's tab fresh.")):
    """SP+ projections, early lines and ratings into the DB (needs CFBD games + teams)."""
    from .fetch import Fetcher
    from .sources import sp_plus
    from .sources.base import GameIndex
    from .sources.store import store

    con = _con()
    games, resolver = GameIndex.from_db(con, [season]), _resolver(con)
    snap_time = None
    if download:
        snap = Fetcher(con).fetch("sp_plus", sp_plus.workbook_xlsx_url(season), fresh=True, ext="xlsx")
        xlsx, snap_time = snap.path, snap.fetched_at
        typer.echo(f"downloaded {xlsx}")
    if xlsx is not None:
        sheet = sp_plus.read_workbook(xlsx, season)
        fetched_at, live_pub = db.utcnow(), {}
        if snap_time is None:                       # a workbook we downloaded earlier: its fetch time
            row = con.execute("SELECT fetched_at FROM raw_snapshots WHERE path_on_disk = ?",
                              [str(Path(xlsx).resolve())]).fetchone()
            snap_time = row[0] if row else None
    else:
        sheet, live_pub = sp_plus.fetch_season(Fetcher(con), season, config.secrets().google_api_key, live_week)
        fetched_at = db.utcnow()
    published = sp_plus.inferred_published_at(games, season, sheet.games)
    published.update(sp_plus.snapshot_published_at(games, season, sheet.games, snap_time))
    archived = [g for g in sheet.games if (g.week, g.season_type) not in live_pub]
    result = sp_plus.to_parse_result(archived, sheet.ratings, games, resolver, fetched_at, published, True)
    if live_pub:
        live = [g for g in sheet.games if (g.week, g.season_type) in live_pub]
        result.extend(sp_plus.to_parse_result(live, [], games, resolver, fetched_at, live_pub, False))
    resolver.raise_if_unmatched(config.REPORTS_DIR / f"unmatched_sp_plus_{season}.csv")
    typer.echo(store(con, result))
    _write_issues(sheet.issues + result.issues, f"sp_plus_issues_{season}.csv")


@app.command("ingest-bcf")
def ingest_bcf(season: int = typer.Option(...), fresh: bool = False):
    """BCF Toys FEI game projections and closing lines (needs CFBD games + teams)."""
    from .fetch import Fetcher
    from .sources import bcftoys
    from .sources.base import GameIndex
    from .sources.store import store

    con = _con()
    games, resolver = GameIndex.from_db(con, [season]), _resolver(con)
    snap = bcftoys.fetch_page(Fetcher(con), season, fresh=fresh)
    parsed, issues = bcftoys.parse_page(snap.body.decode("utf-8", "replace"), season)
    pub = bcftoys.published_times(games, season, parsed)
    result = bcftoys.to_parse_result(parsed, games, resolver, snap.fetched_at, pub, inferred=True)
    resolver.raise_if_unmatched(config.REPORTS_DIR / f"unmatched_bcftoys_{season}.csv")
    typer.echo(store(con, result))
    _write_issues(issues + result.issues, f"bcftoys_issues_{season}.csv")


def _write_issues(issues: list[dict], name: str) -> None:
    if issues:
        path = config.REPORTS_DIR / name
        pd.DataFrame(issues).to_csv(path, index=False)
        typer.echo(f"{len(issues)} issues -> {path}")


@app.command("fit-distribution")
def fit_distribution():
    """Phase 2: compare margin distributions out of sample and write the report."""
    from .reports import distribution_report

    typer.echo(f"wrote {distribution_report(_con(), BacktestConfig.from_settings())}")


@app.command()
def backtest(distribution: str = typer.Option("best", help="normal | normal_linear_sigma | sides_harvill_approx | "
                                              "nfelo_mixture | best (by model.distribution_metric)")):
    """Phase 5: walk-forward backtest and report."""
    from . import backtest as bt

    cfg = BacktestConfig.from_settings()
    cfg.distribution = distribution
    result = bt.run(_con(), cfg)
    typer.echo(f"wrote {bt.write_report(result)}")


@app.command()
def record(season: int = typer.Option(...)):
    """The season's running record: walk-forward signals and real logged bets, kept separate."""
    from .record import season_record, write_record

    rec = season_record(_con(), BacktestConfig.from_settings(), season)
    for s in rec["strategies"]:
        typer.echo(f"signals {s['market']:6s} @ {s['timing']:5s}: {s['w']}-{s['l']}-{s['p']}  units {s['units']:+.2f}  "
                   f"CLV {s['clv_points'] if s['clv_points'] is not None else float('nan'):+.2f}")
    typer.echo(f"real bets: {rec['real']['summary']}")
    md, js = write_record(rec)
    typer.echo(f"wrote {md} and {js}")


@app.command()
def picks(season: int = typer.Option(...), week: int = typer.Option(...)):
    """This week's totals signals at the early O/U (the record's headline rule)."""
    from .record import week_picks

    wp = week_picks(_con(), BacktestConfig.from_settings(), season, week)
    if wp.empty:
        typer.echo("no games with an early total and a projection that week")
        raise typer.Exit(1)
    path = config.REPORTS_DIR / f"totals_picks_{season}_w{week:02d}.csv"
    wp.to_csv(path, index=False)
    show = wp[wp.pick]
    cols = ["away_team", "home_team", "early_total", "F", "model_total", "side", "ev", "now_book", "now_line", "now_ev"]
    typer.echo(show[cols].round(3).to_string(index=False) if len(show) else "no total clears the EV bar")
    typer.echo(f"\nall games: {path}")


@app.command()
def publish(season: int = typer.Option(...), week: list[int] = typer.Option(None, help="Repeatable."),
            all_weeks: bool = typer.Option(False, "--all", help="Every week with projections so far."),
            postseason: bool = typer.Option(False, "--postseason", help="Bowls and the playoff: <season>/postseason/.")):
    """Write <season>/week-NN/ folders (ratings and actionable bets) and <season>/README.md.

    A week is frozen once written: re-running only adds final scores and results. The postseason
    folder is frozen row by row: games are added as their matchups are set."""
    from .publish import publish_postseason, publish_season_index, publish_week, week_dir
    from .record import season_record

    con, cfg = _con(), BacktestConfig.from_settings()
    weeks = set(week or [])
    if all_weeks:
        weeks |= set(con.execute("""SELECT DISTINCT g.week FROM source_projections p JOIN games g USING (game_id)
                                    WHERE g.season = ? AND g.season_type = 'regular'""", [season]).df().week.astype(int))
    new = [w for w in weeks if not (week_dir(season, w) / "bets.csv").exists()]
    rec = season_record(con, cfg, season) if new else None
    for w in sorted(weeks):
        typer.echo(f"wrote {publish_week(con, cfg, season, w, rec=rec)}")
    if postseason:
        typer.echo(f"wrote {publish_postseason(con, cfg, season)}")
    typer.echo(f"wrote {publish_season_index(con, season, cfg=cfg)}")


@app.command()
def kalshi(season: int = typer.Option(...)):
    """Post Kalshi picks for upcoming bowl and playoff games to <season>/postseason/kalshi.csv
    (frozen once posted; graded on final scores), then refresh the postseason page."""
    from . import kalshi as k
    from .polymarket import save_quotes
    from .publish import POST_DIR, publish_postseason, publish_season_index

    con, cfg = _con(), BacktestConfig.from_settings()
    priced = k.price_open_contracts(con, cfg, season)
    typer.echo(f"saved {save_quotes(con, priced, 'kalshi')} Kalshi quotes to venue_quotes")
    rows = k.post(con, cfg, season, config.ROOT / str(season) / POST_DIR / "kalshi.csv", priced=priced)
    new = rows[rows.status == "posted"] if len(rows) else rows
    cols = ["game", "bet", "side", "contract", "ask", "model", "ev", "depth", "posted_at"]
    typer.echo(new[cols].to_string(index=False) if len(new) else "no Kalshi pick clears the bar")
    typer.echo(f"wrote {publish_postseason(con, cfg, season)}")
    typer.echo(f"wrote {publish_season_index(con, season, cfg=cfg)}")


@app.command()
def venues(season: int = typer.Option(...)):
    """Shop each upcoming game's winner price across Kalshi and Polymarket US against the books, save
    every quote to venue_quotes, post Polymarket US picks to <season>/postseason/polymarket.csv (frozen,
    graded like kalshi.csv) and write <season>/postseason/venues.md."""
    from . import kalshi as k
    from . import polymarket as pm
    from .publish import POST_DIR

    con, cfg = _con(), BacktestConfig.from_settings()
    out = config.ROOT / str(season) / POST_DIR
    kp = k.price_open_contracts(con, cfg, season)
    pp = pm.price_open(con, season)
    typer.echo(f"saved {pm.save_quotes(con, kp, 'kalshi')} Kalshi and {pm.save_quotes(con, pp, 'polymarket')} "
               "Polymarket US quotes to venue_quotes")
    rows = pm.post(con, cfg, season, out / "polymarket.csv", priced=pp)
    new = rows[rows.status == "posted"] if len(rows) else rows
    cols = ["game", "bet", "ask", "cost", "model", "ev", "depth", "posted_at"]
    typer.echo(new[cols].to_string(index=False) if len(new) else "no Polymarket US pick clears the bar")
    shopped = pm.shop(kp, pp)
    pm.write_venues_page(shopped, out / "venues.md")
    typer.echo(f"wrote {out / 'venues.md'} ({len(shopped)} sides)")


@app.command()
def gameday(season: int = typer.Option(...)):
    """Price Kalshi and Polymarket US once, save every quote (DB and data/quotes/), post frozen picks to
    kalshi.csv and polymarket.csv, write venues.md, grade what finished. Run by scripts/gameday.sh after
    the refresh and `cfb check`; exits 1 if a venue could not be priced."""
    from . import gameday as gd

    out = gd.run(_con(), season)
    typer.echo(f"{out['now']:%Y-%m-%d %H:%M} UTC · quotes saved: {out['quotes'] or 'none'}"
               + (f" → {out['quote_file'].relative_to(config.ROOT)}" if out["quote_file"] else ""))
    for venue, rows in out["new"].items():
        cols = [c for c in ("game", "bet", "ask", "cost", "model", "ev", "depth") if c in rows]
        typer.echo(f"new {venue} picks:\n{rows[cols].to_string(index=False)}" if len(rows)
                   else f"no new {venue} pick clears the bar")
    g = out["graded"]
    typer.echo(f"graded this run:\n{g.to_string(index=False)}" if len(g) else "nothing newly graded")
    sbn = out.get("sandbox_new")
    if sbn is not None and len(sbn):
        typer.echo(f"sandbox (paper, not posted): {len(sbn)} new lane picks: "
                   + ", ".join(f"{lane} {n}" for lane, n in sbn.lane.value_counts().items()))
    if out.get("unmatched"):
        typer.echo(f"Kalshi events matching no FBS postseason game ({len(out['unmatched'])}, skipped, never guessed): "
                   + "; ".join(u["title"] for u in out["unmatched"][:8]))
    held = out.get("held")
    if held is not None and len(held):
        typer.echo("held, kickoff not confirmed by ESPN (priced again next run): "
                   + "; ".join(f"{r.game} ({r.status}{'' if pd.isna(r.diff_min) else f', {r.diff_min:+.0f} min'})"
                               for r in held.itertuples()))
    if out.get("no_kalshi_market"):
        typer.echo(f"upcoming games with no open Kalshi market ({len(out['no_kalshi_market'])}): "
                   + "; ".join(out["no_kalshi_market"][:10]))
    for w in out.get("warnings", []):
        typer.echo(f"WARN {w}")
    for e in out["errors"]:
        typer.echo(f"ERROR {e}")
    if out["errors"]:
        raise typer.Exit(1)


@app.command()
def health(season: int = typer.Option(2026, help="Season.")):
    """Health lights: inputs fresh, a run before every game day, kickoffs confirmed, every finished pick graded and
    every started pick's close read. Prints the lines and rewrites <season>/postseason/health.md."""
    from . import health as h

    post = config.ROOT / str(season) / "postseason"
    rows = h.check(_con(), season, post)
    h.write(rows, post / "health.md", pd.Timestamp.now(tz="UTC"))
    for r in rows:
        typer.echo(f"{r['status']:>7}  {r['check']}: {r['detail']}")


@app.command("venue-score")
def venue_score(season: int = typer.Option(2026, help="Season."),
                read: bool = typer.Option(False, help="The one read of R005, refused before the title game is final.")):
    """R005, the model against Kalshi's midpoint on every saved quote. Without --read: counts only (markets, games,
    how many disagree by 3 points, how many have settled), never an outcome."""
    from . import venue_score as vs

    con = _con()
    if not read:
        el = vs.eligible(vs.load_quotes(season=season), vs.kickoffs(con, season))
        c = vs.counts(el, vs.settlements(keep=set(vs.load_quotes(season=season).market_id)))
        typer.echo(f"R005, running, not read: {c['markets']} markets on {c['games']} games qualify; "
                   f"{c['disagree_markets']} markets on {c['disagree_games']} games disagree by 3 points or more; "
                   f"{c['settled_markets']} of those on {c['settled_games']} games have settled. Verdict: {c['verdict']}.")
        return
    out = vs.read(con, season)
    typer.echo(json.dumps({k: v for k, v in out.items() if k != "calibration"}, indent=2, default=str))
    typer.echo(out["calibration"].to_string(index=False))


@app.command("ledger-check")
def ledger_check():
    """Git only, no database: every live pick, sandbox pick and close is unchanged since its first commit, and
    every registered rule's text above its amendments is unchanged. Exits 1 on an error (CI runs this)."""
    from . import ledger_check as lc

    findings = lc.run(config.ROOT)
    for f in findings:
        typer.echo(f"{f['severity']:>7}  {f['check']} ({f['n']}): {f['detail']}" + (f" | {f['examples']}" if f["examples"] else ""))
    if any(f["severity"] == "error" for f in findings):
        raise typer.Exit(1)


@app.command("load-quotes")
def load_quotes():
    """Load the tracked quote files (data/quotes/) into venue_quotes; captures already there are skipped."""
    from . import gameday as gd

    typer.echo(f"loaded {gd.load_quotes(_con())} quotes")


@app.command()
def gaps(season: int = typer.Option(2026)):
    """Books vs Polymarket US at kickoff on every settled game: who was right, by size of gap
    (reports/gaps_<date>.md; pre-registered in cfbmodel.gaps)."""
    from . import gaps as gp
    from . import polymarket as pm
    from .fetch import Fetcher

    con = _con()
    df, unmatched = gp.history(con, season, Fetcher(con, min_interval=0.12))
    unmatched.to_csv(config.REPORTS_DIR / f"polymarket_unmatched_{season}.csv", index=False)
    d = df[df.p_book.notna()]
    tries = [{"rule": "live rule, app fee", "bets": gp.bets(d)},
             {"rule": "live rule, API fee", "bets": gp.bets(d, theta=pm.API_THETA)}]
    typer.echo(gp.accuracy(d).round(4).to_string(index=False))
    typer.echo(f"wrote {gp.write_report(df, unmatched, tries, gp.FINDINGS)}")


@app.command()
def check(season: int = typer.Option(...)):
    """Count, twins, blanks: data checks to run before the model (exits 1 on an error)."""
    from . import checks

    found = checks.run(_con(), season)
    if found.empty:
        typer.echo(f"{season}: every check passed")
        return
    typer.echo(found.to_string(index=False))
    if (found.severity == "error").any():
        raise typer.Exit(1)


@app.command()
def audit(season: int = typer.Option(...), github: bool = typer.Option(True, help="read GitHub's push times"),
          report: bool = typer.Option(True, help="write reports/audit_<date>.md")):
    """Leak and timing audit before a backtest or live record is trusted: twin games, stamps before
    kickoff (live picks by GitHub's push clock), walk-forward, and whether any input predicts what the
    close missed (reports/audit_<date>.md; exits 1 on an error)."""
    from . import audit as au

    s = config.settings()["backtest"]
    seasons = sorted(set(s["seasons"]) | {season})
    res = au.run(_con(), seasons, season, config.ROOT, config.ROOT / "data" / "models" / "params.json", github)
    typer.echo(res["findings"].drop(columns="examples").to_string(index=False))
    if report:
        path = au.write_report(res, config.REPORTS_DIR / f"audit_{pd.Timestamp.now(tz='UTC'):%Y-%m-%d}.md")
        typer.echo(f"wrote {path.relative_to(config.ROOT)}")
    if (res["findings"].severity == "error").any():
        raise typer.Exit(1)


@app.command()
def review(season: int = typer.Option(...), venues: bool = typer.Option(True, help="read venue settlements"),
           report: bool = typer.Option(True, help="write reports/review_<date>.md")):
    """Reviewer: recompute the README record from the rows, regrade every pick from the final score, and check
    each venue pick against the venue's own settlement (reports/review_<date>.md; exits 1 on a mismatch)."""
    from . import review as rv

    res = rv.run(_con(), season, config.ROOT, venues)
    typer.echo(res["findings"].drop(columns="examples").to_string(index=False))
    typer.echo(res["record"].to_string(index=False))
    if report:
        path = rv.write_report(res, config.REPORTS_DIR / f"review_{pd.Timestamp.now(tz='UTC'):%Y-%m-%d}.md")
        typer.echo(f"wrote {path.relative_to(config.ROOT)}")
    if (res["findings"].severity == "error").any():
        raise typer.Exit(1)


@app.command()
def grade():
    """Win chances graded like a forecast: walk-forward log loss and Brier next to baselines and the
    de-vigged closing moneyline (reports/grading_<date>.md)."""
    from . import grading

    con, cfg = _con(), BacktestConfig.from_settings()
    cfg.seasons = sorted(set(cfg.seasons) | {config.settings()["backtest"]["holdout_season"]})
    df = grading.win_prob_frame(con, cfg)
    typer.echo(grading.scores(df).round(4).to_string(index=False))
    typer.echo(f"wrote {grading.write_report(df)}")


@app.command()
def bracket(season: int = typer.Option(...), sims: int = typer.Option(200_000)):
    """College Football Playoff fair odds: simulate the bracket and compare with Kalshi's futures
    (<season>/postseason/playoff.md)."""
    from . import bracket as br
    from .weekly import load_production

    if season != 2026:
        raise typer.BadParameter("only the 2026-27 bracket is defined (cfbmodel.bracket.CFP_2026)")
    con = _con()
    params, _ = load_production()
    quotes = br.kalshi_futures()
    out, cmp = br.robust_compare(con, season, br.CFP_2026, params, quotes, n=sims)
    out["kalshi_games"] = br.kalshi_games(br.CFP_2026)
    from . import dashboard
    from . import kalshi as k
    from .publish import POST_DIR

    post_dir = config.ROOT / str(season) / POST_DIR
    try:
        bowls = k.price_open_contracts(con, BacktestConfig.from_settings(), season)
    except Exception as e:  # the dashboard still renders without the bowl board
        typer.echo(f"bowl contracts skipped: {e}")
        bowls = None
    posted_path = post_dir / "kalshi.csv"
    posted = pd.read_csv(posted_path, keep_default_na=False, na_values=[""]) if posted_path.exists() else None
    out["futures"] = br.post_futures(cmp, con, season, br.CFP_2026, post_dir / "futures.csv")
    dash = dashboard.write(dashboard.build_data(out, cmp, quotes, br.CFP_2026, bowls, posted, out["futures"]),
                           post_dir / "dashboard.html")
    typer.echo(f"wrote {dash}")
    path = config.ROOT / str(season) / "postseason" / "playoff.md"
    br.write_page(out, cmp, quotes, path)
    for t in sorted(out["sim"]["title"], key=lambda t: -out["sim"]["title"][t]):
        p = out["sim"]["title"][t]
        typer.echo(f"{t:12s} title {p:6.1%}  fair {br.fair_american(p)}")
    picks = cmp[cmp.pick] if len(cmp) else cmp
    typer.echo(picks[["market", "contract", "side", "price", "model", "ev"]].to_string(index=False) if len(picks)
               else "no Kalshi futures contract clears the bar")
    typer.echo(f"wrote {path}")


@app.command("backtest-totals")
def backtest_totals(distribution: str = typer.Option("best", help="normal | normal_linear_sigma | normal_shift | "
                                                     "frequency_weighted | best (by model.distribution_metric)")):
    """Totals (over/under): walk-forward backtest and report."""
    from . import totals

    cfg = BacktestConfig.from_settings()
    cfg.distribution = distribution
    typer.echo(f"wrote {totals.write_report(totals.run(_con(), cfg))}")


@app.command()
def fit(distribution: str = "best"):
    """Fit production parameters (distribution, weights, alpha) on all seasons."""
    from .weekly import fit_production

    typer.echo(json.dumps(fit_production(_con(), BacktestConfig.from_settings(), distribution), indent=2, default=float))


@app.command()
def week(season: int = typer.Option(...), week: int = typer.Option(...),
         book: list[str] = typer.Option(None, help="Repeatable. Default: betting.books in config/settings.yaml."),
         all_rows: bool = typer.Option(False, "--all", help="Show every side, not only bets that pass the EV bar.")):
    """Phase 6: print and save the bet card for a week, shopping your books for the best price."""
    from .weekly import bet_card, load_production, write_card

    params, dist = load_production()
    card = bet_card(_con(), season, week, params, dist, book or None)
    if card.empty:
        typer.echo("no games with market lines for that week")
        raise typer.Exit(1)
    path = write_card(card, season, week)
    card = card[card.status == "upcoming"]
    show = card if all_rows else card[card.stake_units > 0]
    cols = ["game", "side", "priced_at", "line", "price", "model_margin", "mkt_margin", "p_win", "p_push", "ev",
            "fair_odds", "stake_units"]
    typer.echo(show[cols].to_string(index=False) if len(show) else "no bets pass the EV threshold")
    typer.echo(f"\nfull card: {path}")


@line_app.command("set")
def line_set(game_id: int, book: str = typer.Option(..., help="fanduel | draftkings | fanatics | pinnacle | circa"),
             spread: float = typer.Option(..., help="Home spread."),
             price_home: Optional[float] = None, price_away: Optional[float] = None,
             snapshot: str = typer.Option("bet", help="bet | close")):
    """Record a line by hand (e.g. from a public odds screen)."""
    from .market import set_line

    set_line(_con(), game_id, book, snapshot, spread, price_home, price_away)
    typer.echo("saved")


@app.command("log-bet")
def log_bet(game_id: int, side: str = typer.Option(..., help="home | away"),
            line: float = typer.Option(..., help="Spread for the side you bet."),
            price: float = typer.Option(-110), stake: float = typer.Option(..., help="Units."),
            book: Optional[str] = None, model_margin: Optional[float] = None):
    """Phase 7: record a bet you actually placed."""
    from .tracking import log_bet as _log
    from .weekly import load_production

    try:
        _, dist = load_production()
    except RuntimeError:
        dist = None
    typer.echo(f"bet_id {_log(_con(), game_id, side, line, price, stake, book, model_margin, dist)}")


@app.command()
def settle():
    """Fill closing lines, CLV and results for open bets."""
    from .tracking import settle as _settle, summary
    from .weekly import load_production

    con = _con()
    _, dist = load_production()
    typer.echo(f"settled {_settle(con, dist)}")
    typer.echo(json.dumps(summary(con), indent=2, default=float))


@app.command("ingest-csc")
def ingest_csc(fresh: bool = typer.Option(False, help="Take new snapshots of the live pages."),
               from_archive: bool = typer.Option(False, "--from-archive",
                                                 help="Rebuild from data/csc/releases/ without the network.")):
    """College Sports Commission NIL Go and revenue-share percentiles: store, check, export."""
    from .reports import csc_report
    from .sources import csc

    con = _con()
    if from_archive:
        results = csc.ingest_archive(con)
    else:
        from .fetch import Fetcher

        results = csc.ingest(con, Fetcher(con), fresh=fresh)
    for r in results:
        typer.echo(f"{r['report']:14s} release {r['release']}  {'NEW' if r['new'] else 'unchanged':9s} "
                   f"{r['cohorts']} cohorts, {r['rows']} cells  {r['archive']}")
    issues = [i for r in results for i in r["issues"]] + csc.check(con.execute("SELECT * FROM csc_latest").df())
    csv, report = csc.export_latest(con), csc_report(con, issues)
    errors = sum(i["severity"] == "error" for i in issues)
    typer.echo(f"{len(issues)} issues, {errors} errors\n{csv}\n{report}")
    if errors:
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
