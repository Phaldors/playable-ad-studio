# Spike 002: VLM yargıç karşılaştırması

Tarih: 2026-11-03. **Durum: dev aşaması tamam; test koşusu YAPILMADI; model kararı BEKLEMEDE.**

Soru: aynı prompt ve aynı görsellerle yerel VLM'ler, oyun reklam karesindeki CTA kusurlarını
(düşük kontrast, kırpılma, küçük buton, örtü, buton yok) ne kadar yakalıyor ve iyi butonları ne
sıklıkla yanlışlıkla reddediyor?

## Düzen

- `gen_dataset.py`: 168 sentetik kare (dev 28, test 140), 7 sınıf. Etiketler kural tabanlı
  (WCAG kontrast, boyut oranı, çerçeve içinde kalma, örtü). Belirsiz kontrast bölgesi (2,0-3,0) dışarıda.
- `run_judge.py <data> <dev|test> <model> [tekrar] [v1|v2|v3]`: Ollama'ya sorar, model kimliğini
  (özet/digest) kaydeder. `analyze.py`: sınıf başına doğruluk, Wilson %95 aralığı, tutarlılık.
- Prompt'lar: v2 (katı, "şüphede false"), v3 (etiket kriterlerine hizalı, "yalnız açıkça kötüyse false").
- `data/` git dışı (seed'den yeniden üretilir). Ham dev sonuçları: `results_dev/`.
- `_gen1_covered_bug_yok_sayilir`: ilk veri üreticisiyle alınan, **geçersiz** sonuçlar (örtü görseli
  buton gibi görünüyordu). Karşılaştırmalarda kullanılmaz.

## Model kimlikleri (doğrulandı)

| Etiket | Özet | Not |
|---|---|---|
| `gemma4:26b` | `08ae7ec1744b` | vision+tools+thinking, Q4_K_M, 25,2B |
| `qwen3-vl:8b` / `32b` | `9cf69da2b16d` / `ff2e46876908` | **Thinking** sürümü (renderer `qwen3-vl-thinking`). Uzun prompt'ta `think=false` yetmedi, 20-50 sn/çağrı → bırakıldı |
| `qwen3-vl:8b-instruct` | `70e58e37beb1` | Instruct, Q4_K_M, 8,2B |
| `qwen3-vl:32b-instruct` | `c9a60b1a1a13` | Instruct, Q4_K_M, 33,4B |

## Dev sonuçları (sınıf başına 4 görsel × 3 tekrar; sıralama iddiası YOK)

| Model / prompt | Kusurlu yakalama | İyi kabul | sn/çağrı |
|---|---|---|---|
| gemma4:26b v2 | 100% | 62% | 1,4 |
| gemma4:26b v3 | 87% | 96% | 1,3 |
| qwen3-vl:8b-instruct v2 | 75% | 100% | 2,8 |
| qwen3-vl:8b-instruct v3 | 80% | 100% | 2,1 |
| qwen3-vl:32b-instruct v2 | 100% | 100% | 12,6 |
| qwen3-vl:32b-instruct v3 | 95% | 100% | 13,0 |

Alt kontrol dökümü (kusurda ilgili alt kontrolün doğru "false" demesi):

| | düşük kontrast | kırpılma | küçük | örtülü | buton yok | iyide yanlış alarm |
|---|---|---|---|---|---|---|
| gemma4 v2 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 9/24 |
| gemma4 v3 | 9/12 | 9/12 | 12/12 | 12/12 | 9/12 | 1/24 |
| 8B-instruct v2 | 12/12 | **0/12** | 9/12 | 12/12 | 12/12 | 0/24 |
| 8B-instruct v3 | 6/12 | **0/12** | 12/12 | 12/12 | 12/12 | 0/24 |
| 32B-instruct v2 | 12/12 | 12/12 | 12/12 | 1/12* | 12/12 | 0/24 |
| 32B-instruct v3 | 9/12 | 12/12 | 12/12 | 0/12* | 12/12 | 0/24 |

\* 32B örtüyü `cta_present=false` ile yakalıyor (örtülü butonu "yok" sayıyor), `not_covered` ile değil;
toplam yakalama bu yüzden yine %100.

## Bulgular

- Yapısal görünenler: (1) 8B-Instruct kırpılmayı göremiyor (iki prompt'ta 0/12); (2) Gemma4'ün çalışma noktası
  prompt katılığına çok bağımlı (yakalama %100→87, iyi-kabul %62→96); (3) 32B'de gözlenen başarısızlık biçimi yok.
- Prompt'un katılığı yargıç seçimi kadar belirleyici: tek sayıyla değil ödünleşim eğrisi raporlanmalı.
- Instruct, Thinking'ten hem çok daha hızlı (2-13 sn vs 20-50 sn) hem de benchmark'larda algı/OCR'da eşit veya iyi.
- Sıcaklık 0,2'de tekrarlar neredeyse aynı cevap veriyor (tutarlılık 26-28/28); tekrar yerine görsel sayısı artırılmalı.

## Sınırlar

Sınıf başına 4 görsel (tekrarlar bağımsız değil, aralıklar dar görünüyor); sentetik ve tek çizim kodu;
prompt v3 dev'de yazıldı; gerçek reklam karesi yok; tek buton kusuru türü.

## Test sonuçları (dondurulmuş test seti, 140 görsel: 100 kusurlu / 40 iyi; 2026-11-04)

Yakalama = kusurlu görselde "reddet" oranı; iyi-kabul = iyi görselde "kabul" oranı. Wilson %95 aralıkları analyze.py çıktısında.
Gemma ve 8B ×2 tekrar, 32B ×1 tekrar (tekrarlar bağımsız değil, N görsel sayısıdır).

| Model | Prompt | Yakalama | İyi-kabul | Ort. süre |
| --- | --- | --- | --- | --- |
| gemma4:26b | v2 | %97 (194/200) | %72 (58/80) | 1,3 sn |
| gemma4:26b | v3 | %90 (180/200) | %100 (80/80) | 1,3 sn |
| qwen3-vl:32b-instruct | v2 | %98 (98/100) | %95 (38/40) | 17,9 sn |
| qwen3-vl:32b-instruct | v3 | %90 (90/100) | %100 (40/40) | 20,7 sn |
| qwen3-vl:8b-instruct | v2 | %79 (158/200) | %100 (80/80) | 2,9 sn |
| qwen3-vl:8b-instruct | v3 | %71 (142/200) | %90 (72/80) | 2,8 sn |

Sınıf bazında zayıf noktalar: 8B kırpılma (v2 %38, v3 %35), düşük kontrast (v3 %20) ve küçük buton (v2 %72);
32B v3 düşük kontrastta %50 (10/20); Gemma v3 düşük kontrastta %65, v2'de borderline-iyi %45 (yanlış alarm).

**Dev ile karşılaştırma:** dev'deki sıralama büyük ölçüde tutuyor (8B kırpılmayı göremiyor, Gemma'nın çalışma noktası
prompt'a bağlı). Ama v3 dev'de iyi görünürken testte düşük kontrastı kaçırıyor: v3, dev'de ayarlandığı için dev'e uydu;
v3 yakalamayı iyi-kabul karşılığında feda ediyor. Dev'de 32B v2 %100/%100 çıkmıştı, testte %98/%95: küçük bir düşüş, beklenen yön.

**Prompt ödünleşimi sabit:** v2 yakalamayı, v3 yanlış alarmı düşürüyor; hiçbir model iki ucu aynı anda %100 yapamadı.
Düşük kontrast, v3'te üç modelin de ortak zayıf noktası: bu kusur kural tabanlı ölçülmeli (WCAG oranı, kodda).

## KARAR (2026-11-04, Arda)

Seçim: yargıç = **`qwen3-vl:32b-instruct` + prompt v2**. Dayanak: dondurulmuş testte yakalama %98, iyi-kabul %95 (tek model ki iki ucu da yüksek).
Koşullar: kontrast/boyut/kırpılma kodla ölçülecek; 32B tek tekrar olduğu için aralıklar geniş; gerçek reklam karesiyle doğrulanmadı.

Önceki (bekleme) metni: bkz. git geçmişi.
