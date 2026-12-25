"""Data checks to run before the model: count, look for twins, look for blanks.

From Carson Szeder's "first NFL model" guide (page 04, "Make it update itself"): a pipeline gets,
checks, saves and writes down, and the checking is the part people regret skipping. Count (a team
with too few games means games are missing), look for twins (the same game twice quietly doubles its
weight), look for blanks (a missing score must stop the run, never turn into a zero).

`run` returns one row per problem; `severity` "error" means a model run on this data would be wrong
(the CLI exits non-zero), "warn" means look before trusting it.
"""

from __future__ import annotations

import duckdb
import pandas as pd

MIN_GAMES = 11          # an FBS team plays 12 regular-season games (13 with a Hawaii trip)
LATE = "8 hours"        # a game this long past kickoff should have a final score
RECENT = "14 days"      # a blank older than this is normally a cancelled game, not a stale feed
MIN_LINE_SHARE = 0.80   # share of finished FBS-vs-FBS games in a week with a closing spread
MAX_SPREAD = 70.0


def _rows(con, sql: str, params: list) -> pd.DataFrame:
    return con.execute(sql, params).df()


def run(con: duckdb.DuckDBPyConnection, season: int, now: pd.Timestamp | None = None) -> pd.DataFrame:
    now = pd.Timestamp(now or pd.Timestamp.now(tz="UTC"))
    out: list[dict] = []

    def add(check, severity, df, detail):
        if len(df):
            out.append({"check": check, "severity": severity, "n": len(df),
                        "detail": detail, "examples": "; ".join(df.head(5).astype(str).agg(" ".join, axis=1))})

    # blanks: a finished game with no score, or a 0-0 final (college games cannot end tied). A recent
    # blank means the scores were not refreshed (error); an old one is normally a cancelled game, such
    # as Liberty-App State in 2024's Hurricane Helene week (warn, so it is still seen).
    blanks = _rows(con, f"""
        SELECT game_id, away_team, home_team, start_date,
               start_date >= ?::TIMESTAMPTZ - INTERVAL '{RECENT}' AS recent FROM games
        WHERE season = ? AND start_date < ?::TIMESTAMPTZ - INTERVAL '{LATE}'
          AND (home_points IS NULL OR away_points IS NULL)
          AND home_division = 'fbs' AND away_division = 'fbs'""", [now, season, now])
    add("blank score", "error", blanks[blanks.recent].drop(columns="recent"),
        f"FBS-vs-FBS games {LATE} to {RECENT} past kickoff with no final score: refresh scores")
    add("blank score (old)", "warn", blanks[~blanks.recent].drop(columns="recent"),
        f"FBS-vs-FBS games over {RECENT} past kickoff with no score, normally cancelled")
    zeros = _rows(con, """
        SELECT game_id, away_team, home_team,
               coalesce(home_division = 'fbs' OR away_division = 'fbs', false) AS fbs FROM games
        WHERE season = ? AND home_points = 0 AND away_points = 0""", [season])
    add("0-0 final", "error", zeros[zeros.fbs].drop(columns="fbs"),
        "an FBS game with a 0-0 final: a missing score stored as zeros")
    add("0-0 final (no FBS team)", "warn", zeros[~zeros.fbs].drop(columns="fbs"),
        "non-FBS games stored 0-0, normally cancellations or forfeits; the model never sees them")
    add("no kickoff time", "warn", _rows(con, """
        SELECT game_id, away_team, home_team FROM games WHERE season = ? AND start_date IS NULL""", [season]),
        "games with no start time cannot be ordered, so walk-forward cannot place them")

    # twins: the same matchup on the same day under two game ids (an error when an FBS team plays in it,
    # since the model would count that game twice)
    twins = _rows(con, """
        SELECT list(game_id) AS ids, any_value(away_team) AS away, any_value(home_team) AS home,
               CAST(start_date AS DATE) AS day,
               coalesce(bool_or(home_division = 'fbs' OR away_division = 'fbs'), false) AS fbs
        FROM games WHERE season = ?
        GROUP BY least(home_id, away_id), greatest(home_id, away_id), CAST(start_date AS DATE)
        HAVING count(*) > 1""", [season])
    add("twin game", "error", twins[twins.fbs].drop(columns="fbs"),
        "an FBS game stored twice: the same two teams on the same day under more than one game id")
    add("twin game (no FBS team)", "warn", twins[~twins.fbs].drop(columns="fbs"),
        "a non-FBS game stored twice; the model never sees it, but the source should be told")
    add("twin line rows", "warn", _rows(con, """
        SELECT game_id, provider, snapshot, count(*) AS rows FROM lines
        JOIN games USING (game_id) WHERE season = ?
        GROUP BY game_id, provider, snapshot, fetched_at HAVING count(*) > 1""", [season]),
        "more than one line row per game, provider, snapshot and fetch time")

    # count: a finished regular season where an FBS team has too few games
    regular_done = con.execute("""SELECT count(*) = 0 FROM games WHERE season = ? AND season_type = 'regular'
                                  AND start_date >= ?::TIMESTAMPTZ""", [season, now]).fetchone()[0]
    if regular_done:
        add("too few games", "warn", _rows(con, f"""
            WITH t AS (SELECT home_id AS team_id, home_team AS team FROM games
                       WHERE season = ? AND season_type = 'regular' AND home_division = 'fbs'
                       UNION ALL
                       SELECT away_id, away_team FROM games
                       WHERE season = ? AND season_type = 'regular' AND away_division = 'fbs')
            SELECT team, count(*) AS games FROM t GROUP BY team HAVING count(*) < {MIN_GAMES}
            ORDER BY games""", [season, season]),
            f"FBS teams with fewer than {MIN_GAMES} regular-season games in a finished season")

    # lines: weeks where the closing spread is missing for many finished games, and impossible spreads
    add("thin line coverage", "warn", _rows(con, f"""
        WITH g AS (SELECT game_id, week, season_type FROM games
                   WHERE season = ? AND home_points IS NOT NULL
                     AND home_division = 'fbs' AND away_division = 'fbs'),
             l AS (SELECT DISTINCT game_id FROM lines WHERE snapshot = 'close' AND provider LIKE 'cfbd:%'
                                                        AND home_spread IS NOT NULL)
        SELECT season_type, week, count(*) AS games, count(l.game_id) AS with_line,
               round(count(l.game_id) / count(*), 2) AS share
        FROM g LEFT JOIN l USING (game_id) GROUP BY season_type, week
        HAVING count(l.game_id) < {MIN_LINE_SHARE} * count(*) ORDER BY season_type, week""", [season]),
        f"weeks where under {MIN_LINE_SHARE:.0%} of finished FBS-vs-FBS games have a closing spread")
    add("impossible spread", "error", _rows(con, f"""
        SELECT game_id, provider, home_spread FROM lines JOIN games USING (game_id)
        WHERE season = ? AND abs(home_spread) > {MAX_SPREAD}""", [season]),
        f"spreads beyond {MAX_SPREAD:.0f} points")
    add("orphan lines", "warn", _rows(con, """
        SELECT DISTINCT l.game_id FROM lines l LEFT JOIN games g USING (game_id) WHERE g.game_id IS NULL""", []),
        "line rows whose game is not in the games table")

    return pd.DataFrame(out, columns=["check", "severity", "n", "detail", "examples"])
