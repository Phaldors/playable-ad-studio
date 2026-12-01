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
import os
import re
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Callable

_TOKEN_RE = re.compile(r"[a-z0-9çğıöşü]{2,}", re.I)
DEFAULT_EMBED_MODEL = os.environ.get("STUDIO_EMBED_MODEL", "nomic-embed-text")
OLLAMA_URL = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")


def ollama_embed(texts: list[str], model: str = DEFAULT_EMBED_MODEL, timeout: float = 1.5) -> list[list[float]] | None:
    """Request dense embeddings from local Ollama (/api/embed). Returns None if unavailable."""
    if not texts or not model:
        return None
    try:
        req = urllib.request.Request(
            f"{OLLAMA_URL}/api/embed",
            data=json.dumps({"model": model, "input": texts}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        embs = data.get("embeddings")
        if isinstance(embs, list) and len(embs) == len(texts) and embs[0]:
            return embs
    except Exception:  # noqa: BLE001
        return None
    return None


def _dense_cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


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
    # Also ingest promoted UA Telemetry winners (IPM / Bayesian A/B loop -> RAG)
    ua_p = runs_dir / "_ua_winners.json"
    if ua_p.exists():
        try:
            for w in json.loads(ua_p.read_text(encoding="utf-8")):
                note = f"UA Winner: IPM {w.get('ipm')} | D7 ROAS {w.get('d7_roas_pct')}% | Bayesian P(beat) {w.get('p_beat_baseline_pct')}%"
                txt = " ".join(str(x) for x in [
                    w.get("game_name", ""), w.get("module", ""), w.get("style", ""),
                    w.get("scene", ""), w.get("hook", ""), note,
                ] if x)
                docs.append({
                    "run_id": w.get("run_id", "ua"),
                    "variant_id": w.get("variant_id", "v00"),
                    "source": "ua_winner",
                    "game_name": w.get("game_name", ""),
                    "module": w.get("module", ""),
                    "style": w.get("style", ""),
                    "scene": w.get("scene", ""),
                    "music": "auto",
                    "hook": w.get("hook", ""),
                    "cta": "Play Now",
                    "note": note,
                    "text": txt,
                })
        except Exception:  # noqa: BLE001
            pass
    return docs


class CreativeMemory:
    """Hybrid Vector Index: TF-IDF cosine + optional Dense Ollama Embeddings fused via RRF."""

    def __init__(self, docs: list[dict], embedder: Callable[[list[str]], list[list[float]] | None] | None = None):
        self.docs = docs
        self.embedder = embedder
        self.idf: dict[str, float] = {}
        self.vecs: list[dict[str, float]] = []
        self.dense: list[list[float]] | None = None
        self.mode = "tfidf_only"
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
        if self.embedder is not None:
            embs = self.embedder([d["text"] for d in self.docs])
            if embs and len(embs) == n:
                self.dense = embs
                self.mode = "hybrid_rrf"

    def _embed(self, toks: list[str]) -> dict[str, float]:
        tf = Counter(toks)
        vec = {t: (1.0 + math.log(c)) * self.idf.get(t, 1.0) for t, c in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {t: v / norm for t, v in vec.items()}

    def search(self, query: str, top_k: int = 3, min_score: float = 0.05) -> list[dict]:
        if not self.docs or not (query or "").strip():
            return []
        qv = self._embed(_tokenize(query))
        tfidf_scores = [sum(val * dv.get(t, 0.0) for t, val in qv.items()) for dv in self.vecs]

        dense_scores: list[float] | None = None
        if self.dense is not None and self.embedder is not None:
            q_embs = self.embedder([query])
            if q_embs and len(q_embs) == 1:
                dense_scores = [_dense_cosine(q_embs[0], dv) for dv in self.dense]

        n = len(self.docs)
        if dense_scores is not None:
            # Reciprocal Rank Fusion (RRF, k=60) combining TF-IDF + Dense Cosine rankings
            k = 60.0
            r_tf = {idx: rank + 1 for rank, idx in enumerate(sorted(range(n), key=lambda i: -tfidf_scores[i]))}
            r_dn = {idx: rank + 1 for rank, idx in enumerate(sorted(range(n), key=lambda i: -dense_scores[i]))}
            max_rrf = 2.0 / (k + 1.0)
            scored = []
            for i, doc in enumerate(self.docs):
                if tfidf_scores[i] < min_score and dense_scores[i] < 0.25:
                    continue
                rrf = (1.0 / (k + r_tf[i]) + 1.0 / (k + r_dn[i])) / max_rrf
                boost = 1.18 if doc["source"] == "ua_winner" else (1.12 if doc["source"] == "human_approved" else 1.0)
                scored.append((min(1.0, rrf * boost), doc))
        else:
            scored = []
            for i, doc in enumerate(self.docs):
                if tfidf_scores[i] < min_score:
                    continue
                boost = 1.20 if doc["source"] == "ua_winner" else (1.15 if doc["source"] == "human_approved" else 1.0)
                scored.append((min(1.0, tfidf_scores[i] * boost), doc))

        scored.sort(key=lambda x: -x[0])
        out = []
        seen_runs: set[str] = set()
        for sc, doc in scored:
            if doc["run_id"] in seen_runs and len(scored) > top_k:
                continue
            seen_runs.add(doc["run_id"])
            out.append({**{k: v for k, v in doc.items() if k != "text"}, "score": round(sc, 3), "retrieval_mode": self.mode})
            if len(out) >= top_k:
                break
        return out


def retrieve_winners(query: str, runs_dir: Path, top_k: int = 3, min_score: float = 0.08, use_dense: bool = True) -> list[dict]:
    """One-shot helper: index runs_dir (with optional local Ollama dense embeddings) and return top-k winners."""
    docs = load_winners(runs_dir)
    if not docs:
        return []
    emb = ollama_embed if use_dense else None
    return CreativeMemory(docs, embedder=emb).search(query, top_k=top_k, min_score=min_score)


def format_rag_context(hits: list[dict]) -> str:
    """Format retrieved winning creatives into a concise prompt context block."""
    if not hits:
        return ""
    lines = ["Past winning creatives from this studio (use as inspiration for hook tone, style and pacing; adapt to the new brief):"]
    for h in hits:
        tag = "UA-winner" if h.get("source") == "ua_winner" else ("human-approved" if h.get("source") == "human_approved" else "gate-passed")
        note = f" | note: {h['note']}" if h.get("note") else ""
        lines.append(
            f"- [{tag}, sim={h['score']}] {h['game_name']} ({h['module']}, style={h['style']}, scene={h['scene']}, music={h['music']}) "
            f"-> hook: {h['hook']!r}, cta: {h['cta']!r}{note}"
        )
    return "\n".join(lines)
