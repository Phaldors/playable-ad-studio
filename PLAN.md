---
title: Playable Ad Studio — Proje Planı
created: 2026-11-03
type: project
status: active
tags: [ai-engineer, portfolio, flagship, oyun-sektoru, eval, agent, vlm]
---

# Playable Ad Studio

Üret → test et → değerlendir: bir marka brief'inden interaktif **playable reklam**
(tek dosya HTML5) üreten, onu başsız tarayıcıda otomatik oynayıp test eden, kural +
VLM yargıçla puanlayan ve insan onayına sunan bir ajan sistemi. Asıl ürün
**ölçüm**: yargıç ve ajan, bilinen kusurlar üzerinde ne kadar güvenilir?

## Neden bu proje

Türkiye'deki oyun stüdyosu AI Engineer ilanlarının ortak deseni (2026-11-02/03
taraması): üretken yaratıcı iş akışı + ajan + eval + insan incelemesi.
- A mobile game studio, AI Engineer (Performance Marketing): playable üretimi (kod + çok kipli
  asset), kreatif eval hattı, insan incelemesi, diffusion, RAG, function calling.
- A mobile game studio: dahili AI araçları, üretken model ince ayarı (LoRA/Diffusers), PyTorch.
- A mobile game studio: ComfyUI/Flux, asset üretimi, sanatçı araçları (≥1 yıl).
- A mobile game studio: dahili AI araçları (özet, tam ilan görülmedi).

CV'deki mevcut boşluklar: diffusion/LoRA, PyTorch. Güçlü yanlar: eval disiplini
(DocuGuard), ajan, RAG, yapılandırılmış çıktı, yerel model altyapısı (Control Plane).

## Sistem

1. **Brief → plan:** brief + marka kuralları (RAG) → ajan playable planı yazar.
2. **Üretim:** kod üreten model tek mekanikli HTML5 playable üretir; asset'ler CC0 veya
   kendi ürettiğin stil-LoRA çıktısı.
3. **Deterministik kapılar:** tek HTML ≤ ağ sınırı, harici istek yok, MRAID/CTA çağrısı var,
   ilk karede CTA görünür, kontrast/boyut/sınır kontrolleri.
4. **Playtest ajanı (VLM):** başsız tarayıcıda ekran görüntüsünden oynar, takılma ve hata
   arar, tekrarlanabilir rapor yazar.
5. **Değerlendirme:** kural + VLM yargıç, kendi etiketli altın setinle kalibre (kappa).
6. **Revizyon döngüsü:** başarısız playable, hata raporuyla üreticiye döner (sınırlı tur).
7. **İnsan onayı:** küçük inceleme arayüzü; kararlar yeni eval verisi olur.
8. **Modül (sonra):** stil-LoRA ile asset üretimi + otomatik kalite kapısı.

## Karar ve varsayılanlar (2026-11-03)

- Hedef ağ spec'i: **AppLovin HTML playable** (resmî dokümandan doğrulandı, 2026-11-03):
  tek HTML ≤ 5 MB, tüm kaynaklar base64/base122 gömülü, harici ağ çağrısı yok, MRAID v2.0,
  tıklama `mraid.open()`, dikey+yatay, ilk dokunuşta yönlendirme yok, ses ilk etkileşime
  kadar sessiz. Ayrıntılı kapı listesi: `docs/M0-contract.md` (G1-G14). Meta/TikTok sonra.
- Python 3.12 (`uv`), Playwright, Pydantic, pytest, SQLite. Ortam proje klasöründe `.venv`.
- Yerel modeller (spike 002/003 eval'ine göre, Arda kararı 2026-11-04): **yargıç `qwen3-vl:32b-instruct` + prompt v2**
  (test: yakalama %98, iyi-kabul %95); **orkestratör/config üreticisi aday `gemma4:26b`** (hız, yargıçtan farklı aile; serbest kodda ilk denemede 2/10 idi, ama iş artık
  config üretimi; M1'in ilk diliminde 20 brief'lik testle doğrulanır). Kullanılmayanlar: qwen3-vl 8B (kırpılmayı göremiyor), Thinking sürümleri
  (yavaş), qwen3-coder/gpt-oss/qwen3:30b (kod üretiminde ayrışmadı). API model yedeği; model çağrıları soyutlanır
  (Control Plane yaklaşımı). Playtest ajanı modeli henüz seçilmedi (yargıç 18 sn/çağrı, hızlı model gerek).
- Veri: **yalnızca CC0 / kendi mockup'ların.** Gerçek şirket reklamı otomatik çekilmez ve
  paylaşılmaz (Meta şartları 3.2: izinsiz otomatik veri toplama yasak).
- LoRA: FLUX.2 **klein 4B Base** (Apache 2.0) + mflux (MIT). Eğitim süresi/bellek spike ile ölçülecek.
- Hold-out: ajan/prompt dondurulduktan sonra yeni kusur/örnekler eklenir, ayrı raporlanır.
- İddia sınırı: sentetik ve yazar-yanlılıklı benchmark; "gerçek QA/UA performansını tahmin
  eder" iddiası yok, yalnızca kendi etiketlerimle uyum ölçülür.

## Donanım (doğrulandı 2026-11-03)

Apple M5 Pro, 48 GB, ~690 GB boş disk. `torch`, `diffusers`, `transformers`, `mlx`,
`mlx-lm`, `playwright` Python 3.12 ve 3.14'te kurulabilir (dry-run). Ollama'da
`gemma4:26b`, `qwen3:30b-a3b`. Blender yok (şimdilik gerekmez).

## Aşamalar (tahmin: 3-4 ay, ML kursuyla paralel)

- [x] **Spike 001 — Gemma4 CTA testi** (`experiments/001-gemma-cta/`): genel soru %70,
  somut kriterler hold-out'ta %90. Bkz. oradaki README.
- [~] **Spike 002 — VLM yargıç karşılaştırması** (`experiments/002-vlm-judge/`): dev aşaması tamam
  (Gemma4, Qwen3-VL 8B/32B Instruct; kural tabanlı etiketli 168 görsel). **Test koşusu yapıldı (2026-11-04), model
  KARARI VERİLDİ (2026-11-04): yargıç 32B-Instruct+v2 (yakalama %98, iyi-kabul %95); orkestratör/config üreticisi aday gemma4:26b (M1 testiyle doğrulanacak).** Geometrik kusurlar (kontrast, boyut, kırpılma) kodla ölçülür. Ayrıntı ve uyarılar: oradaki README.
- [~] **Spike 003 — Playable kodu üretimi** (`experiments/003-codegen/`): ilk koşu tamam (4 yerel model, 10 brief,
  tek üretim). Kapılardan tam geçen: 32B-Instruct 6/10, qwen3:30b 3/10, gemma4 2/10, 8B-Instruct 0/10 (8/10'unda
  HTML bitmedi); hiçbir fark istatistiksel olarak ayrışmıyor. Kapı denetleyicisi fixture'larla ve iki gerçek vakada
  elle doğrulandı. Ek koşular (2026-11-04): qwen3-coder 2/10, gpt-oss:20b 3/10 (9k ve 20k), qwen3:30b 3/10 (9k ve 20k, 20k'da kesilme 3→0 ama sonuç aynı); hiçbiri ayrışmıyor. Sıradaki: brief başına 3 seed, **kapı raporuyla revizyon döngüsü** deneyi (öneri, onay bekliyor).
- [ ] **M0 (1-2 hf) — Sözleşme + spike'lar:** `docs/M0-contract.md` onayı (hâlâ bekliyor); ağ spec'i doğrulaması tamam
  (AppLovin, 2026-11-03); deterministik kapılar G1-G14 kodda ve fixture'larla doğrulandı (spike 003); LoRA fizibilite
  denemesi (klein 4B, süre/bellek) **ertelendi (M5 ile birlikte)**; `M0-contract.md` ONAYLANDI (2026-11-04): M0'da mı M5 başında mı yapılacağı karar bekliyor.
- [~] **M1 (3-4 hf, 7 modül; 2026-11-04: 7 modülün hepsi yazıldı, her biri 15 varyantla tüm kapılardan geçti (105/105), oyun mantığı testleri geçti, oynanabilir galeri `runs/gallery/index.html`); G15-G17 `studio/checks.py`'de kapı olarak kodlandı (11+16 test); orkestratör modeli testi tamam (gemma4:26b seçildi, spike 004) ve LangGraph orkestratörü yazıldı (`studio/orchestrator.py`: tek komutlu hat, brief şeması, kontrast aracı; gerçek Ollama ile gem-crush brief'i 1 onarımla geçerli config üretti, 4 varyant G1-G17'den geçti; 14 testle); kontrast aracı ölçüldü (spike 005: qwen3:30b %5→%80, gemma ve 32B'de 2 tur sonunda fark anlamlı değil; araç varsayılan açık); G1-G14 `studio/gates.py`'ye taşındı (fixture testleri pytest'e çevrildi, 98 test geçti); M1 kapsamı tamam, kalan: uçtan uca eval ve insan onayı (M3/M4)**
  revizyon döngüsü (en fazla 3 tur) ve ilk metrikler**. Çıkış kriteri: tek komutla brief → playable → kapı raporu; kısa
  demo kaydı ve spike yazıları paylaşılabilir (iş başvuruları için erken görünür çıktı).
- [x] **8. modül `bottle_sort` (2026-11-05, magic/water sort tarzı puzzle; Arda'nın g06/g08/g11/g12 "sort çok basit, magic sort gibi olsun" eleştirisi):** tüplerde renkli katmanlar, dokun-dök, hedef her tüpün tek renk olması. Parametreler `colors` 3-5, `capacity` 3-4, `empty` 1-2, `scheme` 0-3 (renkler şablonun sabit paletinden: LLM renk seçmez; katmanlar koyu iç çizgi + sembolle her zeminde okunur). Çözülebilirlik: tohumdan üretim + JS çözücü (DFS, düğüm bütçesi), çözülemeyen/ hazır tamamlanmış durumlar elenir, aynı tohum = aynı puzzle. Testler: gerçek dokunuşla çözücü bot kazanıyor (dikey+yatay), 6 ayar × 12 tohum çözülebilir+deterministik, geçersiz hamle/seçim, G1-G17 + 15 varyant. Orkestratör gerçek LLM ile "Magic Sort" brief'inde modülü kendisi seçti (1 onarım, 6/6 varyant geçti). Eski `sort` (iki kutuya ayıklama) kaldı. `revise.py` modülü sabit tuttuğundan "sort'u magic sort yap" isteği hâlâ 'desteklenmiyor' (yeni run gerekir).
- [x] **Tek komutlu hat (2026-11-05):** `python -m studio.pipeline <brief.json> [--variants N]` = orkestratör (modül, config, onarım, G1-G17, varyantlar) + inceleme hazırlığı (yasaklı ifade uyarısı, 4 kareli hook hakemi) + `report.md`/`pipeline.json` (parametreler, model digest'leri, süreler, komut). İnsan kararı/revizyon kaydı olan run'ın üzerine yazmaz (`--force` yedekler). `tests/test_pipeline.py` 4 test (sahte LLM); gerçek modellerle `magic_sort.json --variants 4`: 296 sn (orkestratör 136 + hakem 160), 4/4 varyant geçti, hakem uyarısı yok.
- [~] **Sanat kiti (2026-11-05, Arda: "görseller çok basit, şirketlere sunamam"; karar: A=prosedürel SVG/CSS kit + sonra B=CC0 paketleri, hepsi 8 modül, hedef Dream/Rollic tarzı KELİMELERLE):** `studio/modules/art.css/art.js` + `studio/colors.py`: türetilmiş renkler, parlak jöle/cam bileşenleri, canvas parçacık/konfeti/uçan yazı motoru (tohumlu, boşta çizmez: idle animasyon yok, çünkü kapı ve playtest ajanı "ekran değişti mi" ölçüyor), çizilmiş mücevherler. **`style` alanı** (config/LLM şeması/brief `visual_style`/varyant ekseni): `polished` (zengin, yontulmuş mücevher, altın çerçeveli arayüz, derin gradyan) ve `chunky` (kalın koyu kontur, tombul, sert gölge, temiz parlak) — bir şirketin karakter/logo/arayüz/asset'i taklit edilmez. Şu an yeniden çizilenler: ortak arayüz (HUD, jöle CTA, zemin, konfeti), match3, bottle_sort. **Temaya uygun paket (Arda isteği, 2026-11-05): arka plan sahneleri** (`scenes.js`: candy, space, forest, ocean, desert, castle, city; statik SVG, tema açıklığından türeyen renk), **özgün karakterler** (`characters.js`: blob, cat, bear, fox, robot, alien, knight × idle/happy/sad/wow; başlık kutusunda maskot rozeti skora tepki verir, oyun bitince CTA üstünde zıplar) ve **gömülü OFL fontlar** (rounded=Fredoka, chunky=Lilita One, fantasy=Cinzel, scifi=Orbitron, comic=Bangers; 6-24 KB/font, `studio/assets/fonts/NOTICE.md`; ğ ş İ yalnız fantasy ve comic'te var, doğrulama kuralı reddeder). Config alanları: `style`, `font`, `scene`, `character` (LLM şemasında, varyant eksenlerinde). Fontlar indirme izniyle alındı (github.com/google/fonts). **8 modülün hepsi yeni dile çevrildi (2026-11-05)** + **oynanış animasyonları:** tap_score (doğuş zıplaması, ömür bitmeden yanıp sönme, patlama), memory (gerçek 3B kart çevirme, eşleşmede parıltı, uyuşmazlıkta sallanma), catch (dönen düşen nesneler, gölgeli yakalayıcı; karakter seçiliyse karakter yakalar ve yüz ifadesi değişir, bomba sarsıntısı), sort (nesne kutuya uçar, kutu renkli cam), runner (kayan zemin, paralaks bulutlar, koşu sallanması, zıplamada uzama/inişte ezilme, toz, gölge; karakter oyun içinde koşar), drag_drop (kalkan parça, gölge silüet yuva, elastik geri dönüş), match3 ve bottle_sort (patlama, akış, kutlama). **Ses (`sound.js`):** Web Audio ile sentezlenen 13 efekt (ses dosyası yok), ilk dokunuşla açılır, başlık kutusunda ses düğmesi (oyun girdisi değildir), `sound: false` tamamen sessiz; `tests/test_sound.py` 5 test. **Kalan:** tam test + galeri taraması sonucu (arka planda), orkestratörün style/font/scene/character seçimini gerçek LLM ile dene, müzik (isteğe bağlı), B (CC0 paketleri).
- [x] **Stüdyo menüsü (2026-11-05, Arda isteği):** `review/server.py` (port 8767) = menü + insan onayı. `/`: **Üret** (brief; modül yalnız **kilitli seçim** ya da "Kendin tarif et", görsel stil hazırları + "Kendin tarif et" ve önerilen kilitler, varlık paketi seçimi, gelişmiş kilitler/modeller), **tam ekran yükleme ekranı** (aşama çipleri, ilerleme, ipuçları, kuyruk sırası, bitince önizle/incele/rapor), **Üretimler**, **Varlıklar**; `/review`: insan onayı. İşler `review/jobs.py` ile kuyruğa alınır (tek hat aynı anda, iptal, hata). Sistem durumu çipleri (Ollama, gerekli modeller). `tests/test_studio_app.py` 13 test (sahte hat `tests/fake_pipeline.py`).
- [x] **Sanatçı varlık kütüphanesi (`studio/assets.py`):** firmaların sanatçıları kendi görsellerini ve seslerini paket olarak yükler, **etiketler**: görsel rolleri character (+idle/happy/sad/wow), item, hazard, obstacle, tile, background, logo; ses olayları tap/pop/coin/match/flip/error/win/jump/land/whoosh/pour/snap/bomb/music. Güvenlik: Pillow ile yeniden kodlama (WebP, metadata atılır), SVG reddedilir, ses sihirli bayt kontrolü, boyut/adet/bütçe sınırları (paket 3 MB, gömülen 2,6 MB), dosya adı yola girmez, **hak beyanı olmadan paket açılmaz**. Üretim: brief'te `asset_pack` → config `asset_pack`+`asset_sha` (paket sonradan değişirse G17 yakalar), pakette olan roller emoji/çizimin, paket sesleri sentezin yerine geçer, karakter 'pack', arka plan resmi, logo kutlamada; eksik roller yedekle dolar ve raporda uyarılır; paketli üretimde emoji/karakter/sahne varyant eksenleri donar. `tests/test_assets.py` 9 + `tests/test_asset_integration.py` 13 test.
- [x] **Modül eklentileri (`studio/registry.py`, `docs/ADDING_A_MODULE.md`):** yeni oyun türü `python -m studio.newmodule <ad> "Etiket"` ile iskeletten başlar, `studio/ext_modules/<ad>/` altında keşfedilir; menüde (kilitli seçim), LLM kataloğunda, varyantlarda ve tüm kapı testlerinde (örnek config) kendiliğinden görünür; hatalı eklenti yalıtılır. `tests/test_ext_modules.py` 3 test (iskelet modül G1-G17'den geçiyor).
- [x] **Trend mekanikler + ortak his katmanı (2026-11-05):** 4 yeni modül (eklenti sistemiyle, menüde "eklenti" yazmaz): `pin_pull` (pimleri doğru sırayla çek; çözücüyle doğrulanır), `tap_away` (yolu açık bloğu kaydır; can sistemi), `merge_up` (aynı seviyeyi birleştir; hamle limiti bot+slack), `block_blast` (parçayı sürükle, satır/sütun temizle; ilk hamlede çizgi garantisi). Ortak katman `studio/modules/juice.js`: öğretici el (`Juice.hint`), combo + övgü + yükselen ses perdesi, 'So close!' (az kalsın), config: `juice`. Varyant eksenleri: `tutorial`, her yeni modülün kendi `difficulty/emojis` varyasyonu. Testler: `tests/test_new_mechanics.py`.
- [ ] **M2 — Orkestratör + playtest ajanı:** tek orkestratör (LangGraph) + araçlar (`validate_config`, `check_contrast`,
  `render`, `run_gates`, `judge`); brief + marka kuralları (RAG) → modül seçimi, palet, zorluk eğrisi, config JSON (strict
  schema) → doğrula → render → kapılar → yargıç → başarısızsa ≤3 revizyon → varyant üretimi (≤15). Playwright playtest
  döngüsü, set-of-marks, rapor aracı, tekrar doğrulama. Playtest modeli **ayrı seçilir** (hızlı; adım bütçesi tanımlı).
- [~] **M3 — Yargıç doğrulaması + eval harness + altın set** (ilk iş tamam 2026-11-04, spike 006: yargıç gerçek playable karelerinde iyi-kabul %100 (84/84), kusur yakalama %77 (örtü %7 yarı saydam banner, düşük kontrast %79 koyu zeminde; tiny/clipped/missing %100); örtü/kontrast/boyut kodda kalır); altın set anlamsal etiketleme aracı hazır (spike 007: 60 örnek, 5 soru, test-retest önerisi; etiketleme Arda'da): ilk iş: yargıcı (32B + v2) **gerçek üretilmiş playable
  ekran görüntülerinde** ölç (spike 002 sentetik CTA karesiydi). Sonra 60+ etiketli altın set, uyum ölçümü,
  taban çizgileri (rastgele, betik, DOM-only), güven aralıkları.
- [~] **M4 — İnsan onayı arayüzü (MVP 2026-11-05):** `review/server.py` + `review/ui.html` (port 8767): run listesi, brief kartı, varyantlar oynanabilir, kapı durumu, otomatik uyarılar (yasaklı ifade kuralı + hook–oyun hakemi, **yalnız uyarı**), Kabul/Revize/Ret + not + revizyon isteği; kararlar `runs/<run>/decisions.jsonl`'e eklenir (geçmiş korunur) ve ekranda gösterilen uyarılarla birlikte yazılır → `/api/export` uyarı uyumunu verir (yeni eval verisi). Hazırlık: `python -m studio.review_prep runs/<run>` (4 kare + hakem, spike 007 ablasyon prompt'u birebir; testi var). `tests/test_review.py` 6 test. **Revizyon döngüsü kapandı (2026-11-05):** `python -m studio.revise runs/<run>`; Revize+istek → LLM (modül sabit; `feasible=false` ise desteklenmiyor olarak nedenle kaydedilir) → aynı doğrulama/onarım (≤2) → kapılar G1-G17 → yeni varyant (`parent`, `request`, `round`; zincir ≤3 tur), kayıtlar `revisions.jsonl`; `tests/test_revise.py` 6 test (sahte LLM), gerçek gemma4:26b ile uçtan uca denendi (1 istek yeni varyant, 1 istek 'desteklenmiyor'). **Açık:** gerçek kullanımda ölçüm, revizyon kalitesi ölçülmedi (n=2), demo run `runs/demo-uyarili-test` elle bozulmuş metinlerle (gerçek çıktı değil).
- [ ] **M5 — (SONRAYA ERTELENDİ, iyileştirme) Stil-LoRA modülü + asset kalite kapısı:** Arda kararı 2026-11-04: şimdilik asset üretilmiyor. M1-M4'te asset = emoji/CSS/SVG/canvas ve gerekirse CC0 paketleri (lisans doğrulanır). Asset katmanı config'te `assets` alanıyla soyutlanır, sonradan üretilen asset'ler hatta değişiklik yapmadan eklenebilir.
- [~] **M6 — Hold-out, demo videosu, README, yazı, (opsiyonel) deploy.** (2026-11-06: hold-out doğrulaması yapıldı (007), demo videosu üretildi (`scripts/demo_video.py`, yerelde), README ve yazı (`docs/ARTICLE.md`) yazıldı, `requirements.txt` eklendi. Kalan: videoyu yayınlamak, README'deki video bağlantısı, yazıyı yayınlamak/gözden geçirmek, ikinci etiketleyici + test-retest.)

## Modüler mekanik şablonu ve JSON varyasyonu (Arda önerisi, 2026-11-04)

Serbest kod üretimi yerine: model hazır bir **mekanik modülünü** seçer ve **config JSON'unu** doldurur; varyasyon, kod
yeniden yazılmadan JSON değiştirilerek üretilir.

- Playable tek dosya kalır: config `<script type="application/json" id="ad-config">` bloğunda gömülü; modül kodu ve sabit
  MRAID/CTA bloğu (`experiments/003-codegen/sdk.py`) değişmez. Tek-dosya/harici ağ yok kuralları (G1, G2) bozulmaz.
- Config şeması Pydantic ile doğrulanır; kontrast, boyut gibi kurallar render'dan **önce** config'te hesaplanır (CTA renk
  çifti, minimum boyut). Geçersiz config hiç render edilmez.
- Varyasyon eksenleri (öneri): renk paleti, CTA metni ve rengi, başlık/mikro metin, hız/zorluk, mekanik parametreleri,
  emoji/asset seti, hook (ilk 3 sn) metni. Varyant = ana config + JSON farkı (diff).
- Maliyet avantajı: varyant başına LLM üretimi yok (model yalnız bir kez config yazar); kapılar deterministik ve hızlı,
  yargıç (32B, ~18 sn/çağrı) yalnızca kapıları geçen varyantlara çalışır.
- A/B metaverisi: her varyantın config diff'i, hangi eksen değişti, kapı ve yargıç sonucu kayda geçer (kreatif eval verisi).
- Ölçüm: serbest üretim (spike 003) yedek yol ve kıyas çizgisi olarak kalır. Yeni sorular: modül seçim doğruluğu,
  config'in şemadan geçme oranı, varyantların gerçekten farklı olması (çeşitlilik), kapı geçme oranı.
- İddia sınırı: gerçek kullanıcı performansı (CTR/kurulum) ölçülmediği için "hangi varyant kazanır" iddiası yok;
  yalnızca kalite kapıları ve çeşitlilik raporlanır.
- **Kararlar (Arda, 2026-11-04):** 7 modül (tap-score, memory, sort, catch, runner + sonradan eklenen drag-and-drop ve match-3);
  modül kodu elle yazılır ve kapılardan geçirilir (model sıfırdan yazmaz, modül seçer ve config doldurur); brief başına
  **en fazla 15 varyant**.
- Modül notları: **match-3** en zorunlu ve en riskli modül (takas, eşleşme, düşme, zincir); Bu stüdyonun ana türü olduğu
  için stratejik olarak değerli, ama diğer modüllerden birkaç kat uzun sürer: sona bırakılır, 1 hafta üst sınırı.
  **drag-and-drop** dokunmatik sürükleme (pointer events, `touch-action`, `preventDefault`) gerektirir; spike 003'te Gemma'nın
  `touchstart` + `preventDefault` hatası tam bu sınıftan: dokunmatik sürükleme için ayrı bir kapı (gerçek touch emülasyonuyla
  sürükle-bırak) eklenecek. `sort` ile drag-and-drop örtüşmesin diye `sort` dokunarak seçim-yerleştirme, drag-and-drop
  sürükleme olarak ayrılır.
- Kapsam notu: serbest kod üretimi (spike 003) yalnızca kıyas çizgisi ve yedek olarak kalır; portföy iddiası
  "şablon seçimi + config üretimi + varyasyon, kapı ve yargıçla doğrulanmış" olur.

## Orkestratör (karar 2026-11-04)

LLM, **modüllerin oyun mantığını yazmaz** (modüller elle, kapılardan geçerek): çalışma zamanında yalnız modül seçimi, palet,
zorluk eğrisi, metinler ve config JSON'unu yazar. Zorluk eğrisi bildirimsel anahtar kare listesi olarak config'e girer
(isteğe bağlı bot-oyuncu kapısı: eğri kazanılabilir ve hemen bitmez mi). Kısıtları kod garantiler (Pydantic, kontrast, 15 sınırı).

- **Sıra:** önce deterministik hat (M1: modüller, config şeması, kapılar, varyant türetici), sonra orkestratör (M2).
- **Tek orkestratör + araçlar**, çok ajan yok.
- **Model (KARAR 2026-11-04, spike 004: `gemma4:26b`; sonuç: onarımla %100 geçerli (20/20), qwen3-vl 32B %85, qwen3:30b %5; ilk deneme %0-15, hata kaynağı CTA kontrastı):** aday `gemma4:26b` (hızlı, araç çağırma; yargıçtan **farklı aile**: yargıç `qwen3-vl:32b-instruct`, aynı modelin
  kendi çıktısını puanlaması çıkar çatışması). Rakipler: `qwen3:30b-a3b` (Ollama sürümü Thinking-2507; kimlik/`think`
  doğrulanacak), `qwen3-vl:32b-instruct` (yargıçla aynı olacağı için yargıç ayrıca değişmeli). **Karar M1'in ilk diliminde
  veriyle verilir:** 20 brief, tek seferlik strict-schema config; ölçüt: şemadan geçme, modül seçim doğruluğu (elle etiketli),
  kontrastı ilk denemede geçme, süre. Sonuçlar ayrışmazsa hızlı ve yargıçtan farklı aileden olan seçilir (gemma4).
  n=20 aralıkları geniş olacak, raporda belirtilir.
- **Taban çizgileri:** kural tabanlı modül seçici; araçsız tek seferlik strict-schema LLM çağrısı; serbest kod üretimi (spike 003).
  Orkestratör tek seferlik çağrıdan ölçülebilir fayda göstermezse bu da geçerli bir bulgu olarak raporlanır.
- **Ölçütler:** modül seçim doğruluğu, şemadan geçme oranı, ilk deneme ve revizyon sonrası kapı geçme oranı, varyant
  çeşitliliği, süre ve maliyet.

## Ölçütler (ÖNERİ, Arda onayı bekliyor)

- Üretici: ilk denemede tüm kapıları geçme oranı; revizyon sonrası (≤3 tur) geçme oranı; üretim başına süre.
- Yargıç: yakalama (kusurlu → reddet) ve iyi-kabul (iyi → kabul), Wilson %95 aralıklarıyla; gerçek karelerde ayrıca.
- Ajan/playtest: takılma/hata bulma oranı, bulgunun tekrar üretilebilirliği, çalışma süresi ve adım sayısı.
- Hat: playable başına toplam süre ve (API yedeği kullanılırsa) maliyet.

## Altın set etiketleme (AÇIK KARAR)

Tek etiketleyici Arda. Kappa için ikinci okuyucu yok. Seçenekler: (a) aynı seti ~1 hafta sonra yeniden etiketle
(test-retest uyumu), (b) kural etiketleriyle uyum, (c) bir tanıdıktan 20-30 örnek için ikinci etiket. Seçilen yöntem
README'de açıkça yazılacak; "kappa" yalnızca ikinci etiket varsa denir.

## Bitirme kriteri (ÖNERİ, Arda onayı bekliyor)

Proje "bitti" sayılır: (1) brief'ten playable üreten ve kapı + yargıç raporu çıkaran hat çalışıyor ve tek komutla
yeniden üretilebiliyor; (2) altın set üzerinde ölçümler (güven aralıklarıyla) ve hold-out raporu README'de; (3) halka açık
GitHub deposu, demo videosu ve en az bir yazı; (4) iddia sınırı ve bilinen kusurlar açıkça yazılı. M5 (asset/LoRA) kapsam dışıdır, sonradan iyileştirme olarak eklenir; M1-M4 + M6 bütün bir hikâye anlatır.

## Süreklilik ve depo (yapılacak)

- [ ] Proje klasörü git'e eklenecek (`.gitignore` hazır: `.venv/ data/ runs/ *.db`); GitHub deposu açılması Arda'nın kararı.
- [x] `docs/M0-contract.md` onaylandı ve şablon+JSON yaklaşımına göre güncellendi (2026-11-04).

## Riskler

| Risk | Önlem |
|---|---|
| Playable/oyun yazımı taşar | Tek mekanik, şablon; 1-2 hf sınırı |
| VLM ince kusurlarda zayıf (spike 001) | Ölçülebilir olanları deterministik kod, VLM sadece anlamsal |
| Yerel model kod kalitesi yetersiz | API yedeği, bulgu olarak raporla |
| LoRA süresi/bellek belirsiz | M0 spike, gerekirse bulut GPU |
| Ağ spec'leri değişken | AppLovin resmî dokümandan doğrulandı (2026-11-03); kullanmadan önce güncel sayfayı kontrol et; Meta/TikTok sonra |
| Yazar yanlılığı | Hold-out, açık uyarı |
| Sanatçı topluluğu hassasiyeti | "Sanatçının yerine geçmez, kalite kapısı ve seçenek sunar" çerçevesi |

## Asset politikası (2026-11-04)

Şu an asset üretimi yok. Playable'lar emoji/CSS/SVG/canvas ve gerekirse CC0 ile çizilir. Bir şirketin stiline uyarlamak istersen
(demo/başvuru), ileride: stil kelimelerle tarif edilir, **şirketin karakter/logo/oyun adı kullanılmaz ve LoRA onların
sanatıyla eğitilmez**; yalnızca CC0 veya kendi çizdiğin referanslar. Bu, M5'in başlangıç kuralıdır.
