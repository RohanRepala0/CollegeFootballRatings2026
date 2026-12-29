"""Which postseason games are priced from the market alone.

rules/R002_bowl_ratings_spreads.md and rules/R003_bowl_ratings_totals.md, registered and run once on
2026-12-29 (reports/bowl_ratings_2026-12-29.md): in non-playoff bowl games, SP+ and FEI showed no edge
against the closing spread or total (opt-outs, portal departures and coaching changes make season-long
ratings stale), so the action fixed in those files applies. Non-playoff bowl spreads and totals are priced
from the market alone, with the ratings weight at zero. Playoff games and the regular season are unchanged.

A postseason game whose CFBD note is missing cannot be classed; it is priced from the market alone too,
the side that cannot post a pick resting on a stale rating.
"""

from __future__ import annotations

import duckdb


def is_playoff(note: str | None) -> bool:
    n = (note or "").strip().lower()
    return "playoff" in n or n.startswith("cfp") or "national championship" in n


def market_only_ids(con: duckdb.DuckDBPyConnection, season: int, season_type: str,
                    notes: dict[int, str] | None = None) -> set[int]:
    """Game ids priced from the market alone: every postseason game that is not a playoff game."""
    if season_type != "postseason":
        return set()
    if notes is None:
        # publish imports the pricing modules, so this import stays here rather than at the top
        from .publish import game_notes

        notes = game_notes(con, season)
    ids = con.execute("SELECT game_id FROM games WHERE season = ? AND season_type = 'postseason'",
                      [season]).fetchall()
    return {int(g) for (g,) in ids if not (notes.get(int(g)) and is_playoff(notes[int(g)]))}
