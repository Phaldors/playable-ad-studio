"""One-command pipeline: brief -> orchestrator (module, config, repair, gates G1-G17, variants) -> review preparation (forbidden-phrase warnings, 4-frame hook judge) -> report.

Output: under runs/<game>-<digest>/ the orchestrator's files + review/review.json (+ frames) + report.md + report.json (parameters, model identities, timings).
Then: human approval with `python3 review/server.py` (Accept/Revise/Reject), apply revision requests with `python -m studio.revise runs/<run>`.
Safety: it REFUSES to overwrite a run folder that has a human decision (decisions.jsonl) or revision record (overridden with --force; the old output is backed up as `.old-<time>`).

Usage: python -m studio.pipeline examples/magic_sort.json [--variants 6] [--model gemma4:26b] [--judge-model qwen3-vl:32b-instruct] [--no-judge] [--force]"""
from __future__ import annotations

import argparse
import json
import shutil
import time
import urllib.request
from pathlib import Path

from .brief import Brief
from .orchestrator import ROOT, _slug, run as orchestrate
from .review_prep import DEFAULT_MODEL as DEFAULT_JUDGE, prepare
from .endpoints import OLLAMA_URL as _OLLAMA


def _ollama_digest(name: str) -> str | None:
    try:
        tags = json.load(urllib.request.urlopen(_OLLAMA + "/api/tags", timeout=5))["models"]
        return next((m["digest"][:12] for m in tags if m["name"] == name), None)
    except Exception:  # noqa: BLE001
        return None


def build_report(run_dir: Path, lang: str = "tr") -> str:
    """manifest.json + review/review.json + pipeline.json -> readable Markdown report (lang: 'tr' | 'en')."""
    en = lang == "en"

    def T(tr: str, e: str) -> str:
        return e if en else tr

    run_dir = Path(run_dir)
    man = json.loads((run_dir / "manifest.json").read_text())
    rev_p = run_dir / "review" / "review.json"
    rev = {v["id"]: v for v in json.loads(rev_p.read_text())["variants"]} if rev_p.exists() else {}
    pipe = json.loads((run_dir / "pipeline.json").read_text()) if (run_dir / "pipeline.json").exists() else {}
    b = man["brief"]
    L = [f"# {T('Rapor', 'Report')}: {b['game_name']} ({run_dir.name})", "",
         f"**{T('Durum', 'Status')}:** {man['status']} · **{T('modül', 'module')}:** {man.get('module')} · **model:** {man.get('model')} · **{T('süre', 'time')}:** {man.get('sec')} {T('sn', 's')}", ""]
    L += ["## Brief", f"- {T('Tür / kitle / ton', 'Genre / audience / tone')}: {b['genre']} / {b['audience']} / {b['tone']}", f"- {T('Çekirdek mekanik', 'Core mechanic')}: {b['core_mechanic']}",
          f"- CTA: {b['cta_text']} · {T('yasaklı ifadeler', 'forbidden phrases')}: {', '.join(b['brand_rules']) or '—'}", ""]
    L += [f"## {T('Üretim', 'Generation')}", f"- {T('Modül seçimi', 'Module')}: **{man.get('module')}**: {man.get('module_reason') or ''}"]
    att = man.get("attempts", [])
    L.append(f"- {T('Config denemesi', 'Config attempts')}: {len(att)} ({sum(1 for a in att if not a['ok'])} {T('reddedildi, onarım döngüsü', 'rejected, repair loop')})")
    for i, a in enumerate(att, 1):
        if not a["ok"]:
            L.append(f"  - {T('deneme', 'attempt')} {i} {T('reddedildi', 'rejected')}: {'; '.join(a['errors'][:2])[:200]}")
    su = (man.get("config") or {}).get("store_url") or ""
    L.append(f"- {T('Mağaza adresi', 'Store URL')}: " + (su if su else T("**YER TUTUCU** (example.com/store): yayından önce `--store-url` ver", "**PLACEHOLDER** (example.com/store): set `--store-url` before shipping")))
    tm = man.get("timing") or {}
    if tm:
        names = {"pick_module": T("modül seçimi", "module pick"), "draft": T("config taslağı (LLM + doğrulama)", "config draft (LLM + validation)"), "render_check": T("render + kapılar", "render + gates"), "variants": T("varyantlar", "variants")}
        L.append(f"- {T('Süre dağılımı', 'Time per stage')}: " + ", ".join(f"{names.get(k, k)} {v} {T('sn', 's')}" for k, v in tm.items() if k in names) + (f" · {man['tokens']} {T('çıktı token (config)', 'output tokens (config)')}" if man.get("tokens") else ""))
    g = man.get("gates") or {}
    L.append(f"- {T('Ana varyant kapıları', 'Main variant gates')} G1–G17: {T('geçti', 'passed') if g.get('ok') else (T('denetlenmedi', 'not checked') if g.get('ok') is None else T('KALDI', 'FAILED') + ': ' + ', '.join(g.get('failed', [])[:5]))}")
    if man["status"] != "ok":
        L += ["", f"**{T('Hat durdu', 'Pipeline stopped')}:** {'; '.join(man.get('errors') or [man['status']])[:300]}", ""]
        return "\n".join(L)
    cfgp = (man.get("config") or {}).get("asset_pack")
    if cfgp:
        from . import assets as _assets
        try:
            pk = _assets.get_pack(cfgp)
            cov = _assets.coverage(cfgp, man.get("module"), (man.get("config") or {}).get("params", {}))
            L += ["", f"## {T('Sanatçı varlık paketi', 'Artist asset pack')}: {pk['name']} ({pk['owner']})",
                  T(f"- Haklar: yükleyen sanatçı/firma kullanım hakkını beyan etti ({pk['owner']}).", f"- Rights: the uploading artist/company declared usage rights ({pk['owner']})."),
                  T(f"- Paketten kullanılan roller: {', '.join(cov['used']) or '—'} · ses olayları: {', '.join(cov['audio']) or 'yok (sentez ses)'}",
                    f"- Roles used from the pack: {', '.join(cov['used']) or '—'} · sound events: {', '.join(cov['audio']) or 'none (synthesized sound)'}")]
            for role, need, have in cov["missing"]:
                L.append(T(f"- ⚠ **{role}** için {need} görsel gerekiyordu, pakette {have} var: bu rol yerleşik emoji/çizimle dolduruldu.",
                           f"- ⚠ **{role}** needed {need} images, the pack has {have}: this role was filled with the built-in emoji/art."))
        except _assets.AssetError as e:
            L += ["", f"## {T('Sanatçı varlık paketi: okunamadı', 'Artist asset pack: could not be read')} ({e})"]
    vs = man.get("variants", [])
    L += ["", f"## {T('Varyantlar', 'Variants')} ({len(vs)}; {T('kapılardan geçen', 'passed gates')}: {sum(1 for v in vs if v['ok'])})", "",
          T("| id | değişen eksen | kapılar | yasaklı ifade | hook–oyun hakemi (uyarı) |", "| id | changed axis | gates | forbidden phrase | hook–game judge (warning) |"), "| --- | --- | --- | --- | --- |"]
    flagged = 0
    for v in vs:
        r = rev.get(v["id"], {})
        j = r.get("judge") or {}
        hm = ({"yes": T("uyumlu", "fits"), "partly": T("KISMEN", "PARTLY"), "no": T("UYMUYOR", "DOES NOT FIT")}).get(j.get("hook_match"), "—" if not j else T("hata", "error"))
        bh = ", ".join(f"{h['rule']}→{h['field']}" for h in r.get("brand_hits", [])) or "—"
        flagged += bool(r.get("brand_hits")) or j.get("hook_match") in ("partly", "no")
        L.append(f"| {v['id']} | {', '.join(v['axes']) or T('ana', 'base')} | {'✓' if v['ok'] else ('?' if v['ok'] is None else '✗ ' + ','.join(v['failed'][:2]))} | {bh} | {hm} |")
    L += ["", f"**{T('İnsan incelemesi gereken uyarılı varyant', 'Flagged variants for human review')}:** {flagged}/{len(vs)}" if rev else T("_Uyarılar hazırlanmadı (--no-judge)._", "_Warnings were not prepared (--no-judge)._"), ""]
    for v in vs:
        j = (rev.get(v["id"]) or {}).get("judge") or {}
        if j.get("hook_match") in ("partly", "no"):
            L.append(f"- {v['id']} {T('hakem gerekçesi', 'judge reasoning')}: {j.get('reason', '')[:300]}")
    fails = sorted({k for v in vs if not v["ok"] for k in v["failed"]} | set(g.get("failed", [])))
    if fails:                                                     # failed gates: possible reason + correction (studio/explain.py, rule table; explanations in English)
        from .explain import as_markdown, explain_failures
        L += ["", f"## {T('Neden düştü?', 'Why did it fail?')}", as_markdown(explain_failures(fails))]
    L += ["", f"## {T('Nasıl okunur', 'How to read this')}", T("- Kapılar (G1–G17) deterministik kontrollerdir: geçmeyen varyant yayınlanamaz.", "- The gates (G1–G17) are deterministic checks: a variant that fails cannot ship."),
          T("- Yasaklı ifade uyarısı kuraldır (kelime eşleşmesi). Hook–oyun hakemi **yapay zekâ uyarısıdır, karar değil**: spike 007'de insan etiketine karşı doğrulama setinde 5/6 yakalama, 1/12 fazla işaret (küçük örneklem, güven aralıkları geniş).",
            "- The forbidden-phrase warning is a rule (word match). The hook–game judge is an **AI warning, not a decision**: on the spike 007 validation set against human labels it caught 5/6 with 1/12 false flags (small sample, wide confidence intervals)."),
          T("- Karar insanındır: `python3 review/server.py` → http://localhost:8767", "- The decision is human: `python3 review/server.py` → http://localhost:8767")]
    if pipe:
        s_ = pipe.get("sure_sn", {})
        L += ["", f"## {T('Tekrar üretilebilirlik', 'Reproducibility')}", T(f"- Brief özeti: `{run_dir.name.rsplit('-', 1)[-1]}` · tohum 1 · orkestratör modeli `{pipe.get('model')}` (digest {pipe.get('model_digest')}) · ", f"- Brief hash: `{run_dir.name.rsplit('-', 1)[-1]}` · seed 1 · orchestrator model `{pipe.get('model')}` (digest {pipe.get('model_digest')}) · ")
              + T(f"hakem `{pipe.get('judge_model')}` (digest {pipe.get('judge_digest')})", f"judge `{pipe.get('judge_model')}` (digest {pipe.get('judge_digest')})"),
              T(f"- Süreler: orkestratör {s_.get('orkestrator')} sn, inceleme hazırlığı {s_.get('inceleme')} sn, toplam {s_.get('toplam')} sn", f"- Timings: orchestrator {s_.get('orkestrator')} s, review preparation {s_.get('inceleme')} s, total {s_.get('toplam')} s"),
              f"- {T('Komut', 'Command')}: `{pipe.get('komut')}`"]
    return "\n".join(L) + "\n"


def run_pipeline(brief: Brief, llm, out_root: Path | str = ROOT / "runs", *, judge: bool = True, judge_model: str = DEFAULT_JUDGE, force: bool = False,
                 model_name: str = "?", checker=None, max_repairs: int = 2, check_variants: bool = True, komut: str = "", lang: str = "tr", resume: bool = False,
                 generate_assets: bool = False, asset_style: str = "royal2d", asset_lora: Path | None = None, asset_generator=None, log=print) -> dict:
    t0 = time.time()
    out = Path(out_root) / _slug(brief)
    resumed = False
    if resume and (out / "manifest.json").exists():                    # redo only the review preparation (orchestrator ~10s; the judge takes minutes: the real loss is there)
        man = json.loads((out / "manifest.json").read_text())
        resumed = True
        log("[hat] resume: orkestratör atlandı, mevcut çıktı kullanılıyor")
    elif out.exists() and not force and ((out / "decisions.jsonl").exists() or (out / "revisions.jsonl").exists()):
        raise FileExistsError(f"{out.name} içinde insan kararı/revizyon kaydı var; üzerine yazılmaz. Yeni brief kullan veya --force (eski çıktı yedeklenir).")
    if not resumed:
        if out.exists() and force:
            shutil.move(str(out), str(out) + time.strftime(".old-%Y%m%d-%H%M%S"))
            log(f"[hat] eski çıktı yedeklendi: {out.name}.old-*")
        if generate_assets and not brief.asset_pack:
            from . import artgen, assets
            log(f"[hat] yerel AI varlık paketi üretiliyor (stil: {asset_style})…")
            pk = assets.create_pack(f"{brief.game_name} AI", "local-artgen", True, note=f"auto-generated style={asset_style}")
            bg_hex = (brief.brand_theme or {}).get("bg") if isinstance(brief.brand_theme, dict) else None
            artgen.import_into_pack(pk["id"], artgen.subjects_for_brief(brief), lora=asset_lora,
                                    style=asset_style, bg_hex=bg_hex, log=log, generator=asset_generator)
            brief = brief.model_copy(update={"asset_pack": pk["id"]})
        man = orchestrate(brief, llm, out_root, checker=checker, max_repairs=max_repairs, check_variants=check_variants, model_name=model_name, log=log)
    t1 = time.time()
    if man["status"] == "ok":
        log("[hat] inceleme hazırlığı (yasaklı ifade + hakem)…")
        prepare(out, judge=judge, model=judge_model, resume=resumed)
    t2 = time.time()
    info = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "brief_sha": out.name.rsplit("-", 1)[-1], "model": model_name, "model_digest": _ollama_digest(model_name),
            "judge": judge, "judge_model": judge_model if judge else None, "judge_digest": _ollama_digest(judge_model) if judge else None,
            "max_variants": brief.max_variants, "seed": 1, "komut": komut,
            "lang": lang, "sure_sn": {"orkestrator": round(t1 - t0, 1), "inceleme": round(t2 - t1, 1), "toplam": round(t2 - t0, 1)}}
    (out / "pipeline.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
    (out / "report.md").write_text(build_report(out, lang))
    man["out"] = str(out)
    man["pipeline"] = info
    return man


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("brief")
    ap.add_argument("--model", default="gemma4:26b")
    ap.add_argument("--judge-model", default=DEFAULT_JUDGE)
    ap.add_argument("--variants", type=int)
    ap.add_argument("--repairs", type=int, default=2)
    ap.add_argument("--no-judge", action="store_true", help="do not run the judge (rule warnings only; fast)")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--resume", action="store_true", help="reuse the existing output of the same brief: the orchestrator is skipped and only review preparation continues (successful judge results are not redone)")
    ap.add_argument("--brand-kit", help="brand-kit JSON (colours, forbidden phrases, font, language): studio/brandkit.py; a field written explicitly in the brief wins over the kit")
    ap.add_argument("--store-url", help="store address (https://, market:// or itms-apps://); without it a placeholder is used and the report warns about it")
    ap.add_argument("--language", choices=["en", "tr", "es", "de"], help="language of the player-facing texts (overrides brief.language)")
    ap.add_argument("--lang", choices=["tr", "en"], default="en", help="report language (the studio UI passes its own language; the report is English by default)")
    ap.add_argument("--generate-assets", action="store_true", help="generate a local AI asset pack (studio.artgen) from the brief before rendering")
    ap.add_argument("--asset-style", default="royal2d", choices=["royal2d", "jelly2d", "2d", "3d"], help="style preset for --generate-assets")
    ap.add_argument("--asset-lora", help="optional LoRA adapter path for --generate-assets")
    ap.add_argument("--out", default=str(ROOT / "runs"))
    a = ap.parse_args()
    data = json.loads(Path(a.brief).read_text())
    if a.variants:
        data["max_variants"] = a.variants
    from .llm import OllamaLLM
    komut = "python -m studio.pipeline " + " ".join([a.brief] + (["--variants", str(a.variants)] if a.variants else []) + ["--model", a.model] +
                                                    (["--no-judge"] if a.no_judge else ["--judge-model", a.judge_model]))
    if a.language:
        data["language"] = a.language
    if a.store_url:
        data["store_url"] = a.store_url
    if a.brand_kit:
        from . import brandkit
        brief = brandkit.apply_to_brief(data, brandkit.load(a.brand_kit), Path(a.brand_kit).resolve().parent)
    else:
        brief = Brief.model_validate(data)
    m = run_pipeline(brief, OllamaLLM(a.model), a.out, judge=not a.no_judge, judge_model=a.judge_model, force=a.force, resume=a.resume, model_name=a.model,
                     max_repairs=a.repairs, komut=komut, lang=a.lang, generate_assets=a.generate_assets, asset_style=a.asset_style,
                     asset_lora=Path(a.asset_lora) if a.asset_lora else None)
    print(f"\nDurum: {m['status']}  modül: {m['module']}  toplam: {m['pipeline']['sure_sn']['toplam']} sn\nRapor: {m['out']}/report.md")
    if m["status"] == "ok":
        print("İnsan incelemesi: python3 review/server.py  (http://localhost:8767)")


if __name__ == "__main__":
    main()
