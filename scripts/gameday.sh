#!/usr/bin/env bash
# One game-day run, scheduled before the first kickoff and mid-afternoon on game days through the
# title game: refresh scores, lines and projections, check the data, then price Kalshi and
# Polymarket US once, post frozen picks, grade what finished and save every quote (cfb gameday).
# Then the reviewer (cfb review: the README record recomputed from the rows, every grade redone from the
# score and checked against Kalshi's and Polymarket US's own settlement) and the leak and timing audit
# (cfb audit: every live pick pushed to GitHub before kickoff, no input that knows the result).
# A machine without the database rebuilds it first (data/ is not in git).
set -euo pipefail
cd "$(dirname "$0")/.."
season=${1:-2026}
[ -f data/cfb.duckdb ] || scripts/rebuild_db.sh
uv run cfb backfill-cfbd --season "$season" --fresh
uv run cfb ingest-sp --season "$season" --download || echo "WARN: SP+ refresh failed; using the last sheet"
uv run cfb ingest-bcf --season "$season" --fresh || echo "WARN: BCF Toys refresh failed; using the last page"
uv run cfb check --season "$season"
status=0
uv run cfb gameday --season "$season" || status=$?
uv run cfb review --season "$season" --no-report || { echo "REVIEW FAILED: a grade or the record does not check out"; status=2; }
uv run cfb audit --season "$season" --no-report || { echo "AUDIT FAILED: a leak or a late pick"; status=2; }
exit "$status"
