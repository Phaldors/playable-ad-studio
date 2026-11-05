# Spike 001: Gemma4 ile "CTA net görünüyor mu?" testi

Tarih: 2026-11-03. Model: `gemma4:26b` (Ollama, vision+tools, `think=false`, sıcaklık 0,2).

Amaç: yerel bir VLM, oyun reklam karesindeki CTA butonunun kusurlarını (düşük kontrast,
kırpılma, küçük boyut, örtü, yokluk) ayırt edebiliyor mu?

## Düzen

- `make_images.py` → ilk set (5 net + 5 kusurlu, 540x960 sentetik kare).
- `make_images_holdout.py` → hold-out set (3 net + 7 kusurlu), farklı renk/konum. Prompt'lar
  ilk setteki hatalar görüldükten sonra yazıldı; hold-out bu yüzden ayrı.
- `run_test2.py <klasör> <model> <v1|v2> <tekrar>` → v1: genel soru, v2: altı somut alt kontrol.
- `results_*.json`, `holdout/results_*.json` → ham sonuçlar.

## Sonuçlar (her görsel 2 tekrar)

| Set | Prompt | Net | Kusurlu | Toplam |
|---|---|---|---|---|
| İlk | v1 genel | 10/10 | 4/10 | 14/20 |
| İlk | v2 somut | 10/10 | 10/10 | 20/20 (prompt bu sete uydurulmuş, iyimser) |
| Hold-out | v1 genel | 6/6 | 8/14 | 14/20 |
| Hold-out | v2 somut | 6/6 | 12/14 | **18/20** |

Çağrı başına ~1,4 sn, geçersiz JSON yok. İki tekrar arasında fark görülmedi.

## Çıkarımlar

- Genel "net görünüyor mu?" sorusunda model evet demeye eğilimli; yokluk ve örtüyü yakalıyor,
  kontrast/kırpılma/boyutu kaçırıyor.
- Kriterleri tek tek sormak hold-out'ta %70 → %90 getirdi ve hangi kontrolün başarısız
  olduğunu veriyor (rapor gerekçesi için değerli).
- Tek kaçırılan: alttan hafif kesik buton (yaklaşık %80 görünür); etiket de tartışmalı.

## Sınırlar

- 20 görsel, kusur türü başına 2-3 örnek: güven aralıkları geniş.
- "Şüphede yanlış de" talimatı muhafazakâr; **sınırda iyi butonlar denenmedi**, yanlış alarm
  oranı ölçülmedi.
- Sentetik ve aynı çizim kodundan; gerçek reklam karelerine genelleme iddiası yok.
- Tek model, tek prompt ailesi.

## Sıradaki

1. Sınırda iyi örnekler ekle, yanlış alarm oranını ölç.
2. Deterministik kontrolleri (kontrast, kutu sınırı, boyut) yaz, VLM ile karşılaştır.
3. Kusur türü başına 10+ varyant (otomatik üretim).
