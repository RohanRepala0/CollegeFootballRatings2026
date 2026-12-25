#!/usr/bin/env bash
# One game-day run, scheduled before the first kickoff and mid-afternoon on game days through the
# title game: refresh scores, lines and projections, check the data, then price Kalshi and
# Polymarket US once, post frozen picks, grade what finished and save every quote (cfb gameday).
# A machine without the database rebuilds it first (data/ is not in git).
set -euo pipefail
cd "$(dirname "$0")/.."
season=${1:-2026}
[ -f data/cfb.duckdb ] || scripts/rebuild_db.sh
uv run cfb backfill-cfbd --season "$season" --fresh
uv run cfb ingest-sp --season "$season" --download || echo "WARN: SP+ refresh failed; using the last sheet"
uv run cfb ingest-bcf --season "$season" --fresh || echo "WARN: BCF Toys refresh failed; using the last page"
uv run cfb check --season "$season"
uv run cfb gameday --season "$season"
