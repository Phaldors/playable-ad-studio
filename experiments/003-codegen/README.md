# Spike 003: Playable kodu üretimi (model × brief → G1-G14 kapıları)

Tarih: 2026-11-03. **Durum: ilk koşu tamam (4 yerel model, 10 brief, seed 1, tek üretim); `qwen3-coder:30b` ve
gpt-oss denenmedi (kurulu değil).**

Soru: yerel bir model, sabit bir sözleşmeyle (AppLovin tarzı: tek HTML, gömülü kaynak, MRAID 2.0, `id="cta"` CTA,
dikey+yatay, ilk dokunuşta mağaza yok) tek dosya playable üretebiliyor mu ve kaç tanesi otomatik kapılardan geçiyor?

## Düzen

- `briefs.json`: 10 kurgusal oyun brief'i. `gen.py`: Ollama üretici (system prompt = sözleşme; `num_predict` 9000,
  sıcaklık 0,4, seed 1; ilk 4 koşu 14000 sınırıyla yapıldı, başarılı çıktılar <3200 token olduğu için etkisi yok).
- `gates.py`: Playwright + sistem Chrome'u, MRAID stub'ı, harici istek engelleme. Dikey 390x844 ve yatay 844x390.
- `make_fixtures.py` + `validate_gates.py`: el yazması iyi playable ve 9 kasıtlı bozuk sürüm; **denetleyicinin kendisi
  doğrulandı** (iyi fixture hiçbir kapıda kalmıyor, her bozuk fixture beklenen kapıda kalıyor).
- `run_spike.py <model> [n] [seed]`, `recheck.py <klasör>` (üretimi tekrarlamadan yeniden denetim), `summarize.py`.
- `out/<model>/`: üretilen HTML'ler ve `results.json`.

## Sonuçlar (10 brief, tek üretim; Wilson %95)

| Model | HTML çıkan | Kapılar tam (G6 net-kusur) | Kapılar tam (G6 sıkı 3:1) | sn/üretim | tok/s |
|---|---|---|---|---|---|
| gemma4:26b | 100% (10/10) | 20% [6-51] (2/10) | 20% (2/10) | 25 | 99 |
| qwen3:30b-a3b | 100% (10/10) | 30% [11-60] (3/10) | 0% (0/10) | 106 | 79 |
| qwen3-vl:8b-instruct | **20% (2/10)** | 0% (0/10) | 0% (0/10) | 274 | 44 |
| qwen3-vl:32b-instruct | 90% (9/10) | **60% [31-83] (6/10)** | 20% [6-51] (2/10) | 230 | 13 |

Aralıklar geniş ve örtüşüyor: **hiçbir ikili karşılaştırma istatistiksel olarak ayrışmıyor** (n=10, tek üretim).

Kapı bazında kalma sayısı (HTML'li playable başına; dikey/yatay birleşik), öne çıkanlar:

| Kapı | gemma4 | qwen3:30b | 8B-inst | 32B-inst |
|---|---|---|---|---|
| G3d CTA `mraid.open` çağırmıyor | 3/10 | 5/10 | 1/2 | 1/9 |
| G6 kontrast (net kusur) | 3/10 | 3/10 | 1/2 | 0/9 |
| G8 CTA örtülü | 3/10 | 1/10 | 1/2 | 0/9 |
| Gp oynanabilir değil | 3/10 | 5/10 | 2/2 | 1/9 |
| G7 boyut (yatay) | 1/10 | 1/10 | 0/2 | 2/9 |

## Ek koşular (2026-11-04; aynı 10 brief, seed 1, tek üretim)

| Model | Limit | HTML çıkan | Kapılar tam (net-kusur G6) | Sıkı 3:1 | sn/üretim | Kesilen | Ort. düşünme (karakter) |
|---|---|---|---|---|---|---|---|
| qwen3-coder:30b | 9000 | 10/10 | 2/10 | 0/10 | 49 | 0 | 0 |
| gpt-oss:20b | 9000 | 6/10 | 3/10 | 0/10 | 135 | 4 | 29839 |
| gpt-oss:20b | 20000 | 8/10 | 3/10 | 0/10 | 171 | 2 | 41568 |
| qwen3:30b-a3b | 9000 | 10/10 | 3/10 | 0/10 | 106 | 3 | 0 |
| qwen3:30b-a3b | 20000 | 10/10 | 3/10 | 0/10 | 111 | 0 | 0 |

- Üretim sınırını 20.000'e çıkarmak qwen3:30b-a3b'de kesilmeyi 3→0 yaptı ama kapı sonucunu değiştirmedi (3/10); gpt-oss'ta
  HTML çıkan 6→8 oldu, 2 üretim yine kesildi, düşünme tokenları sınırı yiyor ve sınırla büyüyor. Kapılardan tam geçen 3/10 kaldı.
- Hiçbir model çifti ayrışmıyor (n=10, tek üretim). Önde görünen yine 32B-Instruct (6/10), ama 230 sn/üretim.
- Süreler, koşular sırasında model indirmeleri/başka iş olduysa biraz yukarıda olabilir; kapı sayılarını etkilemez.
- Ortak zayıf kapılar: G3d (CTA mraid.open), G6 kontrast, Gp: model seçiminden çok prompt/otomatik düzeltme sorunu.

## Bulgular

- **8B-Instruct kod üretiminde kullanılamaz:** 10 üretimin 8'inde 14000 token sınırında kesildi (HTML çıkmadı), muhtemelen
  tekrar döngüsü (ayrıntıya bakılmadı).
- **32B-Instruct en yüksek geçiş oranı** (6/10) ama en yavaş (13 tok/s, ~4 dk/playable); Gemma4 ~10× hızlı, geçiş %20.
- **Sıkı 3:1 kontrast** hemen herkesi eliyor (butonlar çoğunlukla 2,5-3,0 aralığında; bkz. eşik notu).
- **Gerçek model hataları (elle doğrulandı):**
  - *Gp:* gemma4 `b08_catch`: oyun alanında `touchstart` + `preventDefault` kullanılmış, START düğmesi **dokunmatik
    cihazda çalışmıyor** (fare tıklaması ekranın %96'sını değiştiriyor, dokunuş %0). Fare tabanlı bir test bunu kaçırırdı.
  - *G3d:* gemma4 `b05_sort`: MRAID hazırsa `mraid.open` yerine `window.open` çağırıyor (talimata aykırı).
  - Dört izole G3d vakasında (gemma b05, qwen3 b02/b06, 32B b06) hem dokunma hem fare ile 0 `mraid.open`.

## Ölçüm aletinin geçerliliği ve değişiklik kaydı (dürüstlük notu)

- İlk denetleyicide iki araç hatası bulunup düzeltildi (statik `G3s` çok harfi harfine; doğrulayıcı eşleştirme hatası).
- `G6` eşiği **üç kez** değişti ve her seferinde sonuçları gördükten sonra: 4,5:1 → 3:1 (pilot) → şimdiki ikili
  görünüm (net kusur: buton/çevre ≥1,6 ve yazı/buton ≥2,0; sıkı: ikisi ≥3,0). 1,6-3,0 bölgesi spike 002'de de belirsiz
  olarak dışarıda bırakılmıştı. İki görünüm de raporlanıyor; "doğru eşik" iddiası yok. Net-kusur eşiği (yazı ≥2,0) keyfidir.
- `Gp` (oynanabilir): ilk sürüm sabit 9 noktaya dokunuyordu (küçük oyunlarda yanlış negatif); v2: DOM'daki tıklanabilir
  öğelere iki tur dokunur, boşta değişim tabanıyla kıyaslar. Başarısız bir vakada elle doğrulandı (gerçek hata).
  Başka vakalar (qwen3 b05/b07/b10, 32B b07) elle doğrulanmadı.
- `G11` (zamanlayıcı ilk etkileşimden sonra) otomatik ölçülmüyor; `G12` yalnızca medya elemanı kontrolü; `G13` WebGL yoksa N/A.
- Eksik: görsel kalite ve "iyi bir reklam mı" ölçülmüyor; yalnızca spec/işlev kapıları. Playable'lar gerçek ağda denenmedi.

## Sınırlar

n=10, seed 1, tek üretim (model içi varyans bilinmiyor); brief'ler tek yazar; sistem istemi sabit (prompt duyarlılığı
ölçülmedi); sıcaklık 0,4; `qwen3:30b-a3b` aslında Thinking-2507 (hafıza notu) ve burada `think=false` ile çalıştı
(düşünme çıktısı kaydedilmedi); donanım: M5 Pro 48 GB; kontrast eşikleri keyfi/sonradan ayarlı (yukarıya bakın).

## Sıradaki

1. `qwen3-coder:30b` (19 GB, onay gerekir) ve `gpt-oss:20b` (14 GB) ekle.
2. Örnek sayısını artır: brief başına 3 seed (30 üretim/model), model içi varyansı ölç.
3. Üretici istemini bozma ile ölç (sözleşme maddelerini azalt/artır) ve "kapılara bakıp otomatik düzelt" (revizyon
   döngüsü) deneyi: kapı raporunu modele geri verince geçiş oranı ne kadar artıyor? Bu, projenin asıl hipotezi.
