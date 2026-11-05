---
title: Playable Ad Studio — M0 Sözleşmesi
created: 2026-11-03
type: project-doc
status: onaylı (Arda, 2026-11-04; şablon+JSON yaklaşımına göre güncellendi)
---

# M0 sözleşmesi

Kodlamaya başlamadan önce sabitlenecek arayüzler ve ölçütler. Değişirse bu dosya güncellenir.

## 1. Brief şeması (girdi)

```text
Brief:
  game_name: str            # kurgusal oyun, telifsiz
  genre: str                # ör. match-3, runner
  audience: str
  tone: str                 # ör. "neşeli, hızlı"
  core_mechanic: str        # serbest metin; üretici bunu bir modüle eşler
  cta_text: str             # ör. "PLAY FREE"
  brand_rules: list[str]    # RAG kaynağı: yasaklı kelime, renk, logo alanı
  constraints:
    target_network: str     # başlangıç: "applovin-like"
    max_bytes: int          # 5 * 1024 * 1024
    max_variants: int       # üst sınır 15
```

## 2. Üretici çıktısı (şablon + JSON yaklaşımı, 2026-11-04)

Model kod yazmaz; **mekanik modülünü seçer ve config JSON'unu doldurur.** Playable, modül kodu + sabit SDK bloğu + gömülü config'in
birleşimidir.

- **Mekanik modülleri (7, elle yazılır, kapılardan geçmeden kütüphaneye girmez):** `tap_score`, `memory`, `sort`
  (dokunarak seç-yerleştir), `catch`, `runner`, `drag_drop` (sürükleme), `match3` (en son, 1 hafta üst sınırı).
- **Sabit SDK bloğu** (`experiments/003-codegen/sdk.py`): MRAID `ready` beklemesi, `mraid` yoksa yedek nesne, `#cta`
  tıklamasında tek `mraid.open`. Modüller MRAID/CTA kodu yazmaz; `AD.onReady(fn)` kullanabilir.
- **Config** `<script type="application/json" id="ad-config">` bloğunda gömülü. Şema Pydantic ile doğrulanır:
  `module`, `theme` (palet, CTA rengi), `texts` (başlık, hook, CTA metni), `params` (hız, zorluk, mekanik parametreleri),
  `assets` (emoji/CC0 gömülü). Render **öncesi** kurallar: CTA metin/zemin kontrastı, minimum CTA boyutu, yasaklı kelime
  (brand_rules), `params` aralıkları. Geçersiz config render edilmez ve hata gerekçesiyle üreticiye döner.
- **Varyant:** ana config + JSON farkı (`diff`); aynı modül ve aynı SDK, farklı config. Brief başına **en fazla 15**.
  Her varyantın hangi ekseni değiştirdiği (palet, metin, hız, zorluk, asset) kayda geçer.
- **Dosyalar:** her varyant için `index.html` (tek dosya, tüm kaynaklar gömülü), `config.json` (aynı config'in kopyası)
  ve `manifest.json` (modül sürümü, ana config'e göre diff, kullanılan asset ve lisansı, üretici model/sürüm, seed).
- **Serbest kod üretimi** (spike 003) kıyas çizgisi ve yedek yol olarak kalır; ana hat değildir.

## 3. Deterministik kapılar (KODDA: `studio/gates.py` G1-G14, `studio/checks.py` G15-G17; doğrulama: `tests/test_gate_fixtures.py`)

| Kapı | Kontrol | Not |
|---|---|---|
| G1 boyut | dosya ≤ `max_bytes` | ağ spec'ine göre |
| G2 tek dosya | harici `src/href/fetch/XHR` yok; tüm kaynaklar base64/base122 gömülü; harici ağ çağrısı yok | AppLovin: doğrulandı |
| G3 CTA çağrısı | `mraid.open()` ile tıklama; MRAID v2.0; `ready` olayı veya `getState() != 'loading'` beklenip sonra API çağrılıyor | AppLovin: doğrulandı |
| G4 yüklenir | sayfa hatasız yüklenir, konsol hatası yok | Playwright |
| G5 ilk kare | 1 sn içinde CTA kutusu çerçevede ve görünür | kutu geometri kontrolü |
| G6 kontrast | CTA metni/arka plan kontrast oranı eşiği | eşik M1'de |
| G7 boyut oranı | CTA genişliği ≥ %25, yüksekliği ≥ %5 (eşikler M1'de gözden geçirilir) | spike 001'den |
| G8 örtü | CTA başka öğe tarafından örtülü değil | `elementFromPoint` |
| G9 yönelim | hem dikey hem yatay viewport'ta yükleniyor ve CTA görünür (G5-G8 iki yönelimde de) | Playwright, iki viewport |
| G10 ilk dokunuş | ilk tıklama/dokunuşta `mraid.open` çağrılmıyor, mağazaya yönlendirme yok; otomatik tıklama yok | `mraid` stub'ı çağrıları kaydeder |
| G11 zamanlayıcı | oyun/zamanlayıcı ilk kullanıcı etkileşiminden sonra başlıyor | |
| G12 ses | ilk etkileşime kadar sessiz; reklam gizlenince/kapanınca durur | `visibilitychange`/`mraid` olayı simülasyonu |
| G13 WebGL yedeği | WebGL kullanılıyorsa başlatma hatasında/bağlam kaybında arayüz yedeği | yalnız WebGL varsa |
| G14 yüklenme | makul sürede yüklenir ve etkileşime hazır olur | süre eşiği M1'de |
| G15 sürükleme | `drag_drop` modülünde gerçek dokunmatik emülasyonuyla sürükle-bırak çalışıyor (`touch-action`, `preventDefault` hatası yok) | hesaplanmış `touch-action:none` + CDP gerçek dokunma sürüklemesi; yalnız drag_drop ve catch şablonlarında (`studio/checks.py`, KODDA 2026-11-04) |
| G16 tek çağrı | CTA tıklamasında tam bir `mraid.open` çağrısı | KODDA (`studio/checks.py`, 2026-11-04): bilgi kapısı zorunlu kapıya yükseltildi; her yönelimde tek CTA dokunuşunda tam bir `mraid.open` |
| G17 config | config şemadan geçiyor; render öncesi kontrast/boyut/yasaklı kelime kuralları sağlanıyor | KODDA (`studio/checks.py::check_g17`, 2026-11-04): gömülü config şemadan ve render öncesi kurallardan (kontrast, boyut, yasaklı ifade, aralıklar) geçiyor ve HTML config'ten birebir yeniden üretiliyor (elle değişiklik/sürüklenme yok) |

Kaynak (G1-G3, G9-G14): AppLovin resmî HTML playable gereksinimleri
(<https://support.applovin.com/en/growth/promoting-your-apps/creatives/best-practices-and-guidelines>,
2026-11-03'te okundu). Bölgesel sayfa sürümleri küçük farklar içerebilir; kullanmadan önce
güncel hâli kontrol et. Gerçek bir ağa yükleme yapılmaz; yalnızca spec uyumu ölçülür
(AppLovin Playable Preview sayfası elle denenebilir).

Spike 001 sonucu: VLM, kontrast/boyut/kırpılmada zayıf. Bu yüzden G5-G8 kodla ölçülür,
VLM yalnızca anlamsal sorulara (ton, marka uyumu, hook netliği) bakar.

## 4. Eval tasarımı

- **Altın set:** 60+ kreatif/playable, Arda etiketler (kabul / revize / ret + sebep).
  İkinci etiketleyici (opsiyonel) ile uyum (kappa).
- **Hata enjeksiyonu:** kapı başına kontrollü bozulma; yakalama ve yanlış alarm oranı.
- **Sınır vakaları:** "iyi ama sınırda" örnekler (spike 001'in açık eksiği: yanlış alarm ölçülmedi).
- **Taban çizgileri:** rastgele tıklayıcı, el yazması betik, DOM-only LLM, VLM ekran görüntüsü.
- **Metrikler:** hata türü başına yakalama, kesinlik, yanlış alarm, tekrar üretilebilirlik,
  adım/süre/maliyet, koşular arası varyans, Wilson/bootstrap güven aralıkları.
- **Hold-out:** ajan ve prompt'lar dondurulduktan sonra yeni kusurlar; ayrı raporlanır.

## 5. Playtest ajanı arayüzü (M2)

Gözlem: ekran görüntüsü (+ numaralı kutu üst katmanı). Araçlar: `click`, `scroll`,
`wait`, `report_bug`, `finish`. Bütçe: adım, dolar, süre. Tekrar doğrulama: eylem kaydı
taze tarayıcıda aynı tohumla oynatılıp belirti tekrar ediyor mu.

## 6. Açık sorular (M0'da kapat)

1. ~~Ağ spec'i~~ **KAPANDI (2026-11-03):** AppLovin (tek HTML ≤5 MB, base64 gömülü, harici ağ yok,
   MRAID 2.0, `mraid.open()`, iki yönelim, ilk dokunuşta yönlendirme yok) resmî dokümandan
   doğrulandı. Meta'nın 2 MB iddiası ve TikTok/Google kuralları hâlâ doğrulanmadı (kapsam dışı).
2. ~~Üretici modeli~~ **KAPANDI (2026-11-04):** model artık kod değil config üretir; üretici `gemma4:26b` (hız), ilk denemede serbest kod
   kapı geçme 2/10 olduğu için şablon yaklaşımına geçildi. Config üretiminde şema geçme oranı M1'de ölçülür; tutmazsa 32B-Instruct.
3. ~~LoRA~~ **ERTELENDİ (2026-11-04):** asset üretimi şimdilik kapsam dışı (M5, sonradan iyileştirme).
4. ~~VLM yargıç modeli~~ **KAPANDI (2026-11-04):** `qwen3-vl:32b-instruct` + prompt v2 (dondurulmuş test: yakalama %98, iyi-kabul %95).
   API VLM karşılaştırması yapılmadı (kapsam dışı).
5. Altın set etiketleme yöntemi: test-retest, kural etiketleriyle uyum veya ikinci okuyucu (PLAN.md'deki açık karar).
6. Kurgusal oyun/marka: ad, stil, CC0 asset paketi seçimi (Kenney vb., lisans doğrula).

## 7. Çıktı ölçütü (M0 tamam sayılır)

- Bu sözleşme onaylandı (2026-11-04); açık sorulardan 1, 2 ve 4 kapandı, 3 ertelendi (LoRA/asset, M5), 5 (altın set) kalıyor.
- El yazması bir playable G1-G14 kapılarından geçiyor (fixture'larla doğrulandı) (kasıtlı bozuk sürümler kalıyor).
- Serbest kod üretimi kıyas çizgisi olarak 8 modelle ölçüldü (spike 003); şablon üretimi M1'de ölçülür.
- ~~LoRA fizibilite raporu~~ ertelendi (M5); M0 çıkış koşulu değil.
