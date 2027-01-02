#!/usr/bin/env bash
# Rebuild data/cfb.duckdb from the sources on a machine without it (the database is not in git):
# about 30 CFBD calls and a few minutes. The fitted model (data/models/), posted picks (season
# folders) and saved quotes (data/quotes/) are in git, so a rebuilt machine posts with the same model.
set -euo pipefail
cd "$(dirname "$0")/.."
uv sync -q
uv run cfb init-db
uv run cfb backfill-cfbd
for s in 2021 2022 2023 2024 2025 2026; do uv run cfb ingest-sp --season "$s" --download; done
for s in 2022 2023 2024 2025 2026; do uv run cfb ingest-bcf --season "$s" --fresh; done
[ -f data/models/params.json ] || uv run cfb fit    # the production fit is versioned in git
uv run cfb load-quotes
