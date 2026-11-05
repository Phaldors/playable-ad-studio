# Spike 005: Kontrast aracının onarım başarısına etkisi

**Soru:** reddedilen config'in geri bildirimine kontrast aracının ölçülmüş değerleri ve düzeltme önerisi eklenirse onarım başarısı artar mı?
**Düzen (eşleştirilmiş):** spike 004'ün 20 brief'i, modül = altın etiket. Her brief için tek ilk taslak; geçersizse iki koşula dallanır, her biri ≤2 onarım turu alır.
A = yalnız doğrulama hataları. B = hatalar + `studio.tools.contrast_feedback` (ölçülmüş oran, `try cta_fg #…` önerisi).
Dosyalar: `run.py`, `analyze.py`, `FREEZE.json` (dondurma), `out/<model>/results.json`.

## Sonuçlar (2026-11-04, tek koşu; onarım gereken brief'ler üzerinden, Wilson %95)

| Model | Onarım gereken | 1 tur: A → B | 2 tur: A → B | 2 turda yalnız-B / yalnız-A | işaret testi p (2 tur) |
|---|---|---|---|---|---|
| gemma4:26b | 19/20 | 89% → 63% | 100% → 100% | 0 / 0 | 1,0 |
| qwen3-vl:32b-instruct | 17/20 | 65% → 47% | 82% → 94% | 2 / 0 | 0,50 |
| qwen3:30b-a3b | 20/20 | 5% → 35% | 5% → **80%** | 15 / 0 | <0,001 |

Ortalama onarım turu: gemma A 1,11 / B 1,37; 32B A 1,35 / B 1,53; qwen3:30b A 1,95 / B 1,65.

## Bulgular
- **Etki modele bağlı.** Zayıf onarıcı qwen3:30b-a3b'yi kurtarıyor (aynı renkleri tekrarlamak yerine önerilen hex'i kullanıyor); gemma ve 32B'de 2 tur sonunda fark anlamlı değil.
- **Gemma ve 32B'de 1 tur sonrası B daha düşük** (63% vs 89%; 47% vs 65%), anlamlı değil (p=0,125; 0,58). Sebebi ölçülmedi. Olası ama doğrulanmamış açıklama: `cta_bg` önerisi `cta_fg`'yi yeniden bozuyor ve ek tur gerekiyor.
- qwen3:30b'de kalan 4 başarısızlık kontrast dışı (emoji alanına kelime, yasaklı kelime): araç yalnız kontrastı çözer.
- İlk denemede geçerlilik koşuldan bağımsız (aracın ilk istemde olmadığı bir tasarım): gemma 5%, 32B 15%, qwen3:30b 0%.

## Sınırlar
- n ≤ 20, tek koşu, tek seed; onarım gereken brief sayısı 17-20. Gemma ve 32B için "araç gereksiz/zararlı" diyecek kanıt yok, yalnızca "bu ölçümde fayda görünmüyor".
- Yalnız onarım aşaması: aracı ilk isteme koymak veya doğrudan otomatik düzeltme (araç çıktısını LLM'e sormadan uygulamak) denenmedi.
- Yalnız kontrast araç kapsamında; palet/metin kalitesi ölçülmedi.

## Karar
Orkestratör modeli gemma4:26b olduğu için araç onun sonucunu iyileştirmiyor. Aracı **varsayılan açık tutuyoruz**: 2 tur sonunda hiçbir modelde sonuç kötüleşmedi, zayıf model için büyük kazanç, gemma için maliyet ~0,26 tur (~0,5 sn). Gemma'da 1-tur düşüşünün nedeni ayrı bir deneyle incelenebilir.
