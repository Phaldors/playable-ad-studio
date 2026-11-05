# Deney 008: playtest ajanı (qwen3-vl 8B vs 32B)

Koşu: 2026-11-05, 28 koşu (2 model × 8 temiz oyun + 2 model × 6 kusurlu örnek), tek koşu, tek tohum. Protokol ve hipotezler `FREEZE.json`'da önceden donduruldu
(bir kez yeniden donduruldu: dedektör hatası, ilk 3 sonuç `_gecersiz_kosu1_*` altında). Ham veri `data/results.jsonl`; özet: `python analyze.py`.

## Sonuç (H1–H6)

| Hipotez | Sonuç | Kanıt |
| --- | --- | --- |
| H1: 32B, 8B'den fazla ilerler (basit modüller) | **Destekleniyor (zayıf, n=5)** | 32B 2 oyun kazandı (tap_score, drag_drop), 8B 1 (tap_score); ortalama ilerleme basit 5 modülde ~%53 vs ~%30. Catch ve runner'da ikisi de 0 |
| H2: hiçbiri memory ve bottle_sort'u kazanamaz | **Destekleniyor** | memory 2/6 ve 2/6; bottle_sort 0/4 ve 0/4 |
| H3: kolay kusurların ≥%80'i araçla yakalanır | **REDDEDİLDİ** | 2/4 (%50), iki modelde de aynı: `js_error` ve `store_opened_on_non_cta` yakalandı; `bad_static` ve `mut_tap_dead` KAÇTI |
| H4: temiz 16 koşuda ≤1 yanlış alarm | **Destekleniyor (sınırda)** | 1/16: 32B match3 `unresponsive` (8B aynı oyunda 30 puan aldı: oyun çalışıyor, ajan sürüklemeyi tutturamadı) |
| H5: zor kusurlar araç bulgusu üretmez, ajan iddiaları doğrulanmamış etiketli | **Destekleniyor** | `mut_runner_nojump`, `mut_bottle_nopour`: araç bulgusu yok |
| H6: tekrar oynatma aynı son skoru verir (≥%90) | **Destekleniyor** | 27/28 (%96); fark: 32B sort (sonuç aynı, skor farklı); araç bulguları 14/15 yeniden üretildi |

## Dürüst yorum
- **Araç ölçümleri (js_error, mağaza kötüye kullanımı) güvenilir ve modelden bağımsız**, ama kapsamı dar: "donuk ekran" ve "ölü dokunma" gibi kusurları araç yakalamıyor (H3 reddi). Bu ölçümleri eklemek (ör. etkileşim sonrası ekran/skor değişimi eşiği) ayrı, ölçülmesi gereken bir iş.
- **Ajan iddiaları gürültülü:** 32B neredeyse her koşuda, temiz oyunlarda da, "PLAY FREE butonu yanıt vermiyor" gibi iddialar üretti (oyun başında CTA'nın bir şey yapmaması beklenen davranış). Bu iddiaları uyarı olarak göstermek yanlış alarm yağdırır; yalnız araç bulguları gösterilmeli. İddia doğruluğu elle sınıflanmadı.
- **Catch/runner'da skor 0 bir model zayıflığı kanıtı değil:** saat donuk, hareketli hedef/refleks ölçülmüyor (bilinen sınır).
- **n çok küçük** (tek tohum, tek koşu): güven aralığı yok, tablo betimleyici. H1 ve H4 bu yüzden kesin değil.
- **Maliyet:** 32B ortalama 633 sn/oyun, 8B 153 sn/oyun (~4 kat). Kusur yakalamada ikisi eşit (2/4).

## Karar önerisi (Arda'nın onayına)
1. `--playtest` hatta eklenirse **8B** ile, yalnız **araç bulgularını** uyarı olarak göster (ajan iddiaları göstermeden/etiketli "doğrulanmamış" olarak gizli bölümde).
2. Önce araç dedektörlerine "ekran/skor hiç değişmedi" kontrolü eklenip bu deney kusur setinde yeniden ölçülmeli (H3'ü gerçekten test etmek için).
