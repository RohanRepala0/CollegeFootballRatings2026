"""R002/R003: count the bowl sample from the ratings-close gaps alone, before any outcome is read.

Run: uv run python scripts/research/r002_r003_count_sample.py
"""
import duckdb, numpy as np, pandas as pd
from cfbmodel import publish
from cfbmodel.blend import point_in_time_projections, source_matrix
from cfbmodel.market import retail_consensus
from cfbmodel.totals import consensus_total
from cfbmodel.audit import twins_by_result, dedupe
con = duckdb.connect("data/cfb.duckdb", read_only=True)
rows = []
for s in range(2021, 2027):
    notes = publish.game_notes(con, s)
    g = con.execute(f"""SELECT * FROM games WHERE season={s} AND season_type='postseason'
                        AND home_division='fbs' AND away_division='fbs'""").df()
    g["note"] = g.game_id.map(lambda x: notes.get(int(x), ""))
    rows.append(g)
g = pd.concat(rows)
low = g.note.str.lower()
g["cfp"] = low.str.contains("playoff") | low.str.startswith("cfp") | low.str.contains("national championship")
print("postseason FBS games", len(g), "| CFP", int(g.cfp.sum()), "| non-neutral non-CFP", int((~g.cfp & ~g.neutral_site).sum()))
b = g[~g.cfp & g.neutral_site]
close = retail_consensus(con, "close")[["game_id", "mkt_margin"]]
ct = consensus_total(con, "close")[["game_id", "mkt_total"]]
proj = point_in_time_projections(con, b, log=False)
m = source_matrix(proj, b)
t = proj.dropna(subset=["exp_total"]).pivot_table(index="game_id", columns="source", values="exp_total", aggfunc="last")
b = b.merge(close, on="game_id", how="left").merge(ct, on="game_id", how="left")
b["r_margin"] = b.game_id.map(m.mean(axis=1)); b["r_total"] = b.game_id.map(t.mean(axis=1))
b["gap_m"] = b.r_margin - b.mkt_margin; b["gap_t"] = b.r_total - b.mkt_total
print("sources:", list(m.columns), list(t.columns))
for s, x in b.groupby("season"):
    print(s, "bowls", len(x), "| spread: have both", int(x.gap_m.notna().sum()), "|gap|>=2:", int((x.gap_m.abs() >= 2).sum()),
          "| total: have both", int(x.gap_t.notna().sum()), "|gap|>=2:", int((x.gap_t.abs() >= 2).sum()))
e = b[b.season <= 2025]
for k in ("gap_m", "gap_t"):
    a = e[k].abs().dropna()
    print(k, "2021-2025 n", len(a), "quantiles |gap|", a.quantile([.25, .5, .75, .9]).round(1).to_dict(),
          ">=1:", int((a >= 1).sum()), ">=2:", int((a >= 2).sum()), ">=3:", int((a >= 3).sum()))
