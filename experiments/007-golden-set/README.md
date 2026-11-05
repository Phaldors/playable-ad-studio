# Spike 007: Altın set, anlamsal etiketler (M3)

**Amaç:** yargıcın (VLM/LLM) asıl işi olacak anlamsal sorularda ne kadar güvenilir olduğunu, Arda'nın etiketleriyle ölçmek. Spike 006 geometri/kontrast/örtünün kodda kalması gerektiğini gösterdi; anlamsal sorular henüz ölçülmedi.

## Örnekler (60; `build_items.py`)
Her örnek: brief kartı + reklam (ilk kare ekran görüntüsü, "Oyna" ile oynanabilir) + reklamdaki metinler (başlık, hook, kazanma mesajı, CTA). Modül adı gösterilmez.
Kaynak türleri (etiketleyiciye gösterilmez, sunucunun verdiği veride yok; `data/items_private.json`'da):

| Tür | n | Nasıl üretildi |
|---|---|---|
| natural | 20 | spike 004'te gemma4:26b'nin kendi brief'i için yazdığı config |
| tone_swap | 15 | aynı modülden başka brief'in config'i (hook/win/palet/emoji farklı); başlık ve CTA bu brief'inkine düzeltildi |
| hook_mismatch | 10 | kendi config'i, ama hook başka bir modülün mekaniğini anlatıyor |
| brand_violation | 10 | kendi config'i, ama hook/win marka kuralındaki sözcüğü içeriyor |
| palette_swap | 5 | kendi config'i, rastgele başka palet (ton uyumsuzluğu olabilir) |

Sıra karışık (seed 7). 60 örneğin 20'si "doğal", 40'ı kasıtlı bozulmuş: sınıf dengesi yargıcı zorlamak için seçildi, gerçek bir üretim dağılımı değil.

## Sorular (her örnek için; `label_ui.html`)
1. **hook_clear** (evet / kısmen / hayır): hook ve ekran, oyuncuya ne yapacağını ilk 3 sn'de anlatıyor mu?
2. **tone_fit** (evet / kısmen / hayır): başlık, metinler, palet ve emojiler brief'in tonuna ve kitlesine uyuyor mu?
3. **brand_ok** (yok / var / emin değilim): yasaklı ifade veya kitleye uygunsuzluk var mı?
4. **mechanic_fit** (evet / kısmen / hayır): reklamdaki oyun brief'teki çekirdek mekaniği yansıtıyor mu?
5. **verdict** (kabul / revize / ret) + isteğe bağlı kısa neden + "emin değilim" kutusu. Cevap süresi (ms) de kaydedilir.

## Etiketleme yöntemi: test-retest (öneri, Arda onayı bekliyor)
Tek etiketleyici olduğu için kappa yerine **test-retest uyumu**: faz 1'de 60 örnek, **7 gün sonra** faz 2'de rastgele 15 örnek yeniden sorulur (`?faz=2`; sunucu faz 1 bitmeden ve 7 gün dolmadan kilitli tutar). Etiketleyicinin kendi tutarlılığı, yargıç uyumunun üst sınırını verir. İkinci bir okuyucu bulunursa 20-30 örnek için eklenir.

## Nasıl çalıştırılır
```bash
python3 experiments/007-golden-set/label_server.py 8766   # → http://localhost:8766
```
Etiketler `labels/labels.jsonl` dosyasına eklenir (aynı örnek için son kayıt geçerli, geçmiş korunur). Ara verip devam edebilirsin, "Önceki" ile düzeltebilirsin.

## Sonra ne yapılacak (etiketlerden sonra)
Yargıç (32B) aynı 60 örneğe aynı sorularla (ekran + metin) sorulacak; yargıç-Arda uyumu (doğruluk, Cohen kappa) ve etiketleyici tutarlılığı (faz 2) karşılaştırılacak; taban çizgileri: çoğunluk sınıfı, rastgele, yalnız-metin LLM, kural tabanlı yasaklı-ifade kontrolü.

## Sınırlar (baştan)
- **Etiketleyici yapıyı biliyor** (bozulmuş örnekler olduğunu): körlenmiş değil, yanlılık riski var; sıra karışık ve tür gösterilmiyor.
- **Brief'leri, config'leri ve bozma kurallarını ben ürettim**: yazar yanlılığı; kasıtlı ihlaller belirgin (özellikle brand_violation), zor sınır vakaları az.
- Tek etiketleyici, 60 örnek; aralıklar geniş olacak. Palet/ton gibi öznel sorular etiketleyiciye bağlı.

## Sonuçlar (2026-11-05, 42 etiket, tek frozen koşu — FREEZE.json)
Yargıç: qwen3-vl:32b-instruct (digest c9a60b1a1a13), tek prompt. Ham çıktı: `data/analyze_out.txt`.

| Soru | Uyum (GA) | Çoğunluk tabanı | Kappa |
| --- | --- | --- | --- |
| hook_clear | %69 (54–81) | %100 | tanımsız* |
| tone_fit | %74 (59–85) | %88 | 0.04 |
| brand_ok | %100 (92–100) | %81 | 1.00 |
| mechanic_fit | %74 (59–85) | %90 | -0.01 |
| verdict | %57 (42–71) | %60 | 0.21 |

*insan etiketinde 42/42 "evet": varyans yok.

- **Marka sorusu:** yargıç 8/8 ihlali yakalar, 0/34 yanlış alarm. Ama kural tabanlı kelime eşleşmesi de aynı (8/8, 0/34): yargıç bu setteki ihlallerde kurala bir şey eklemiyor (ihlaller birebir yasaklı kelime).
- **Diğer sorular:** hepsi çoğunluk tabanının altında veya eşit, kappa ≈ 0. Yargıç tek başına insan yerine geçemez.
- **Yargıç aşırı katı:** verdict'te insan "kabul" dediği 7 öğeye ret/revize; hook_clear'da 10 "hayır", bunların 6'sı marka ihlali örnekleri (yargıç marka ihlalini hook anlaşılırlığıyla karıştırıyor).
- **İnsan etiketi mükemmel altın değil:** yargıç g41'de ("Jump over everything!" bir match3 reklamında) ve g01'de ("animal pairs" metni, oyun "Fruit Match") gerçek hook–mekanik uyumsuzluğu yakaladı; insan ikisine de hook_clear=evet demişti. hook_mismatch öğelerinde insan 6/6 evet/evet.
- **Bilinen sınırlar:** tek etiketleyici, n=42, test-retest yapılmadı, hook–mekanik uyumunu ölçen ayrı soru yok, enjekte ihlaller birebir kelime olduğu için marka sorusu kolay, ilk kare oyunun tamamını göstermiyor (g40: hook "bombs" diyor, kare yalnız sepet).

## Hook–oyun uyumu (ikinci deney, 2026-11-05, 42 öğe, tek frozen koşu)
Soru: "Hook'un söylediği şeyi ekrandaki oyunda yapabiliyor musun?" (insan: `labels/hook_match.jsonl`, yargıç: `run_judge_hook.py`; ham çıktı `data/analyze_hook_out.txt`).
- 3 sınıf uyum %60 (GA 44–73), çoğunluk tabanı %74, kappa 0.23. İkili (evet dışı = sorunlu): insanın sorunlu bulduğu 11 öğenin **10'unu yakaladı** (recall %91), temiz 31 öğenin **10'unu fazladan işaretledi** (kesinlik ~%50); ikili kappa 0.46.
- Fazla işaretlerin çoğu **statik ilk kare sınırı**: runner/catch hook'ları ("Tap to jump", "Catch gems") için kareyde eylem görünmüyor, yargıç "hayır" diyor (g05, g07, g16, g18, g21, g29, g40; drag_drop g36: "statik ikonlar").
- Yargıç haklı olup insanın kaçırdığı: g01 ("animal pairs" metni, oyun Fruit Match). Muhtemel insan tutarsızlığı: g24 ("Drugs made fun!", insan "evet"; aynı kalıptaki diğer 7 ihlal örneğine "hayır"). g17 ("Weight loss made fun!" sort'ta yiyecek ayrıştırma) yargıç "evet", tartışmalı.
- Enjekte `hook_mismatch` temiz gerçek değil: 6'dan 2'sinde insan "evet" (g23, g28).
- Sınırlar: tek etiketleyici, n=42, 37/42 etiket 4 sn altında (çoğu oynamadan), g41/g01 kontaminasyonu (FREEZE.json), yargıç yalnız ilk kareyi görüyor.
- **Sonuç:** yargıç hook uyumsuzluğunda iyi bir *işaretleyici* (yüksek recall) ama karar verici değil. Sonraki adım: yargıca oyundan etkileşim sonrası kareler vermek (aynı soru, ayrı deney).

## Çok kareli hook uyumu (üçüncü deney, 2026-11-05, aynı 42 öğe; ham çıktı `data/analyze_hookmulti_out.txt`)
Girdi: ilk kare + otomatik test oyuncusuyla 3 oyun karesi (`capture_frames.py`); prompt'ta kare tarifi + "plausible action counts" cümlesi (iki değişiklik birlikte, ayrıştırılamaz; ikincisi tek kareli sonuçlara bakıldıktan sonra eklendi).

| | 3 sınıf uyum | κ | ikili yakalama | ikili fazla işaret | ikili κ |
| --- | --- | --- | --- | --- | --- |
| tek kare | %60 (44–73) | 0.23 | 10/11 | 10/31 | 0.46 |
| çok kare | %74 (59–85) | 0.30 | 5/11 | 4/31 | 0.35 |

- Hipotez ("fazla işaretler azalır, yakalama korunur"): **yarım tuttu.** Fazla işaret 10→4 (catch 4→1, runner 4→2, drag_drop 1→0) ama yakalama 10/11→5/11.
- Kaybedilen yakalamalar: g02, g09, g13, g30, g35 (insan "sorunlu", yargıç "evet"). Muhtemel sebep eklenen "makul eylem sayılır" cümlesi → yargıç gevşedi; kare sayısından mı cümleden mi geldiği bu koşuyla ayrılamaz.
- 3 sınıf uyum %74 = "hep evet" tabanı (%74): çok kareli yargıç tabanı geçmiyor.
- Öğe öğe: 6 düzeldi (g05, g07, g18, g21, g29, g36), 0 bozuldu (tam eşleşme ölçütüyle).
- Bilinen sınır: runner'da zıplama anı karelerde yok.
- **Sonuç:** kareler statik-kare kaynaklı fazla işaretleri gerçekten azaltıyor; ama bu prompt'la yakalama düştü. Temiz ayrıştırma için sıradaki deney: çok kare + cümle OLMADAN (ablasyon).

## Ablasyon: çok kare, "plausible action" cümlesi olmadan (2026-11-05; ham çıktı `data/analyze_ablation_out.txt`)
| koşu | 3 sınıf uyum (GA) | κ3 | yakalama | fazla işaret | ikili κ |
| --- | --- | --- | --- | --- | --- |
| tek kare | %60 (44–73) | 0.23 | 10/11 | 10/31 | 0.46 |
| çok kare + cümle | %74 (59–85) | 0.30 | 5/11 | 4/31 | 0.35 |
| **çok kare, cümlesiz** | **%81 (67–90)** | **0.55** | **9/11** | **3/31** | **0.70** |
- Önceden yazılan hipotez tuttu: yakalama 9/11'e döndü, fazla işaret 3/31'de kaldı. Yakalama kaybının sebebi kareler değil gevşetici cümleydi.
- Karelerin etkisi: statik-kare kaynaklı fazla işaretler düştü (catch 4→1, runner 4→1, drag_drop 1→0).
- Uyarılar: (1) aynı 42 öğede üç prompt denendi → seçim/aşırı uyum riski; doğrulama için hiç görülmemiş öğe gerekir (g43–g60 etiketsiz). (2) %81, "hep evet" tabanı %74'ün güven aralığı içinde (67–90): üstünlük göstergesel, kanıtlanmış değil. (3) tek etiketleyici, 37/42 etiket 4 sn altında. (4) runner'da zıplama anı karelerde yok.

## Doğrulama: g43–g60 (hiç görülmemiş 18 öğe, tek frozen koşu, 2026-11-05; ham çıktı `data/analyze_holdout_out.txt`)
Çok kareli + cümlesiz hakem, dev setinde seçilen prompt ve protokolle, **ön-kayıtlı ölçütlere** (FREEZE.json) karşı:
| ölçüt | sonuç | |
| --- | --- | --- |
| yakalama ≥ %70 | 5/6 = %83 (GA %44–97) | tuttu |
| fazla işaret ≤ %25 | 1/12 = %8 (GA %1–35) | tuttu |
| ikili κ ≥ 0.40 | 0.75 | tuttu |
3 sınıf uyum %72 (taban %67), κ3 = 0.46. Dev (g01–g42): yakalama 9/11, fazla işaret 3/31, ikili κ 0.70.
- Tek kaçırma: g47 (catch, "How fast are you?", insan "hayır", hakem "evet"). Tek fazla işaret: g55 (memory, "Find all the matching pairs!", insan "evet", hakem "hayır").
- **Okuma:** Sonuç dev bulgularıyla tutarlı; aşırı uyum işareti yok. Ama n çok küçük (6 sorunlu, 12 temiz): güven aralıkları ölçütleri aşıyor (yakalama alt sınırı %44, fazla işaret üst sınırı %35), yani ölçütler yalnızca nokta tahmininde tuttu. Kesin iddia değil, "tutarlı" denir.
- Sınırlar: insan hook etiketlerinin 17/18'i 4 sn altında (medyan 1–2 sn; oynanmadan), etiketleyici hakem sonuçlarını ve örnekleri biliyordu (kontaminasyon), tek etiketleyici, runner'ın zıplama anı karelerde yok.
- Sonuç: hakem hook–oyun uyumunda **uyarı işaretleyici** olarak kullanılabilir (M4 arayüzündeki konumu), karar verici değil.

## Etiket denetimi (2026-11-05; ham çıktı `data/analyze_audit_out.txt`, kurallar FREEZE.json "etiket_denetimi")
Kör yeniden etiketleme, 23 öğe: 11 kural tabanlı çelişki, 3 hakem-işaretli (post_judge), 9 rastgele kontrol. Orijinal dosyalara dokunulmadı; `labels/audited_rule.json` ve `labels/audited_rule_postjudge.json` ayrı sürümler.
- **Etiketleme gürültüsü (kontrol 9 öğe × 6 soru):** 5/54 = %9 değişti; hook_clear, brand_ok, mechanic_fit, hook_match 0/9; **tone_fit 2/9, verdict 3/9** (karar sorusu en gürültülü: %33).
- **Kural tabanlı çelişkiler gerçek hataydı:** 13 işaretli çiftin 12'si değişti (hook_clear "evet" → "hayır/kısmen" 11 öğede, g35 kararı kabul → ret). İlk turda hook_clear "ne yapacağını söylüyor mu" yerine okunabilirlik gibi okunmuştu.
- **Hakem-işaretli 8 çiftin yalnız 1'i değişti** (g24 evet → hayır); g01 ve g40'ta kör yeniden etiketleme orijinali doğruladı: oradaki hakem–insan farkı etiket hatası değil, hakemin farkı (g01'de hakem başlığa "Fruit" bakıp kartlardaki hayvanları kaçırmış olabilir).
- **Sonuçlara etkisi:** Hook hakemi sonuçları dayanıklı: dev 9/11 yakalama, 3/31 fazla işaret, ikili κ 0.70 aynı (kural sürümünde); post_judge ile 10/12, 2/30, κ 0.77 (tek öğe, g24); doğrulama seti değişmedi. **Ana hakem hook_clear uyumu %69 → %79, κ 0.00 → 0.50** (eski "hakem hook_clear'da başarısız" bulgusu büyük ölçüde insan etiket hatasıydı); verdict %57 → %60, κ 0.21 → 0.27; tone_fit ve mechanic_fit değişmedi (κ ≈ 0, taban yüksek). Verdict etiketi gürültülü (kontrollerde %33) ve oyun hatalarıyla karışmış: hakem değerlendirmesinde birincil ölçüt değil.
- Not (kabul edilmedi, kurala göre): işaretli olmayan cevaplardan g41 brand_ok yok → var (bu öğede yasaklı ifade yok; olası yeni hata), g30/g41 verdict kabul → ret.
