# studio/ — şablon + JSON hattı (M1)

- `config.py`: Pydantic şeması ve render öncesi kurallar (CTA/sayfa kontrastı, hedef boyutu, yasaklı ifade, zorluk eğrisi kuralları). `validate_config` hata gerekçelerini döndürür.
- `modules/`: `base.html` (düzen) + mekanik modülleri (7 modül hazır: tap_score, memory, catch, sort, runner, drag_drop, match3; modüle özel CSS `<modül>.css`).
- `sdk.py`: sabit MRAID/CTA bloğu. `gates.py`: G1-G14 kapı denetleyicisi (spike 003'ten taşındı). `checks.py`: tam paket (G1-G14 + G15-G17). `fixtures.py`: kapı doğrulama fixture'ları (`tests/test_gate_fixtures.py`).
- `render.py`: config + modül + SDK → tek dosya HTML.
- `variants.py`: JSON farkıyla varyant (≤15), deterministik.
- Testler: `.venv/bin/python -m pytest tests` (kapı testleri spike 003'ün `gates.py`'sini kullanır; Chrome gerekir, ~4 dk).

- `scripts/build_gallery.py`: tüm varyantları üretir, kapılardan geçirir, `runs/gallery/index.html` oynanabilir galeriyi yazar.
- `tests/test_behavior.py`: oyun mantığı testleri (G15 gerçek dokunmatik sürükleme, match-3 kuralları, sort, runner, catch).
- `brief.py`: brief şeması. `tools.py`: deterministik araçlar (kontrast ölçümü ve düzeltme önerisi). `llm.py`: Ollama istemcisi (modül seçimi, strict-schema config).
- `orchestrator.py`: LangGraph orkestratörü. Tek komut: `.venv/bin/python -m studio.orchestrator examples/gem_crush.json --variants 6`
  Akış: modül seç → config yaz → doğrula (hata+kontrast önerisiyle en fazla 2 onarım) → render → G1-G17 → varyantlar (hepsi kapılardan) → `runs/<oyun>-<özet>/` (index.html, config.json, variants/, manifest.json).
- `review_prep.py`: M4 hazırlık (yasaklı ifade uyarısı, 4 kareli hook–oyun hakemi, `--rerender`: eski şablonlu run'ları yeniden yaz). `python -m studio.review_prep runs/<run>`
- `revise.py`: M4 revizyon döngüsü. `python -m studio.revise runs/<run>`; arayüzde "Revize"+istek → yeni varyant (kapılardan geçerse). Arayüz: `python3 review/server.py` (port 8767).
- 8. modül `bottle_sort` (`modules/bottle_sort.js/.css`): şişe/tüp ayıklama puzzle'ı; örnek brief `examples/magic_sort.json`. `window.__ad.solve()` çözücü hamlelerini verir (testler gerçek dokunuşla oynar).
- `pipeline.py`: **tek komutlu hat** `python -m studio.pipeline examples/magic_sort.json --variants 4` → run klasöründe `report.md` + `pipeline.json`. Sonra `python3 review/server.py` (insan onayı), `python -m studio.revise runs/<run>` (revizyon).
