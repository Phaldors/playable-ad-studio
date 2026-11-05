# Spike 004: Orkestratör modeli testi (brief → modül seçimi → strict-schema config)

**Soru:** hangi yerel model brief'ten geçerli config üretiyor; onarım döngüsü ne kazandırıyor?
**Düzen:** 20 brief (`briefs.json`), 3 model, iki aşama (modül seçimi, sonra o modülün şemasıyla config), geçersizse doğrulama hata listesiyle
en fazla 2 onarım turu. `orch.py` (koşu), `gates_stage.py` (geçerli config'leri G1-G17'den geçirir), `analyze.py`, `FREEZE.json` (dondurma kaydı).

## Sonuçlar (2026-11-04, koşu 2; tek koşu, Wilson %95)

| Model | Modül seçimi | İlk denemede geçerli | Onarımla (≤2 tur) geçerli | Kapılar G1-G17 (geçerli config'li) | sn/brief |
|---|---|---|---|---|---|
| gemma4:26b | 20/20 | 5% [1-24] (1/20) | **100% [84-100] (20/20)** | 20/20 | 7 |
| qwen3-vl:32b-instruct | 20/20 | 15% [5-36] (3/20) | 85% [64-95] (17/20) | 17/17 | 52 |
| qwen3:30b-a3b | 20/20 | 0% [0-16] (0/20) | 5% [1-24] (1/20) | 1/1 | 9 |

CTA metni brief'teki gibi korundu (geçerli config'lerin hepsinde). Ortalama deneme: gemma 2,05; 32B 2,15; qwen3:30b 2,95.

## Bulgular
- **İlk denemedeki hatanın neredeyse tamamı CTA yazı/zemin kontrastı** (2,7-4,1 < 4,5): modeller iki rengin kontrastını kafadan hesaplayamıyor.
- **Geri bildirimli onarım kritik:** tek seferlik çağrı %0-15 geçerliyken gemma 2 turda %100'e çıktı. qwen3:30b-a3b onarımda yeni renk bulamadı
  (3 turda da reddedildi); orkestratör olarak elenir.
- Geçerli config'lerin tamamı render edilip G1-G17'den geçti: şema+kural doğrulaması gerçek kapı sonuçlarıyla tutarlı.
- Modül seçimi bu brief'lerle ayırt edici değil (hepsi 20/20); brief'ler kolaydı.

## Sınırlar (önemli)
- **Altın modül etiketlerini brief'leri yazan (Claude) belirledi**, Arda gözden geçirmedi: yazar yanlılığı. Brief'ler mekanik betimlemesi içerdiği için seçim kolay; zor/belirsiz brief yok.
- n=20, tek koşu, tek seed; gemma ile 32B'nin onarım farkı (100% vs 85%) aralıkları örtüştüğü için kesin değil.
- Palet/metin **kalitesi** ölçülmedi, yalnızca geçerlilik; kontrast sorununu kural tabanlı bir renk önericisi deterministik çözerdi (taban çizgisi: kural tabanlı seçici henüz koşturulmadı).
- Koşu 1 geçersiz (harness `module` alanını eklemiyordu); düzeltilip yeniden koşuldu. Ayrıntı `FREEZE.json` ve `_gecersiz_kosu1_module_hatasi/`.

## Karar (planın önceden yazılan kuralıyla)
Plan: "sonuçlar ayrışmazsa hızlı ve yargıçtan farklı aileden olan seçilir (gemma4)". Gemma hem en hızlı hem onarımla en yüksek, ve yargıç (qwen3-vl) farklı aileden: **orkestratör/config üreticisi = gemma4:26b**.
Orkestratöre `check_contrast` aracı (ya da kural tabanlı renk önerisi) eklenmeli: ilk deneme hatalarının kaynağı bu.
