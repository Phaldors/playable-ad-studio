"""Tamper-evident decision log: every line of `decisions.jsonl` carries the hash of the line before it.

What this gives: if someone edits, deletes or reorders a recorded decision afterwards, `verify` reports the first line that no longer fits.
What it does NOT give: protection against someone who rewrites the whole file and recomputes every hash, and no identity (there is still one local user;
see ROADMAP "Identity and roles"). It is evidence of change, not access control.

Format of a chained line: the usual record plus `"prev"` (hash of the previous line, or of all older bytes for the first chained line) and `"hash"`
(sha256 of the record with `prev` and without `hash`, keys sorted). Lines written before this module existed have neither; they stay valid and are
covered by the first chained line's `prev`.
"""
from __future__ import annotations

import hashlib
import json
import sys
import threading
from pathlib import Path

try:
    import fcntl
except ImportError:      # Windows: the in-process lock still protects one server
    fcntl = None

_LOCK = threading.Lock()


def _digest(record: dict) -> str:
    body = {k: v for k, v in record.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def _tail_hash(raw: bytes) -> str:
    """`prev` for the next line: the last chained line's hash, or a hash of all bytes if the file has only old lines."""
    lines = [x for x in raw.decode("utf-8", "replace").splitlines() if x.strip()]
    if lines:
        try:
            last = json.loads(lines[-1])
            if isinstance(last, dict) and "hash" in last:
                return last["hash"]
        except json.JSONDecodeError:
            pass
    return hashlib.sha256(raw).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []


def latest_decisions(run_dir: Path) -> dict[str, dict]:
    """The last decision for each variant; earlier ones stay in the file as history."""
    return {r["variant"]: r for r in read_jsonl(run_dir / "decisions.jsonl")}


def pending_revisions(run_dir: Path) -> list[dict]:
    """Variants whose latest decision is 'revize' with a request that has not been processed yet."""
    done = {(r["variant"], r["decision_ts"]) for r in read_jsonl(run_dir / "revisions.jsonl")}
    return [r for r in latest_decisions(run_dir).values()
            if r["decision"] == "revize" and r.get("revise_request", "").strip() and (r["variant"], r["ts"]) not in done]


def append(path: Path | str, record: dict) -> dict:
    """Appends `record` as one chained line and returns the stored record."""
    path = Path(path)
    with _LOCK, path.open("a+b") as fh:
        if fcntl:
            fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            fh.seek(0)
            raw = fh.read()
            if raw and not raw.endswith(b"\n"):
                raw += b"\n"
                fh.write(b"\n")
            row = {k: v for k, v in record.items() if k not in ("prev", "hash")}
            row["prev"] = _tail_hash(raw) if raw else "genesis"
            row["hash"] = _digest(row)
            fh.write((json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8"))
            fh.flush()
        finally:
            if fcntl:
                fcntl.flock(fh, fcntl.LOCK_UN)
    return row


def verify(path: Path | str) -> dict:
    """Checks the chain. Returns {ok, lines, chained, legacy, first_bad: line number or None, reason}."""
    path = Path(path)
    if not path.exists():
        return {"ok": True, "lines": 0, "chained": 0, "legacy": 0, "first_bad": None, "reason": ""}
    raw = path.read_bytes()
    out = {"ok": True, "lines": 0, "chained": 0, "legacy": 0, "first_bad": None, "reason": ""}
    prev, seen_chain, offset = None, False, 0
    for n, ln in enumerate(raw.split(b"\n"), 1):
        start, offset = offset, offset + len(ln) + 1
        if not ln.strip():
            continue
        out["lines"] += 1

        def bad(why):
            out.update(ok=False, first_bad=n, reason=why)
            return out
        try:
            r = json.loads(ln)
        except json.JSONDecodeError:
            return bad("line is not valid JSON")
        if not isinstance(r, dict):
            return bad("line is not a record")
        if "hash" not in r:
            if seen_chain:
                return bad("an unchained line after the chain started")
            out["legacy"] += 1
            continue
        out["chained"] += 1
        expect_prev = prev if seen_chain else ("genesis" if start == 0 else hashlib.sha256(raw[:start]).hexdigest())
        if r.get("prev") != expect_prev:
            return bad("line before this one was changed, removed or reordered")
        if _digest(r) != r["hash"]:
            return bad("this line was edited")
        prev, seen_chain = r["hash"], True
    return out


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: python -m studio.ledger runs/<run>   (or a decisions.jsonl path)")
    p = Path(sys.argv[1])
    p = p / "decisions.jsonl" if p.is_dir() else p
    r = verify(p)
    print(f"{p}: {r['lines']} lines ({r['chained']} chained, {r['legacy']} written before the chain) -> " + ("OK" if r["ok"] else f"BROKEN at line {r['first_bad']}: {r['reason']}"))
    raise SystemExit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
