"""Tamper-evident decision log (studio/ledger.py)."""
import json
import threading

from studio import ledger


def _rows(p):
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]


def test_chain_verifies_and_first_line_is_genesis(tmp_path):
    p = tmp_path / "decisions.jsonl"
    for i in range(3):
        ledger.append(p, {"variant": f"v0{i}", "decision": "kabul"})
    rows = _rows(p)
    assert rows[0]["prev"] == "genesis" and rows[1]["prev"] == rows[0]["hash"] and rows[2]["prev"] == rows[1]["hash"]
    r = ledger.verify(p)
    assert r["ok"] and r["chained"] == 3 and r["legacy"] == 0


def test_editing_removing_or_reordering_a_line_is_found(tmp_path):
    p = tmp_path / "decisions.jsonl"
    for i in range(4):
        ledger.append(p, {"variant": f"v0{i}", "decision": "ret"})
    lines = p.read_text().splitlines()
    edited = list(lines)
    edited[1] = edited[1].replace('"ret"', '"kabul"')
    p.write_text("\n".join(edited) + "\n")
    assert ledger.verify(p)["first_bad"] == 2 and "edited" in ledger.verify(p)["reason"]
    p.write_text("\n".join(lines[:1] + lines[2:]) + "\n")                        # a line removed
    assert ledger.verify(p)["first_bad"] == 2
    p.write_text("\n".join([lines[0], lines[2], lines[1], lines[3]]) + "\n")      # reordered
    assert not ledger.verify(p)["ok"]
    p.write_text("\n".join(lines[:3]) + "\n")                                      # last line removed: chain still valid (a known limit)
    assert ledger.verify(p)["ok"]


def test_old_unchained_lines_stay_valid_but_are_covered(tmp_path):
    p = tmp_path / "decisions.jsonl"
    p.write_text(json.dumps({"variant": "v00", "decision": "revize"}) + "\n" + json.dumps({"variant": "v01", "decision": "ret"}) + "\n")
    ledger.append(p, {"variant": "v02", "decision": "kabul"})
    r = ledger.verify(p)
    assert r["ok"] and r["legacy"] == 2 and r["chained"] == 1
    p.write_text(p.read_text().replace("revize", "kabul", 1))                      # tampering with an OLD line breaks the first chained line
    assert not ledger.verify(p)["ok"]
    ledger.append(p, {"variant": "v03", "decision": "ret"})                         # appending after a broken file does not hide it
    assert not ledger.verify(p)["ok"]


def test_missing_file_and_unchained_line_after_chain(tmp_path):
    assert ledger.verify(tmp_path / "none.jsonl")["ok"]
    p = tmp_path / "d.jsonl"
    ledger.append(p, {"variant": "v00", "decision": "kabul"})
    with p.open("a") as f:
        f.write(json.dumps({"variant": "v01", "decision": "kabul"}) + "\n")
    assert ledger.verify(p)["first_bad"] == 2


def test_parallel_appends_keep_one_valid_chain(tmp_path):
    p = tmp_path / "d.jsonl"
    ts = [threading.Thread(target=lambda i=i: ledger.append(p, {"variant": f"v{i:02d}", "decision": "kabul"})) for i in range(20)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    r = ledger.verify(p)
    assert r["ok"] and r["chained"] == 20
