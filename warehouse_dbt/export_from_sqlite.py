"""Export Playable Ad Studio's SQLite Star Schema into dbt seed CSVs.

Generates deterministic 7-day daily synthetic UA attribution rows from the
studio's dim_networks, dim_creatives, and fact_ad_events tables (or falls back
to a curated 4-flagship-genre dataset if no local runs exist).
"""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from studio.analytics import UA_NETWORKS, build_db  # noqa: E402

SEEDS_DIR = Path(__file__).resolve().parent / "seeds"

FALLBACK_CREATIVES = [
    ("royal-match3:v00", "royal-match3", "v00", "Royal Match", "match3", "royal", "castle", "Match 3 gems to save the king!", 1),
    ("royal-match3:v01", "royal-match3", "v01", "Royal Match", "match3", "jelly", "castle", "Clear 12 jewels in 5 moves!", 1),
    ("royal-match3:v02", "royal-match3", "v02", "Royal Match", "match3", "chunky", "bakery", "Only 3% beat this level!", 1),
    ("neon-blocks:v00", "neon-blocks", "v00", "Block Blast Pro", "block_blast", "chunky", "neon", "Fit the blocks, trigger a 4x combo!", 1),
    ("neon-blocks:v01", "neon-blocks", "v01", "Block Blast Pro", "block_blast", "jelly", "sunset", "Can you clear the board?", 1),
    ("magic-sort:v00", "magic-sort", "v00", "Magic Sort", "bottle_sort", "royal", "alchemy", "Sort the potions before time runs out!", 1),
    ("magic-sort:v01", "magic-sort", "v01", "Magic Sort", "bottle_sort", "jelly", "forest", "Pour colors, unlock the owl!", 1),
    ("merge-kingdom:v00", "merge-kingdom", "v00", "Merge Kingdom", "merge_up", "royal", "meadow", "Merge 2048 crowns to rule!", 1),
    ("merge-kingdom:v01", "merge-kingdom", "v01", "Merge Kingdom", "merge_up", "chunky", "sunset", "Drag, merge, level up!", 1),
]


def _write_csv(path: Path, headers: list[str], rows: list[list[object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)


def export_seeds(runs_dir: Path | None = None, days: int = 7) -> dict[str, int]:
    """Export dim_networks, dim_creatives, and daily fact_ad_events to CSV seeds."""
    networks = [list(n) for n in UA_NETWORKS]
    creatives: list[list[object]] = []

    if runs_dir and runs_dir.exists():
        con = build_db(runs_dir)
        try:
            rows = con.execute(
                """
                SELECT creative_id, run_id, variant_id, game_name, module, style, scene, hook, ok
                FROM dim_creatives
                WHERE ok = 1
                ORDER BY creative_id
                LIMIT 16
                """
            ).fetchall()
            creatives = [list(r) for r in rows]
        finally:
            con.close()

    if len(creatives) < 4:
        creatives = [list(c) for c in FALLBACK_CREATIVES]

    end_date = dt.date(2026, 11, 30)
    dates = [end_date - dt.timedelta(days=days - 1 - i) for i in range(days)]

    events: list[list[object]] = []
    for cr in creatives:
        creative_id = str(cr[0])
        module = str(cr[4])
        # Deterministic per-creative quality multiplier so Bayesian/lift rankings are stable
        h = int(hashlib.md5(creative_id.encode("utf-8")).hexdigest()[:8], 16)
        rng = random.Random(h)
        base_quality = rng.uniform(0.82, 1.32)
        if module in ("match3", "block_blast"):
            base_quality *= 1.06

        for net_id, _net_name, _fmt, base_cpm in UA_NETWORKS:
            net_h = int(hashlib.md5(f"{creative_id}:{net_id}".encode("utf-8")).hexdigest()[:8], 16)
            nrng = random.Random(net_h)
            net_mult = nrng.uniform(0.88, 1.18)

            for day_idx, event_date in enumerate(dates):
                # Mild fatigue over the 7-day window
                fatigue = 1.0 - (day_idx * 0.015)
                impressions = nrng.randint(1800, 7500)
                ctr = min(0.14, max(0.025, 0.052 * base_quality * net_mult * fatigue * nrng.uniform(0.92, 1.08)))
                clicks = max(1, min(impressions, int(round(impressions * ctr))))
                cvr = min(0.58, max(0.18, 0.34 * base_quality * nrng.uniform(0.90, 1.10)))
                installs = max(1, min(clicks, int(round(clicks * cvr))))
                cpm = float(base_cpm) * nrng.uniform(0.93, 1.07)
                spend_usd = round((impressions / 1000.0) * cpm, 2)
                arpu_d7 = nrng.uniform(0.55, 1.25) * base_quality
                d7_revenue_usd = round(installs * arpu_d7, 2)
                events.append([
                    event_date.isoformat(),
                    creative_id,
                    net_id,
                    impressions,
                    clicks,
                    installs,
                    spend_usd,
                    d7_revenue_usd,
                ])

    _write_csv(
        SEEDS_DIR / "raw_dim_networks.csv",
        ["network_id", "name", "format", "base_cpm_usd"],
        networks,
    )
    _write_csv(
        SEEDS_DIR / "raw_dim_creatives.csv",
        ["creative_id", "run_id", "variant_id", "game_name", "module", "style", "scene", "hook", "ok"],
        creatives,
    )
    _write_csv(
        SEEDS_DIR / "raw_fact_ad_events.csv",
        ["event_date", "creative_id", "network_id", "impressions", "clicks", "installs", "spend_usd", "d7_revenue_usd"],
        events,
    )
    return {
        "networks": len(networks),
        "creatives": len(creatives),
        "events": len(events),
    }


if __name__ == "__main__":
    counts = export_seeds(runs_dir=None, days=7)
    print(f"Exported dbt seeds: {counts}")
