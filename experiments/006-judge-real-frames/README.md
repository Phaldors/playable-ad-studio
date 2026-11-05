# Spike 006 (M3'ün ilk işi): yargıç gerçek üretilmiş playable karelerinde

**Soru:** spike 002'de sentetik CTA karelerinde ölçülen yargıç (`qwen3-vl:32b-instruct` + prompt v2, yakalama %98 / iyi-kabul %95) bizim playable'larının ekran görüntülerinde de çalışıyor mu?
**Düzen:** `make_dataset.py` (294 kare: 84 iyi + 5 kusur × 42; 7 modül × 6 varyant × 2 yönelim; kusurlar CSS ile enjekte, etiket yapıdan), `run_judge.py` (prompt ve şema spike 002 ile birebir), `analyze.py`, `FREEZE.json`. Tek dondurulmuş koşu, tek tekrar.

## Sonuçlar (2026-11-04, Wilson %95)

| Sınıf | Sonuç |
|---|---|
| iyi kareler | iyi-kabul **100% [96-100] (84/84)** |
| düşük kontrast | yakalama 79% [64-88] (33/42) |
| minik CTA | 100% [92-100] (42/42) |
| kırpılmış CTA | 100% [92-100] (42/42) |
| CTA yok | 100% [92-100] (42/42) |
| **örtülü CTA** | **7% [2-19] (3/42)** |
| **Toplam kusurlu** | **yakalama 77% [71-82] (162/210)** |

Yönelim: dikey yakalama 74%, yatay 80%. Modül başına yakalama %67-83 (memory en düşük); hepsinde iyi-kabul %100. Ortalama süre 16,6 sn/kare. Geçersiz çağrı yok.
Alt kontroller yapıya uyuyor: tiny → `large_enough`, clipped → `fully_inside_frame`, missing → `cta_present`, low_contrast → `strong_contrast`.

## Bulgular
- **Örtülü sınıfı yargıcı kandırdı (3/42).** Enjekte edilen yarı saydam siyah banner (%80) CTA'yı tamamen gizlemiyor: yargıç "CTA görünür, banner alt yazı" diyor (gerekçelerde 'Swipe up for more offers' CTA'nın alt metni sayılıyor). Spike 002'de örtü opak bir modal karttı (%100 yakalama); burada örtü yarı saydam ve etiket/tanım tartışmalı (insan da CTA'yı soluk görür). Bu yüzden bu sınıf yargıç güvenilirliğinin temiz bir kanıtı değil; **örtü zaten deterministik G8 ile yakalanıyor** (`elementFromPoint`), yargıca bırakılmaz.
- **Düşük kontrast 9 kare kaçtı; 8'i `#1b2a49` (koyu mavi, temel palet) zeminde** (bu zeminde 17/25 yakalama, diğer zeminlerde 16/17). Kaçan ve yakalanan karelerin ölçülmüş kontrastları aynı aralıkta (CTA/zemin 1,25-1,36; yazı/CTA 1,30-1,46): kontrast değeri ayırt etmiyor, zemin rengi/algı etkisi var. Kontrast zaten kodla ölçülüyor (G6, `check_contrast`).
- Yanlış alarm yok: 84/84 iyi kare kabul edildi.
- Post-hoc (sonuçlara bakıldıktan sonra, tartışmalı sınıf dışarıda bırakılarak): örtü hariç 4 kusurda yakalama 159/168 = 95%. Bu bir seçim sonrası sayıdır, ana sonuç yukarıdaki 77%.

## Sınırlar
- Kusurlar yapay ve CSS ile enjekte; etiketleri ben yapıdan türettim, insan etiketleyici yok. Gerçek hatalı playable'lar, oynanış sırasındaki kareler ölçülmedi.
- Tek koşu, tek tekrar; 32B tek model (Gemma/8B bu veri setinde koşturulmadı).
- Kare ilk durumun statik görüntüsü.

## Sonuç (rol dağılımı)
Yargıç geometri/kontrast/örtü gibi ölçülebilir şeylerde kodun yerini tutmuyor (örtüde fiilen kaçırdı, kontrastta koyu zeminde kaçırdı); bu kusurlar deterministik kapılarda kalmalı (G5-G8). Yargıç yalnız anlamsal soruda (hook netliği, ton, marka uyumu) ve kapıları geçmiş playable'ların son kontrolünde anlamlı; bu anlamsal sorular **henüz ölçülmedi** (altın set gerekir).
