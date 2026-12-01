"""Local Vector RAG Creative Memory for PlayableAdStudio.

Indexes past human-approved ('kabul' / 'accept') playable ad variants from
runs/*/manifest.json + decisions.jsonl into an L2-normalized TF-IDF vector
store (zero cloud calls, zero external DB dependencies) and retrieves the most
similar winning creatives for a new brief via cosine similarity.

Retrieved winners are formatted as concise few-shot context for the LLM
orchestrator, creating a closed-loop HITL -> RAG learning cycle.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

_TOKEN_RE = re.compile(r"[a-z0-9çğıöşü]{2,}", re.I)


def _tokenize(text: str) -> list[str]:
    words = _TOKEN_RE.findall((text or "").lower())
    # Include word unigrams + bigrams for sharper thematic matching
    bigrams = [f"{words[i]}_{words[i + 1]}" for i in range(len(words) - 1)]
    return words + bigrams


def load_winners(runs_dir: Path, include_passing_fallback: bool = True) -> list[dict]:
    """Collect winning creatives from runs_dir.

    Priority:
      1. Variants explicitly approved by a human ('kabul' / 'accept') in decisions.jsonl
      2. If include_passing_fallback=True, gate-passing variants (ok=True) from runs
         that have no human decisions yet (tagged source='gate_pass' with lower boost)
    """
    if not runs_dir.exists():
        return []
    docs: list[dict] = []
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
        base_cfg = m.get("config") or {}
        module = m.get("module") or base_cfg.get("module") or ""

        # Latest human decision per variant
        latest: dict[str, dict] = {}
        df = d / "decisions.jsonl"
        if df.exists():
            for ln in df.read_text(encoding="utf-8", errors="replace").splitlines():
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    r = json.loads(ln)
                    if r.get("variant"):
                        latest[r["variant"]] = r
                except Exception:  # noqa: BLE001
                    continue

        for v in m.get("variants") or []:
            vid = v.get("id") or ""
            if not vid:
                continue
            dec = latest.get(vid)
            is_approved = bool(dec and dec.get("decision") in ("kabul", "accept"))
            if not is_approved and not (include_passing_fallback and v.get("ok") and not latest):
                continue
            vcfg_p = d / "variants" / f"{vid}.config.json"
            try:
                vcfg = json.loads(vcfg_p.read_text(encoding="utf-8")) if vcfg_p.exists() else base_cfg
            except Exception:  # noqa: BLE001
                vcfg = base_cfg
            texts = vcfg.get("texts") or v.get("texts") or {}
            doc_text = " ".join(str(x) for x in [
                brief.get("game_name", ""),
                brief.get("genre", ""),
                brief.get("tone", ""),
                brief.get("visual_style", ""),
                brief.get("core_mechanic", ""),
                module,
                vcfg.get("style", ""),
                vcfg.get("scene", ""),
                texts.get("title", ""),
                texts.get("hook", ""),
                (dec or {}).get("note", ""),
            ] if x)
            docs.append({
                "run_id": d.name,
                "variant_id": vid,
                "source": "human_approved" if is_approved else "gate_pass",
                "game_name": brief.get("game_name") or d.name,
                "module": module,
                "style": vcfg.get("style", ""),
                "scene": vcfg.get("scene", ""),
                "music": vcfg.get("music", "auto"),
                "hook": texts.get("hook", ""),
                "cta": texts.get("cta", ""),
                "note": (dec or {}).get("note", ""),
                "text": doc_text,
            })
    return docs


class CreativeMemory:
    """In-memory TF-IDF cosine vector index over past winning creatives."""

    def __init__(self, docs: list[dict]):
        self.docs = docs
        self.idf: dict[str, float] = {}
        self.vecs: list[dict[str, float]] = []
        self._build()

    def _build(self) -> None:
        n = len(self.docs)
        if not n:
            return
        toks_list = [_tokenize(d["text"]) for d in self.docs]
        df: Counter[str] = Counter()
        for toks in toks_list:
            df.update(set(toks))
        self.idf = {t: math.log((1 + n) / (1 + c)) + 1.0 for t, c in df.items()}
        for toks in toks_list:
            self.vecs.append(self._embed(toks))

    def _embed(self, toks: list[str]) -> dict[str, float]:
        tf = Counter(toks)
        vec = {t: (1.0 + math.log(c)) * self.idf.get(t, 1.0) for t, c in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {t: v / norm for t, v in vec.items()}

    def search(self, query: str, top_k: int = 3, min_score: float = 0.05) -> list[dict]:
        if not self.docs or not (query or "").strip():
            return []
        qv = self._embed(_tokenize(query))
        scored = []
        for doc, dv in zip(self.docs, self.vecs):
            dot = sum(val * dv.get(t, 0.0) for t, val in qv.items())
            if dot < min_score:
                continue
            # Prefer human-approved winners slightly over gate-pass fallback
            boost = 1.15 if doc["source"] == "human_approved" else 1.0
            scored.append((min(1.0, dot * boost), doc))
        scored.sort(key=lambda x: -x[0])
        out = []
        seen_runs: set[str] = set()
        for sc, doc in scored:
            if doc["run_id"] in seen_runs and len(scored) > top_k:
                continue
            seen_runs.add(doc["run_id"])
            out.append({**{k: v for k, v in doc.items() if k != "text"}, "score": round(sc, 3)})
            if len(out) >= top_k:
                break
        return out


def retrieve_winners(query: str, runs_dir: Path, top_k: int = 3, min_score: float = 0.08) -> list[dict]:
    """One-shot helper: index runs_dir and return top-k similar winning creatives."""
    docs = load_winners(runs_dir)
    if not docs:
        return []
    return CreativeMemory(docs).search(query, top_k=top_k, min_score=min_score)


def format_rag_context(hits: list[dict]) -> str:
    """Format retrieved winning creatives into a concise prompt context block."""
    if not hits:
        return ""
    lines = ["Past winning creatives from this studio (use as inspiration for hook tone, style and pacing; adapt to the new brief):"]
    for h in hits:
        tag = "human-approved" if h.get("source") == "human_approved" else "gate-passed"
        note = f" | note: {h['note']}" if h.get("note") else ""
        lines.append(
            f"- [{tag}, sim={h['score']}] {h['game_name']} ({h['module']}, style={h['style']}, scene={h['scene']}, music={h['music']}) "
            f"-> hook: {h['hook']!r}, cta: {h['cta']!r}{note}"
        )
    return "\n".join(lines)
