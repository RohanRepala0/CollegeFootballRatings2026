"""The record is append-only: changed live rows and edited rule text are caught from git history."""

import subprocess

from cfbmodel import ledger_check as lc

HEAD = "season,game_id,ticker,side,posted_at,market,contract,strike,bet,ask,cost,model,ev,kickoff,status,result\n"


def _git(root, *a):
    subprocess.run(["git", "-C", str(root), *a], check=True, capture_output=True)


def _repo(tmp_path):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@example.com")
    _git(tmp_path, "config", "user.name", "t")
    (tmp_path / "2026" / "postseason").mkdir(parents=True)
    (tmp_path / "rules").mkdir()
    return tmp_path


def _commit(root, msg):
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", msg)


def test_grading_is_allowed_but_a_changed_price_is_not(tmp_path):
    root = _repo(tmp_path)
    f = root / "2026" / "postseason" / "kalshi.csv"
    f.write_text(HEAD + "2026,1,T-A,yes,2026-12-29T13:42Z,total,Over 50.5,50.5,Over 50.5,0.30,0.3147,0.35,0.11,"
                        "2027-01-02T01:00Z,posted,\n")
    _commit(root, "post")
    f.write_text(f.read_text().replace(",posted,\n", ",posted,win\n").replace("0.30,", "0.3,"))   # graded; 0.3 == 0.30
    _commit(root, "grade")
    assert lc.frozen_rows(root, "2026/postseason/kalshi.csv") == []
    f.write_text(f.read_text().replace("0.3,0.3147", "0.25,0.2647"))
    faults = lc.frozen_rows(root, "2026/postseason/kalshi.csv")
    assert {x["field"] for x in faults} == {"ask", "cost"} and all(x["live"] for x in faults)


def test_rule_text_above_amendments_is_fixed(tmp_path):
    root = _repo(tmp_path)
    r = root / "rules" / "R009_x.md"
    (root / "rules" / "README.md").write_text("index\n")
    r.write_text("# R009\n\nThe idea.\n\n## Amendments\n\n(none)\n")
    _commit(root, "register")
    r.write_text("# R009\n\nThe idea.\n\n## Amendments\n\n2026-12-30: a dated change.\n")
    (root / "rules" / "README.md").write_text("index, status updated\n")
    assert lc.rule_text(root) == []
    r.write_text("# R009\n\nA quietly better idea.\n\n## Amendments\n\n(none)\n")
    assert [x["file"] for x in lc.rule_text(root)] == ["rules/R009_x.md"]
