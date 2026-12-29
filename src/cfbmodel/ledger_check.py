"""The record is append-only: a check that reads git, not the database, so it runs anywhere (CI included).

1. Frozen rows. A posted pick, a sandbox pick or a closing price is written once and only graded after that.
   For every tracked pick file, each row's frozen fields are taken from the first commit that holds the row
   and compared with the file as it stands. A row that changed, or that disappeared, is an error.
2. Registered rules. A rule file's text above "## Amendments" is fixed at the commit that registers it; later
   changes are dated amendments below that line. Any edit above it is an error.

Numbers are compared as numbers (0.3 and 0.30 are the same price). Adapted from aliu2298/edge-machine, whose
ledgers are append-only and whose allow-lists are fingerprinted so an edit after registration is caught
(credited in `docs/PROCESS.md`).
"""

from __future__ import annotations

import io
import subprocess
from pathlib import Path

import pandas as pd

# file name -> (key columns, frozen columns). Columns missing from an old version are skipped for it.
FROZEN = {
    "kalshi.csv": (["game_id", "ticker", "side", "posted_at"],
                   ["market", "contract", "strike", "bet", "ask", "cost", "model", "ev", "kickoff", "status"]),
    "polymarket.csv": (["game_id", "ticker", "side", "posted_at"],
                       ["market", "contract", "bet", "ask", "cost", "model", "ev", "kickoff", "status"]),
    "sandbox.csv": (["lane", "game_id", "family"], ["ticker", "side", "bet", "ask", "cost", "model", "ev", "logged_at"]),
    "closes.csv": (["venue", "market_id", "side"], ["close", "close_ask", "yes_bid", "yes_ask", "close_at", "status"]),
    "bets.csv": (["game_id", "rule", "market", "side"], ["line", "price", "pick", "ev", "posted_at", "status"]),
    "futures.csv": (["market", "contract", "side", "posted_at"], ["bet", "price", "cost", "model", "ev", "status"]),
}
AMENDMENTS = "## Amendments"


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True).stdout


def _same(a, b) -> bool:
    if pd.isna(a) and pd.isna(b):
        return True
    try:
        return abs(float(a) - float(b)) < 1e-9
    except (TypeError, ValueError):
        return str(a) == str(b)


def _read(text: str) -> pd.DataFrame:
    return pd.read_csv(io.StringIO(text), keep_default_na=False, na_values=[""], dtype=str)


def tracked_pick_files(root: Path) -> list[str]:
    out = _git(root, "ls-files").split()
    return sorted(f for f in out if f.split("/")[-1] in FROZEN and f[:4].isdigit())


def frozen_rows(root: Path, rel: str) -> list[dict]:
    """Rows of one tracked file whose frozen fields differ from the commit that first held them, or are gone."""
    keys, cols = FROZEN[rel.split("/")[-1]]
    shas = _git(root, "log", "--format=%H", "--reverse", "--", rel).split()
    first: dict[tuple, tuple[str, dict]] = {}
    for sha in shas:
        try:
            df = _read(_git(root, "show", f"{sha}:{rel}"))
        except subprocess.CalledProcessError:
            continue                                     # the file was deleted at this commit
        if not set(keys) <= set(df.columns):
            continue
        for r in df.to_dict("records"):
            k = tuple(r[c] for c in keys)
            if k not in first:
                first[k] = (sha, {c: r[c] for c in cols if c in r})
    path = root / rel
    now = _read(path.read_text()) if path.exists() else pd.DataFrame(columns=keys + cols)
    current = {tuple(r[c] for c in keys): r for r in now.to_dict("records")} if set(keys) <= set(now.columns) else {}
    faults = []
    for k, (sha, vals) in first.items():
        live = vals.get("status", "posted") != "backfilled"     # backtest rows are rebuilt with the walk-forward
        if k not in current:
            faults.append({"file": rel, "key": k, "field": "(row)", "first": "present", "now": "gone", "commit": sha[:8],
                           "live": live})
            continue
        for c, v in vals.items():
            if c in current[k] and not _same(v, current[k][c]):
                faults.append({"file": rel, "key": k, "field": c, "first": v, "now": current[k][c], "commit": sha[:8],
                               "live": live})
    return faults


def _is_rule(rel: str) -> bool:
    name = rel.split("/")[-1]
    return name[:1] == "R" and name[1:4].isdigit() and name.endswith(".md")


def rule_text(root: Path) -> list[dict]:
    """Rule files whose text above '## Amendments' differs from the commit that registered them."""
    faults = []
    for rel in sorted(f for f in _git(root, "ls-files", "rules").split() if _is_rule(f)):
        shas = _git(root, "log", "--format=%H", "--reverse", "--", rel).split()
        if not shas:
            continue
        registered = _git(root, "show", f"{shas[0]}:{rel}").split(AMENDMENTS)[0]
        now = (root / rel).read_text().split(AMENDMENTS)[0] if (root / rel).exists() else ""
        if registered.rstrip() != now.rstrip():
            faults.append({"file": rel, "commit": shas[0][:8]})
    return faults


def run(root: Path) -> list[dict]:
    """Findings in `cfb audit`'s shape."""
    def finding(check, severity, n, detail, examples=""):
        return {"check": check, "severity": severity, "n": n, "detail": detail, "examples": examples}

    out = []
    files = tracked_pick_files(root)
    allf = [f for rel in files for f in frozen_rows(root, rel)]
    faults = [f for f in allf if f["live"]]
    if faults:
        out.append(finding("posted rows changed", "error", len(faults),
                           "a frozen field of a live pick, sandbox pick or close differs from the commit that first "
                           "held the row, or the row is gone",
                           "; ".join(f"{f['file']} {'/'.join(map(str, f['key']))} {f['field']}: {f['first']} -> {f['now']}"
                                     for f in faults[:5])))
    else:
        out.append(finding("posted rows never changed", "clean", len(files),
                           f"every frozen field of every live pick, sandbox pick and close, in {len(files)} tracked "
                           "files, matches the commit that first held the row"))
    back = [f for f in allf if not f["live"]]
    if back:
        rows = {(f["file"], f["key"]) for f in back}
        gone = sum(f["field"] == "(row)" for f in back)
        out.append(finding("backtest rows rebuilt", "info", len(rows),
                           f"backtest (backfilled) rows whose EV or stamp changed since first written, {gone} removed: "
                           "re-running the walk-forward rewrites them (as on Dec 10, 2026, when opening-weekend games "
                           "were recovered). No live pick is among them",
                           "; ".join(sorted({f['file'] for f in back})[:5])))
    rf = rule_text(root)
    if rf:
        out.append(finding("registered rule edited", "error", len(rf),
                           "text above '## Amendments' differs from the registering commit",
                           "; ".join(f"{f['file']} (registered {f['commit']})" for f in rf)))
    else:
        n = len([f for f in _git(root, "ls-files", "rules").split() if _is_rule(f)])
        out.append(finding("registered rules unedited", "clean", n,
                           "every rule file's text above its amendments matches its registering commit"))
    return out
