"""SQL-backed AI Evaluation & Production Analytics for PlayableAdStudio.

Ingests runs/*/manifest.json and runs/*/decisions.jsonl into an in-memory SQLite
analytical warehouse (tables: runs, variants, decisions) and computes KPIs,
Vision Judge vs. Human agreement metrics (Precision / Recall / F1), gate failure
breakdowns, module performance, and A/B axis win rates using SQL (CTEs + window
functions). Also exposes a safe read-only SQL query runner for ad-hoc exploration.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import random
import re
import sqlite3
from pathlib import Path

SCHEMA_SQL = """
CREATE TABLE runs (
    run_id TEXT PRIMARY KEY,
    game_name TEXT,
    module TEXT,
    status TEXT,
    sec REAL,
    asset_pack TEXT,
    model TEXT,
    created_ts REAL
);
CREATE TABLE variants (
    run_id TEXT,
    variant_id TEXT,
    ok INTEGER,
    axes TEXT,
    size_kb REAL,
    failed_gates TEXT,
    hook_match TEXT,
    brand_hits INTEGER,
    judge_model TEXT,
    PRIMARY KEY (run_id, variant_id)
);
CREATE TABLE decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT,
    variant_id TEXT,
    ts TEXT,
    decision TEXT,
    unsure INTEGER,
    ms INTEGER,
    warned INTEGER,
    hook_match TEXT
);
CREATE TABLE dim_networks (
    network_id TEXT PRIMARY KEY,
    name TEXT,
    format TEXT,
    base_cpm_usd REAL
);
CREATE TABLE dim_creatives (
    creative_id TEXT PRIMARY KEY,
    run_id TEXT,
    variant_id TEXT,
    game_name TEXT,
    module TEXT,
    style TEXT,
    scene TEXT,
    hook TEXT,
    ok INTEGER
);
CREATE TABLE fact_ad_events (
    creative_id TEXT,
    network_id TEXT,
    impressions INTEGER,
    clicks INTEGER,
    installs INTEGER,
    spend_usd REAL,
    d7_revenue_usd REAL,
    PRIMARY KEY (creative_id, network_id)
);
"""

UA_NETWORKS = (
    ("applovin", "AppLovin MAX", "playable", 14.5),
    ("unity", "Unity Ads", "playable", 12.0),
    ("meta", "Meta Reels", "video_9x16", 16.2),
    ("tiktok", "TikTok", "video_9x16", 11.4),
    ("ironsource", "IronSource", "playable", 13.2),
)

_READONLY_RE = re.compile(r"^\s*(SELECT|WITH)\b", re.I)
_FORBIDDEN_SQL_RE = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ATTACH|DETACH|PRAGMA|REPLACE|VACUUM)\b", re.I)


def build_db(runs_dir: Path) -> sqlite3.Connection:
    """Ingest all valid runs under runs_dir into a fresh in-memory SQLite database."""
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA_SQL)
    con.executemany("INSERT INTO dim_networks VALUES (?,?,?,?)", UA_NETWORKS)
    if not runs_dir.exists():
        return con

    for d in sorted(runs_dir.iterdir()):
        if not d.is_dir() or d.name.startswith("_"):
            continue
        mf = d / "manifest.json"
        if not mf.exists():
            continue
        try:
            m = json.loads(mf.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        brief = m.get("brief") or {}
        cfg = m.get("config") or {}
        con.execute(
            "INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?,?,?,?)",
            (
                d.name,
                brief.get("game_name") or d.name,
                m.get("module") or cfg.get("module") or "unknown",
                m.get("status") or "unknown",
                float(m.get("sec") or 0.0),
                cfg.get("asset_pack") or brief.get("asset_pack") or "",
                m.get("model") or "",
                mf.stat().st_mtime,
            ),
        )
        for v in m.get("variants") or []:
            vid = v.get("id") or ""
            if not vid:
                continue
            rv = v.get("review") or {}
            judge = rv.get("judge") or {}
            failed = v.get("failed") or []
            axes = v.get("axes") or []
            html_p = d / "variants" / f"{vid}.html"
            size_kb = round(html_p.stat().st_size / 1024, 1) if html_p.exists() else 0.0
            con.execute(
                "INSERT OR REPLACE INTO variants VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    d.name,
                    vid,
                    1 if v.get("ok") else 0,
                    ",".join(str(a) for a in axes),
                    size_kb,
                    ",".join(str(g) for g in failed),
                    str(judge.get("hook_match") or ""),
                    len(rv.get("brand_hits") or []),
                    str(judge.get("model") or ""),
                ),
            )

        dec_f = d / "decisions.jsonl"
        if dec_f.exists():
            for ln in dec_f.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    row = json.loads(ln)
                except Exception:  # noqa: BLE001
                    continue
                ws = row.get("warnings_shown") or {}
                hm = str(ws.get("hook_match") or "")
                warned = 1 if (ws.get("brand_hits") or hm in ("no", "partly")) else 0
                con.execute(
                    "INSERT INTO decisions (run_id, variant_id, ts, decision, unsure, ms, warned, hook_match) VALUES (?,?,?,?,?,?,?,?)",
                    (
                        d.name,
                        str(row.get("variant") or ""),
                        str(row.get("ts") or ""),
                        str(row.get("decision") or ""),
                        1 if row.get("unsure") else 0,
                        int(row.get("ms") or 0),
                        warned,
                        hm,
                    ),
                )

        # Populate Star Schema (dim_creatives + fact_ad_events) for UA Telemetry & Attribution
        ua_csv = runs_dir / "_ua_events.csv"
        use_sim = not ua_csv.exists()
        for v in m.get("variants") or []:
            vid = v.get("id") or ""
            if not vid:
                continue
            cid = f"{d.name}:{vid}"
            vcfg_p = d / "variants" / f"{vid}.config.json"
            try:
                vcfg = json.loads(vcfg_p.read_text(encoding="utf-8")) if vcfg_p.exists() else cfg
            except Exception:  # noqa: BLE001
                vcfg = cfg
            texts = vcfg.get("texts") or {}
            con.execute(
                "INSERT OR REPLACE INTO dim_creatives VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    cid, d.name, vid, brief.get("game_name") or d.name,
                    m.get("module") or vcfg.get("module") or "unknown",
                    str(vcfg.get("style") or ""), str(vcfg.get("scene") or ""),
                    str(texts.get("hook") or ""), 1 if v.get("ok") else 0,
                ),
            )
            if use_sim:
                rv = v.get("review") or {}
                hm_ok = str((rv.get("judge") or {}).get("hook_match") or "") == "yes"
                quality = 1.0 + (0.35 if v.get("ok") else -0.35) + (0.25 if hm_ok else 0.0) - (0.2 if rv.get("brand_hits") else 0.0)
                for net_id, _, _, base_cpm in UA_NETWORKS:
                    h_int = int(hashlib.sha256(f"{cid}|{net_id}".encode()).hexdigest()[:8], 16)
                    rng = random.Random(h_int)
                    imps = rng.randint(4000, 14000)
                    ctr = max(0.012, min(0.14, rng.uniform(0.028, 0.068) * quality))
                    cvr = max(0.08, min(0.45, rng.uniform(0.16, 0.30) * quality))
                    clicks = int(imps * ctr)
                    installs = max(1, int(clicks * cvr))
                    spend = round((imps / 1000.0) * base_cpm * rng.uniform(0.88, 1.15), 2)
                    ltv = rng.uniform(1.1, 2.4) * (1.15 if v.get("ok") else 0.7)
                    rev = round(installs * ltv, 2)
                    con.execute(
                        "INSERT OR REPLACE INTO fact_ad_events VALUES (?,?,?,?,?,?,?)",
                        (cid, net_id, imps, clicks, installs, spend, rev),
                    )

    ua_csv = runs_dir / "_ua_events.csv"
    if ua_csv.exists():
        _load_ua_csv_into_db(con, ua_csv)
    con.commit()
    return con


def _load_ua_csv_into_db(con: sqlite3.Connection, csv_path: Path) -> int:
    """Load real MMP/BigQuery CSV rows into fact_ad_events (auto-registering dims if missing)."""
    count = 0
    with open(csv_path, encoding="utf-8", errors="replace", newline="") as f:
        for row in csv.DictReader(f):
            cid = (row.get("creative_id") or "").strip()
            if not cid and row.get("run_id") and row.get("variant_id"):
                cid = f"{row['run_id'].strip()}:{row['variant_id'].strip()}"
            net = (row.get("network_id") or row.get("network") or "").strip().lower()
            if not cid or not net:
                continue
            try:
                imps = max(0, int(float(row.get("impressions") or 0)))
                clicks = max(0, int(float(row.get("clicks") or 0)))
                installs = max(0, int(float(row.get("installs") or 0)))
                spend = max(0.0, float(row.get("spend_usd") or 0.0))
                rev = max(0.0, float(row.get("d7_revenue_usd") or 0.0))
            except ValueError:
                continue
            con.execute(
                "INSERT OR IGNORE INTO dim_networks VALUES (?,?,?,?)",
                (net, row.get("network_name") or net.title(), row.get("format") or "playable", 12.0),
            )
            run_id, _, vid = cid.partition(":")
            con.execute(
                "INSERT OR IGNORE INTO dim_creatives VALUES (?,?,?,?,?,?,?,?,?)",
                (cid, run_id, vid or "v00", row.get("game_name") or run_id, row.get("module") or "unknown", "", "", row.get("hook") or "", 1),
            )
            con.execute(
                "INSERT OR REPLACE INTO fact_ad_events VALUES (?,?,?,?,?,?,?)",
                (cid, net, imps, clicks, installs, round(spend, 2), round(rev, 2)),
            )
            count += 1
    return count


def compute_dashboard(runs_dir: Path) -> dict:
    """Run analytical SQL queries and return a structured dashboard payload."""
    con = build_db(runs_dir)
    try:
        # 1. High-level KPIs via CTE + window deduplication for latest human decision
        kpi = con.execute("""
            WITH latest_dec AS (
                SELECT run_id, variant_id, decision, warned,
                       ROW_NUMBER() OVER (PARTITION BY run_id, variant_id ORDER BY id DESC) AS rn
                FROM decisions
            ),
            dec_clean AS (
                SELECT * FROM latest_dec WHERE rn = 1
            )
            SELECT
                (SELECT COUNT(*) FROM runs) AS total_runs,
                (SELECT COUNT(*) FROM variants) AS total_variants,
                (SELECT ROUND(100.0 * SUM(ok) / MAX(1, COUNT(*)), 1) FROM variants) AS gate_pass_rate,
                (SELECT ROUND(AVG(sec), 1) FROM runs WHERE sec > 0) AS avg_run_sec,
                (SELECT ROUND(AVG(size_kb), 1) FROM variants WHERE size_kb > 0) AS avg_size_kb,
                (SELECT COUNT(*) FROM dec_clean) AS total_decisions,
                (SELECT ROUND(100.0 * SUM(CASE WHEN decision IN ('kabul','accept') THEN 1 ELSE 0 END) / MAX(1, COUNT(*)), 1) FROM dec_clean) AS accept_rate
        """).fetchone()

        # 2. Vision Judge vs. Human Agreement (Confusion Matrix -> Precision / Recall / F1)
        cm = con.execute("""
            WITH latest_dec AS (
                SELECT run_id, variant_id, decision, warned,
                       ROW_NUMBER() OVER (PARTITION BY run_id, variant_id ORDER BY id DESC) AS rn
                FROM decisions
            )
            SELECT
                SUM(CASE WHEN warned = 1 AND decision NOT IN ('kabul','accept') THEN 1 ELSE 0 END) AS tp,
                SUM(CASE WHEN warned = 1 AND decision IN ('kabul','accept') THEN 1 ELSE 0 END) AS fp,
                SUM(CASE WHEN warned = 0 AND decision NOT IN ('kabul','accept') THEN 1 ELSE 0 END) AS fn,
                SUM(CASE WHEN warned = 0 AND decision IN ('kabul','accept') THEN 1 ELSE 0 END) AS tn
            FROM latest_dec WHERE rn = 1
        """).fetchone()
        tp, fp, fn, tn = (int(cm["tp"] or 0), int(cm["fp"] or 0), int(cm["fn"] or 0), int(cm["tn"] or 0))
        prec = round(100.0 * tp / (tp + fp), 1) if (tp + fp) else None
        rec = round(100.0 * tp / (tp + fn), 1) if (tp + fn) else None
        f1 = round(2 * prec * rec / (prec + rec), 1) if (prec is not None and rec is not None and (prec + rec) > 0) else None
        acc = round(100.0 * (tp + tn) / (tp + fp + fn + tn), 1) if (tp + fp + fn + tn) else None

        # 3. Module-level rollup
        by_module = [
            dict(r) for r in con.execute("""
                WITH latest_dec AS (
                    SELECT run_id, variant_id, decision,
                           ROW_NUMBER() OVER (PARTITION BY run_id, variant_id ORDER BY id DESC) AS rn
                    FROM decisions
                )
                SELECT
                    r.module,
                    COUNT(DISTINCT r.run_id) AS runs,
                    COUNT(v.variant_id) AS variants,
                    ROUND(100.0 * SUM(COALESCE(v.ok, 0)) / MAX(1, COUNT(v.variant_id)), 1) AS pass_rate,
                    ROUND(AVG(CASE WHEN r.sec > 0 THEN r.sec END), 1) AS avg_sec,
                    SUM(CASE WHEN d.decision IN ('kabul','accept') THEN 1 ELSE 0 END) AS accepted,
                    COUNT(d.decision) AS decided
                FROM runs r
                LEFT JOIN variants v ON v.run_id = r.run_id
                LEFT JOIN latest_dec d ON d.run_id = v.run_id AND d.variant_id = v.variant_id AND d.rn = 1
                GROUP BY r.module
                ORDER BY variants DESC, runs DESC
            """).fetchall()
        ]

        # 4. Gate failure counts & A/B axis breakdown
        gate_counts: dict[str, int] = {}
        axis_stats: dict[str, dict] = {}
        rows = con.execute("""
            WITH latest_dec AS (
                SELECT run_id, variant_id, decision,
                       ROW_NUMBER() OVER (PARTITION BY run_id, variant_id ORDER BY id DESC) AS rn
                FROM decisions
            )
            SELECT v.ok, v.axes, v.failed_gates, d.decision
            FROM variants v
            LEFT JOIN latest_dec d ON d.run_id = v.run_id AND d.variant_id = v.variant_id AND d.rn = 1
        """).fetchall()
        for r in rows:
            for g in (r["failed_gates"] or "").split(","):
                g = g.strip()
                if g:
                    gate_counts[g] = gate_counts.get(g, 0) + 1
            axes = [a.strip() for a in (r["axes"] or "").split(",") if a.strip()] or ["control"]
            for ax in axes:
                st = axis_stats.setdefault(ax, {"axis": ax, "variants": 0, "passed": 0, "decided": 0, "accepted": 0})
                st["variants"] += 1
                if r["ok"]:
                    st["passed"] += 1
                if r["decision"]:
                    st["decided"] += 1
                    if r["decision"] in ("kabul", "accept"):
                        st["accepted"] += 1

        top_gates = [{"gate": k, "failures": v} for k, v in sorted(gate_counts.items(), key=lambda x: -x[1])[:10]]
        by_axis = []
        for st in sorted(axis_stats.values(), key=lambda x: -x["variants"]):
            st["pass_rate"] = round(100.0 * st["passed"] / max(1, st["variants"]), 1)
            st["accept_rate"] = round(100.0 * st["accepted"] / st["decided"], 1) if st["decided"] else None
            by_axis.append(st)

        return {
            "kpi": dict(kpi) if kpi else {},
            "agreement": {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": prec, "recall": rec, "f1": f1, "accuracy": acc},
            "by_module": by_module,
            "top_gates": top_gates,
            "by_axis": by_axis,
        }
    finally:
        con.close()


def run_readonly_sql(runs_dir: Path, sql: str, limit: int = 100) -> dict:
    """Execute a safe read-only SELECT / WITH query against the runs warehouse."""
    q = (sql or "").strip().rstrip(";")
    if not q or not _READONLY_RE.match(q) or _FORBIDDEN_SQL_RE.search(q) or ";" in q:
        raise ValueError("Only a single read-only SELECT or WITH query is allowed.")
    con = build_db(runs_dir)
    try:
        cur = con.execute(q)
        cols = [d[0] for d in (cur.description or [])]
        rows = [list(r) for r in cur.fetchmany(limit)]
        return {"columns": cols, "rows": rows, "truncated": len(rows) >= limit}
    finally:
        con.close()


MIN_IMPRESSIONS = 1000   # below these, no Bayesian verdict is shown or promoted
MIN_INSTALLS = 20
PROMOTE_MIN_P = 65.0


def _bayesian_prob_beat(ins_a: int, imp_a: int, ins_b: int, imp_b: int, draws: int = 1200) -> float:
    """Monte Carlo Beta-Binomial P(IPM_a > IPM_b) in percent."""
    rng = random.Random(ins_a * 31 + imp_a * 7 + ins_b)
    a1, b1 = 1 + max(0, ins_a), 1 + max(1, imp_a - ins_a)
    a2, b2 = 1 + max(0, ins_b), 1 + max(1, imp_b - ins_b)
    wins = 0
    for _ in range(draws):
        if rng.betavariate(a1, b1) > rng.betavariate(a2, b2):
            wins += 1
    return round(100.0 * wins / draws, 1)


def compute_ua_attribution(runs_dir: Path) -> dict:
    """Star-Schema UA Telemetry rollup (IPM, CTR, CPI, D7 ROAS) + Bayesian A/B winner probability."""
    con = build_db(runs_dir)
    try:
        by_network = [
            dict(r) for r in con.execute("""
                SELECT n.network_id, n.name, n.format,
                       SUM(f.impressions) AS impressions,
                       SUM(f.clicks) AS clicks,
                       SUM(f.installs) AS installs,
                       ROUND(100.0 * SUM(f.clicks) / MAX(1, SUM(f.impressions)), 2) AS ctr_pct,
                       ROUND(1000.0 * SUM(f.installs) / MAX(1, SUM(f.impressions)), 2) AS ipm,
                       ROUND(SUM(f.spend_usd) / MAX(1, SUM(f.installs)), 2) AS cpi_usd,
                       ROUND(100.0 * SUM(f.d7_revenue_usd) / MAX(0.01, SUM(f.spend_usd)), 1) AS d7_roas_pct
                FROM fact_ad_events f
                JOIN dim_networks n ON n.network_id = f.network_id
                GROUP BY n.network_id, n.name, n.format
                ORDER BY ipm DESC
            """).fetchall()
        ]

        base = con.execute("""
            SELECT COALESCE(SUM(impressions), 0) AS imps, COALESCE(SUM(installs), 0) AS ins
            FROM fact_ad_events
        """).fetchone()
        base_imps = int(base["imps"] or 0)
        base_ins = int(base["ins"] or 0)

        creatives = [
            dict(r) for r in con.execute("""
                SELECT c.creative_id, c.run_id, c.variant_id, c.game_name, c.module, c.style, c.scene, c.hook, c.ok,
                       SUM(f.impressions) AS impressions,
                       SUM(f.installs) AS installs,
                       ROUND(100.0 * SUM(f.clicks) / MAX(1, SUM(f.impressions)), 2) AS ctr_pct,
                       ROUND(1000.0 * SUM(f.installs) / MAX(1, SUM(f.impressions)), 2) AS ipm,
                       ROUND(SUM(f.spend_usd) / MAX(1, SUM(f.installs)), 2) AS cpi_usd,
                       ROUND(100.0 * SUM(f.d7_revenue_usd) / MAX(0.01, SUM(f.spend_usd)), 1) AS d7_roas_pct
                FROM fact_ad_events f
                JOIN dim_creatives c ON c.creative_id = f.creative_id
                GROUP BY c.creative_id
                ORDER BY ipm DESC, d7_roas_pct DESC
                LIMIT 12
            """).fetchall()
        ]
        for cr in creatives:
            if int(cr["impressions"]) < MIN_IMPRESSIONS or int(cr["installs"]) < MIN_INSTALLS:
                cr["p_beat_baseline_pct"] = None        # too little data for a verdict (same floor as studio.abresults)
                continue
            cr["p_beat_baseline_pct"] = _bayesian_prob_beat(
                int(cr["installs"]), int(cr["impressions"]), base_ins, max(1, base_imps)
            )
        promoted_p = runs_dir / "_ua_winners.json"
        promoted_cnt = 0
        if promoted_p.exists():
            try:
                promoted_cnt = len(json.loads(promoted_p.read_text(encoding="utf-8")))
            except Exception:  # noqa: BLE001
                promoted_cnt = 0
        return {
            "source": "csv_upload" if (runs_dir / "_ua_events.csv").exists() else "simulated",
            "baseline_ipm": round(1000.0 * base_ins / max(1, base_imps), 2) if base_imps else 0.0,
            "by_network": by_network,
            "top_creatives": creatives,
            "promoted_to_rag": promoted_cnt,
        }
    finally:
        con.close()


def ingest_ua_csv(runs_dir: Path, csv_text: str) -> dict:
    """Validate and save an uploaded MMP / BigQuery UA events CSV to runs_dir/_ua_events.csv."""
    if not (csv_text or "").strip():
        raise ValueError("Empty CSV file.")
    reader = csv.DictReader(io.StringIO(csv_text))
    cols = set(reader.fieldnames or [])
    if not ({"creative_id", "network_id"} <= cols or {"run_id", "variant_id", "network_id"} <= cols):
        raise ValueError("CSV must include columns: creative_id (or run_id,variant_id), network_id, impressions, clicks, installs, spend_usd, d7_revenue_usd.")
    rows = [r for r in reader if (r.get("creative_id") or r.get("run_id"))]
    if not rows:
        raise ValueError("No valid data rows found in CSV.")
    runs_dir.mkdir(parents=True, exist_ok=True)
    out_p = runs_dir / "_ua_events.csv"
    out_p.write_text(csv_text, encoding="utf-8")
    return {"ok": True, "rows_ingested": len(rows), "source": "csv_upload"}


def reset_ua_csv(runs_dir: Path) -> dict:
    p = runs_dir / "_ua_events.csv"
    if p.exists():
        p.unlink()
    return {"ok": True, "source": "simulated"}


def sample_ua_csv(runs_dir: Path) -> str:
    """Generate a ready-to-upload sample MMP/BigQuery CSV matching current runs."""
    con = build_db(runs_dir)
    try:
        rows = con.execute("""
            SELECT creative_id, network_id, impressions, clicks, installs, spend_usd, d7_revenue_usd
            FROM fact_ad_events ORDER BY impressions DESC LIMIT 25
        """).fetchall()
    finally:
        con.close()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["creative_id", "network_id", "impressions", "clicks", "installs", "spend_usd", "d7_revenue_usd"])
    if rows:
        for r in rows:
            w.writerow(list(r))
    else:
        w.writerow(["demo-run:v00", "applovin", 12000, 620, 290, 174.0, 520.0])
        w.writerow(["demo-run:v01", "tiktok", 15000, 910, 380, 171.0, 645.0])
    return buf.getvalue()


def promote_ua_winners(runs_dir: Path, top_k: int = 5) -> dict:
    """Promote top Bayesian UA winners into runs_dir/_ua_winners.json so Hybrid RRF RAG indexes them."""
    ua = compute_ua_attribution(runs_dir)
    cands = [c for c in ua["top_creatives"] if c["p_beat_baseline_pct"] is not None and c["p_beat_baseline_pct"] >= PROMOTE_MIN_P]
    winners = cands[:max(1, top_k)]
    if not winners:
        # no evidence, no promotion (and the previous winners file is left as it is)
        return {"ok": True, "promoted": 0, "winners": [], "note": f"No creative reached P(beat baseline) >= {PROMOTE_MIN_P:.0f}% with at least {MIN_IMPRESSIONS} impressions and {MIN_INSTALLS} installs; nothing was promoted."}
    runs_dir.mkdir(parents=True, exist_ok=True)
    out_p = runs_dir / "_ua_winners.json"
    out_p.write_text(json.dumps(winners, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"ok": True, "promoted": len(winners), "winners": winners}
