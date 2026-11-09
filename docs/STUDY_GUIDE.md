# Çalışma rehberi: Playable Ad Studio'yu savunabilmek

Bu rehber Arda için. Amaç: projeyi **kod açarak, kendi sözlerinle, "neden böyle" sorusuna cevap vererek** anlatabilmek. Bu projeyi birlikte kurduk; mülakatta "AI ile birlikte çalıştım, mimariyi şu nedenlerle seçtim, şunu şöyle doğruladım" demek hem doğru hem güçlü bir cümle. Bu rehber o cümlenin arkasını doldurur.

Kural: **ezberleme, anlat.** Her bölümü okuduktan sonra kapat, kendi sözlerinle yüksek sesle anlat. Takıldığın yer, çalışman gereken yerdir.

---

## 0. Önce 60 saniyelik anlatım (ezberlenecek tek şey)

> "Playable Ad Studio, bir marka brief'inden mobil oyun reklamı (playable ad) üreten, bunları gerçek bir tarayıcıda otomatik oynayıp test eden, ve insan onayına sunan yerel bir sistem. Önemli mimari kararım şu: LLM oyun kodu yazmıyor, yalnızca doğrulanmış bir config dolduruyor. İlk deneyimde LLM'in tüm oyunu yazmasını denedim, en iyi modelde bile 10'da 6'sı kapılardan geçti. Bu yüzden 12 elle yazılmış, test edilmiş oyun şablonu kurdum. Çıktı her zaman test edilmiş bir şablon olduğu için bozuk oyun riski düşüyor. Sonra 17 deterministik kapı gerçek Chrome'da dikey ve yatay çalışıyor, bir VLM hakem yalnızca anlamsal soruları uyarı olarak soruyor, ve insan onaylıyor ya da revize ediyor. Asıl iddiam ölçüm: hakemin ve kapıların bilinen kusurlar üzerinde ne kadar güvenilir olduğunu deneylerle ölçtüm."

İngilizce kısa hâli:
> "A local system that turns a brand brief into playable ads, tests them in a real browser, and puts them in front of a human. The key decision: the LLM never writes game code, it only fills a validated config. When I let it write the whole game, at most 6 of 10 passed my gates. So I built 12 hand-written templates, and measured how reliable the gates and the VLM judge are."

---

## 1. Büyük resim (harita)

```
brief.json ──► orchestrator (LangGraph + yerel LLM) ──► config (JSON, doğrulanmış)
                 │ doğrula → onar (en çok 2) → yeniden dene
                 ▼
         şablon (JS/CSS) + config ──► tek dosya HTML (render.py)
                 ▼
   kapılar G1–G17 (Playwright, gerçek Chrome, dikey + yatay)
                 ▼
   inceleme hazırlığı: yasaklı ifade uyarısı + VLM "hook oyuna uyuyor mu" hakemi
                 ▼
   stüdyo arayüzü: insan kararı (kabul / revize / ret) ──► revizyon döngüsü (≤3 tur)
```

Hangi dosya ne yapar:

| Parça | Dosya | Satır (yaklaşık) | Tek cümleyle |
| --- | --- | --- | --- |
| Config şeması | `studio/config.py` | 400 | Pydantic ile "geçerli bir config nedir"in tanımı; LLM'e geri verilecek hata mesajları burada doğuyor |
| LLM bağlantısı | `studio/llm.py` | 150 | Ollama'ya konuşur; config şemasından prompt üretir |
| Orkestratör | `studio/orchestrator.py` | 260 | LangGraph ile: modül seç → taslak → doğrula/onar → render+kapılar → varyantlar |
| Araçlar | `studio/tools.py` | 80 | Kontrast ölçme ve düzeltme (LLM'in sürekli yaptığı hata için) |
| Render | `studio/render.py` | 45 | Şablondaki `__TOKEN__` yerlerini config ile doldurup tek HTML yazar |
| Oyun şablonları | `studio/modules/*.js`, `ext_modules/` | değişken | 15 oyun; tohumlu rastgelelik; her biri `window.__ad` ile test kancası sunar |
| Kapılar | `studio/gates.py`, `checks.py` | 380 | Playwright ile ölçümler |
| Varyantlar | `studio/variants.py` | | Tek config'ten eksen eksen (renk, zorluk, ses...) varyant türetir |
| Revizyon | `studio/revise.py` | 170 | "Revize" kararı + istek → LLM config'i değiştirir → kapılar → yeni varyant |
| Tek komut | `studio/pipeline.py` | 155 | Orkestratör + inceleme hazırlığı + rapor |
| Arayüz | `review/server.py`, `jobs.py`, `home.html`, `ui.html` | | Standart kütüphane HTTP sunucusu, iş kuyruğu, iki sayfa |
| Deneyler | `experiments/002…009` | | Ölçümler ve sonuçları |
| Testler | `tests/` | ~360 test | Kapılar, oyun mantığı, orkestratör (sahte LLM), arayüz |

---

## 2. Parça parça: ne, neden, ne söylemelisin

### 2.1 Config şeması (`studio/config.py`) ← en önemli parça

**Ne yapar:** Pydantic modelleriyle bir oyunun config'inin hangi alanlara sahip olabileceğini ve hangi değerlerin geçerli olduğunu tanımlar. Örnek kurallar: Match-3'te `goal <= moves * 30` (yoksa kazanılamaz), `ice <= moves * 2`, Runner'da zıplama süresi engele göre yeterli olmalı, desteklenmeyen emoji reddedilir.

**Neden böyle:**
- LLM'in çıktısı bir JSON; `validate_config(raw)` geçerliyse `(config, [])`, değilse `(None, [hata mesajları])` döner.
- Hata mesajları İngilizce ve açık yazılmış, çünkü **LLM'e geri verilip düzeltmesi isteniyor** (onar döngüsü). Mesaj ne kadar net, LLM o kadar çabuk düzeltir.
- Yani şema hem kalite kapısı hem de LLM için talimat.

**Anlatabilmen gereken:** "Neden LLM kod yazmıyor?" sorusunun cevabı bu dosya: LLM'in özgürlüğünü alıyor, çıktısını makine tarafından doğrulanabilir hâle getiriyor.

**Alıştırma:** `Match3Params` içine yeni bir kural ekle (örneğin `moves >= 6`), hatalı bir config ile test yaz (`tests/test_config.py`'ye bak).

### 2.2 Orkestratör (`studio/orchestrator.py`)

**Ne yapar:** LangGraph durum grafı:

`pick_module` → `draft` → (doğrulama sonucuna göre: `render_check` | tekrar `draft` | `give_up`) → `render_check` → `variants` → bitiş.

- `draft`: LLM'den config iste, `validate_draft` ile doğrula; geçersizse hataları LLM'e geri ver, en çok 2 onarım (`max_repairs`).
- `apply_autofix`: LLM'in sürekli yaptığı hataları kod düzeltir (başlık/CTA'yı brief'ten al, kontrastı düzelt).
- `render_check`: HTML'i üret, kapılardan geçir. G6 (kontrast) kırılırsa `retry_cta_colors` başka CTA tonları dener.
- `variants`: geçen config'ten 4–15 varyant türet.

**Neden LangGraph:** dürüst cevap: bu akışı basit bir `while` döngüsüyle de yazabilirdim. LangGraph'ı seçme sebebim: durumlar ve geçişler açıkça tanımlı (dallanma görsel olarak okunuyor), ilanlarda istenen bir araç, ve ileride düğüm eklemek kolay. "Zorunlu değildi ama akışı okunur kıldı" demek doğru ve savunulabilir.

**Neden onar döngüsü:** spike 004'te gemma4:26b ilk denemede %0–15 geçerliydi (hata çoğunlukla CTA kontrastı), 2 onarımla %100'e çıktı.

**Alıştırma:** `tests/test_orchestrator.py`'yi oku. Sahte (fake) LLM nasıl kurulmuş? Yeni bir test yaz: LLM iki kez bozuk config verirse `give_up` olur mu?

### 2.3 Kapılar (`studio/gates.py`, `checks.py`)

**Ne yapar:** Playwright gerçek Chrome açar, HTML'i yükler, ölçer. Gerçek kapı adları:

G1 dosya boyutu · G2 tek dosya (harici istek yok) · G3 CTA `mraid.open` çağrısı · G4 hatasız yükleme · G5 ilk karede CTA çerçevede · G6 kontrast · G7 CTA boyutu · G8 CTA örtülü değil · G9 yönelim (dikey+yatay) · G10 ilk dokunuşta mağaza açılmıyor · G11 zamanlayıcı etkileşimden sonra (**otomatik değil, manuel**) · G12 ses ilk etkileşime kadar sessiz (Web Audio kaynaklarını sayar) · G13 WebGL yedeği (yalnız WebGL varsa; oyunlarımız WebGL kullanmaz, boş geçer) · G14 yüklenme süresi · G15 dokunmatik sürükleme · G16 tek `mraid.open` çağrısı · G17 config şemadan geçiyor.

**İki kapıyı derinlemesine bil:**

- **G6 kontrast:** CTA'nın dolgu rengini kenarlarından 3–6 piksel içeriden, çevre rengini 4–10 piksel dışarıdan örnekler, oranı hesaplar. (Jelly stilinde beyaz çerçeve bu örneklemeye girdiği için kapıyı kırmıştı: çözüm çerçeveyi dışa almak.) Eşik: buton/çevre ≥ 1,6 ve yazı/buton ≥ 2,0; sıkı 3:1 sadece bilgi.
- **Gp oynanabilirlik:** önce dokunmadan ekranın ne kadar değiştiğini ölçer (boşta taban), sonra öğelere ve ızgara noktalarına dokunur. Girdiye tepki, tabanı açıkça aşmalı. Sürekli hareket eden oyunlarda (runner, hareketli hedefler) skor değişimi de tepki sayılır.

**Neden böyle:** gerçek tarayıcı, çünkü reklam ağları böyle çalıştırır; kapılar kodda, çünkü deterministik ve tekrar edilebilir. Bir VLM geometri ve kontrastı kodun kadar güvenilir ölçemez (spike 006).

**Dürüstlük notu (önemli):** G6 eşiği ve Gp pilot sonuçlara bakılarak birkaç kez ayarlandı. Bunu saklama, söyle: "kapıların kendisi de doğrulanması gereken bir alet; 10 bilerek bozulmuş fixture ile doğruladım." Ayrıca: 17 kapının 15'i tam otomatik; G11 manuel, G13 bizim oyunlarda boş geçiyor. MRAID gerçek bir reklam ağında değil, kendi yazdığım bir stub'a karşı test edildi ve `sdk.py`'deki mağaza bağlantısı yer tutucu. Bunu bilmek, bir mülakatçının dışarıdan bulacağı şeyi sen söylemiş olmanı sağlar.

**Alıştırma:** `tests/test_gate_fixtures.py` ve `studio/fixtures.py`'yi oku. Yeni bir bozuk fixture ekle (örneğin CTA'sız bir HTML) ve hangi kapının kırıldığını gör.

### 2.4 Render (`studio/render.py`) ve oyun şablonları

**Ne yapar:** `base.html` şablonundaki `__BG__`, `__CONFIG__`, `__MODULE__` gibi yerleri config ve ilgili JS/CSS ile doldurur. Çıktı tek HTML dosyası (harici hiçbir şey yok).

**Oyun şablonu mantığı:** bir modül (örneğin `match3.js`) config'ten (`#ad-config`) parametreleri okur, **tohumlu rastgelelikle** (`cfg.seed`) tahtayı kurar (aynı config = aynı oyun), `window.__ad` ile testlere kanca bırakır.

**Neden böyle:** tohum = tekrar edilebilirlik (testlerde ve varyantlarda önemli). Tek dosya = reklam ağı kuralı.

### 2.5 Hakem ve ölçüm (`experiments/`)

Ne ölçüldü, ne çıktı, sınırı ne:

| Deney | Soru | Sonuç | Sınır |
| --- | --- | --- | --- |
| 002 | VLM hakem kusur yakalar mı? (140 donmuş görsel) | 32B-Instruct: yakalama %98, iyi-kabul %95 | Sentetik ve kolay set |
| 003 | LLM tüm oyunu yazarsa? | En iyi 6/10 kapılardan geçti | n=10, tek üretim, istatistiksel fark yok |
| 004 | Orkestratör modeli? | gemma4:26b onarımla %100 geçerli | 20 brief |
| 005 | Kontrast aracı işe yarar mı? | qwen3:30b %5→%80 | Yalnız qwen3'te anlamlı |
| 006 | Gerçek oyun karelerinde hakem? | İyi-kabul %100, yakalama %77 | Kusurlar CSS ile enjekte edildi |
| 007 | Altın set (60 örnek, 5 anlamsal soru; **etiketleri sen yaptın**) + hakem uyumu | Hakem anlamsal soruların çoğunda insanın yerine geçemiyor (kappa ≈ 0); hook–oyun uyumunda iyi bir *işaretleyici* (hiç görülmemiş 18 öğede 5/6 yakalama, 1/12 yanlış alarm, ön-kayıtlı ölçütler) | Tek etiketleyici (sen), n küçük, test-retest bekliyor (12 Kasım) |
| 008 | Otomatik playtest ajanı | H3 reddedildi (%50) | Gürültülü iddialar |

**Anlatabilmen gereken:** "Hangi sayıya güveniyorsun, hangisine güvenmiyorsun?" Cevap: 002'deki %98 kolay sette; kusur yakalamada asıl rakam 006'daki %77; anlamsal sorularda hakem insanın yerine geçemiyor (007: kappa ≈ 0), ama hook–oyun uyumunda işaretleyici olarak yararlı (ön-kayıtlı, hiç görülmemiş sette 5/6 yakalama, 1/12 yanlış alarm). Bu ölçümlerin etiketlerini **sen yaptın**; zayıf yönü tek etiketleyici olman ve örneklerin azlığı. Hakem, kodla yakalanabilecek şeyleri (geometri, kontrast, örtü) yapmıyor; yalnızca anlamsal soru soruyor.

### 2.6 Revizyon (`studio/revise.py`)

**Ne yapar:** İnsan "Revize" seçip bir istek yazınca (`decisions.jsonl`), LLM yalnızca config'i değiştirir, aynı doğrulama + kapılar çalışır, geçerse yeni varyant olarak eklenir (`parent`, `round`, `diff` ile). En çok 3 tur. Yeni oyun/sanat isteği "destekleniyor değil" olarak kaydedilir.

**Neden böyle:** LLM'in serbestliğini bilerek kısıtladım: değişiklik hep config'te, hep kapılardan geçmek zorunda.

### 2.7 Arayüz (`review/`)

Standart kütüphane HTTP sunucusu, iş kuyruğu (aynı anda tek üretim), iki sayfa. Kararlar `decisions.jsonl`'e hakem uyarılarıyla birlikte yazılıyor: "hakem ne kadar haklı çıktı?" sonradan ölçülebilsin diye.

---

### 2.8 Görsel katman: maskot, sahne, ikon (`scripts/mascots3d/`, `studio/modules/scenes.js`, `studio/icons.py`)

**Ne:** maskotlar Three.js ile prosedürel 3D modelden WebP sprite'a çevrilir (stil başına ayrı set); sahneler katmanlı SVG olarak çizilir; ikonlar SVG, her şekle katmanlı "derinlik" verilir. **Neden:** tek dosya ve çevrimdışı kalmalı, bu yüzden sprite'lar `data:` olarak gömülür ve yalnız seçilen karakterin üç kare (~60 KB); hazır görsel kullanmamak lisans sorununu baştan kapatır. **Ne söylemelisin:** "Sanatçı kalitesi iddiam yok; prototip kalitesi, kendi kodumuz, kapılar görsel değişikliğin oyunu bozmadığını doğruluyor." **Sınır:** zevk kararları kullanıcıda test edilmedi.

## 3. Kritik tasarım kararları ("neden böyle" listesi)

1. **LLM config yazıyor, kod yazmıyor:** kanıtı spike 003. Ödünleşim: yaratıcılık menüsü sınırlı (15 mekanik).
2. **Kapılar kodda, VLM yalnız uyarı:** kod deterministik; VLM kontrast/geometride zayıf (spike 006).
3. **Gerçek Chrome:** reklam ağlarının çalıştırdığı ortama en yakın.
4. **Tohumlu rastgelelik:** aynı config aynı oyun, test ve varyant için.
5. **Onar döngüsü + otomatik düzeltme:** LLM'in tekrar eden hatasını (kontrast) kod çözüyor, LLM'e bırakmıyoruz.
6. **Zorluk simülasyonla ölçülüyor:** tahmin değil; ama botlar zayıf, insan zorluğu ölçülmedi (sınırı söyle).
7. **Yerel LLM:** maliyet ve gizlilik; ödünleşim: hız ve model gücü.
8. **Telif ve veri:** yalnız CC0 veya kendi veri; Royal Match gibi şirket varlıklarıyla eğitmeyi reddettim.
9. **Dürüstlük:** ayarlanan eşikler ve başarısız deneyler (003, H3) belgelendi.
10. **Süs, kapıyı kör etmemeli:** dokunuşla kayan arka plan eklendi, Gp (oynanabilirlik) kapısı ölü oyunu "tepki veriyor" sandı → geri alındı. Kural: dokunuşa bağlı görsel efekt yalnız oyunun kendi durumunu yansıtmalı.
11. **Titreşim ilk dokunuştan sonra:** Chrome, dokunuş öncesi `navigator.vibrate`'i konsola uyarı olarak yazıyor ve G4 bunu hata sayıyor. Kapı gerçek bir hatayı yakaladı.
12. **G18 "bilgi" kapısı:** metin taşması engelleyici değil, bilgi: yeni bir engelleyici kapı eklemek 15 oyunun geçerliliğini yeniden doğrulamayı gerektirir; önce ölç, sonra sıkılaştır.
13. **Çeviri yoksa değiştirme:** dil/modül çifti için çevrilmiş hook yoksa o varyant ekseni hiç değişmez; İngilizce cümleyi Türkçe reklama karıştırmaktan iyidir.
14. **Tek eksen kuralı (A/B):** her dosya kontrolden yalnız bir şeyde farklı; karışık varyantlarda farkın nedenini ayıramazsın.

---

## 4. Mülakat soruları (kendine sor, sesli cevapla)

1. LLM neden oyun kodunu yazmıyor? Bunun bedeli ne?
2. Config şeması nedir ve LLM'e hata mesajı vermenin faydası ne?
3. Orkestratördeki onar döngüsü nasıl çalışıyor? Kaç deneme, neden?
4. LangGraph kullanmak zorunlu muydu? (dürüst cevap ver)
5. G6 kontrast kapısı nasıl ölçüyor? Bir hatası oldu mu?
6. Gp oynanabilirlik kapısı bir oyunun "çalıştığını" nasıl anlıyor? Hangi oyunlarda yetmedi?
7. Kapıların doğru çalıştığını nasıl biliyorsun?
8. VLM hakemin neyi iyi, neyi kötü yaptığını nasıl ölçtün? Hangi rakam başlık rakamı?
9. 77% neden 98%'den düşük? Bu bir sorun mu?
10. Altın setin zayıf yeri ne? (tek etiketleyici, küçük n, test-retest bekliyor, etiketleyici bazı bozulmuş örnekleri biliyordu) Nasıl düzeltirsin? (ikinci etiketleyici, kör etiketleme, daha büyük hiç görülmemiş set)
11. Zorluğu nasıl ölçtün? Bu ölçümün sınırı ne?
12. Tohumlu rastgelelik neden önemli?
13. Revizyon döngüsünde LLM ne yapabilir, ne yapamaz? Neden?
14. Yerel LLM ile bulutta API arasında neden yerel seçtin?
15. Projede en çok hangi hatadan öğrendin? (örnek: jelly CTA çerçevesinin G6'yı kırması)
16. Neleri farklı yapardın? (cevap: insan etiketlemesi ve gerçek oyuncu testi daha erken)
17. Bunun ne kadarını AI ile yazdın, sen ne yaptın? (cevap: bölüm 5)
18. Bir sonraki adım ne olurdu?
19. Gerçek reklam verin yok; benchmark'ların güvenilirliği nasıl?
20. Bu sistemi bir stüdyoda kullanmak için neyi değiştirirdin?
21. Sahne kayması neden geri alındı? Bu hata hangi kapıyı, nasıl yanılttı?
22. `navigator.vibrate` neden ilk dokunuştan önce çağrılmamalı ve bunu nasıl fark ettin?
23. Neden A/B paketinde her dosya yalnız bir ekseni değiştiriyor? Bunun bir bedeli var mı?
24. Marka kitinde renk kontrast kuralını bozarsa ne olur? Neden marka rengi yerine kuralı seçtin?
25. Çok dilli desteğin sınırı ne? (çeviriler anadil denetiminden geçmedi; oyun içi yazıların bir kısmı tek kelimelik)
26. Testleri paralelleştirince ne kazandın, ne riske attın? (83 dk → ~15 dk; ortak kaynak çakışması, zamanlamaya duyarlı testler)
27. İlk paralel koşu neyi buldu? (aslında tam paket buldu, paralel yalnız hızlandırdı)
28. Bir kapının "bilgi" mi "engelleyici" mi olacağına nasıl karar verirsin?

---

## 5. "Ben ne yaptım" listesi (dürüst, kendi kararların)

- Proje temasını oyun stüdyosu ilanlarını okuyarak sen seçtin.
- Mimari yönü onayladın ve sorguladın (ölçüm odaklı, yerel çalışma).
- Oyunları açıp neyin kötü olduğunu sen gördün ve söyledin ("oklar anlaşılmıyor", "buz görünmüyor", "bu çirkin", "taşlarla uyumlu değil"); her biri bir düzeltmeye dönüştü.
- Şirket varlığıyla (Royal Match) eğitmeyi reddetme kararını kabul ettin; LoRA'yı videodan çıkardın.
- "Dürüst sınırlar" kartını ve gerçek olmayan marka adını sen istedin.
- Süreklilik: proje 3 Kasım'da başladı; yaklaşık 4 yoğun günde dağılmadan sürdü (öncesinde haftalardır süren portföy çalışmaları: CitePilot, Support Triage, DocuGuard, PredictiveMaintenance).

Bunu mülakatta şöyle çerçevele: "Bir AI asistanıyla birlikte çalıştım. Hedefi, kalite çıtasını ve kabul kriterlerini ben koydum; çıktıyı oyunları açıp denetledim; mimari kararların gerekçelerini çalışıp öğrendim."

---

## 5b. Hata hikâyeleri (mülakatta en iyi malzeme)

Her biri: **ne oldu → neden → nasıl yakalandı → ne değişti.** Rakamsız, kendi sözlerinle anlat.

1. **Jelly CTA çerçevesi G6'yı kırdı:** yeni stilde CTA'ya beyaz çerçeve eklendi, kontrast kapısı çerçeveyi buton zemini sandı ve beyaz-beyaz ölçtü. Düzeltme: çerçeve dışında örnekleme + test.
2. **G12 zayıftı:** yalnız `<audio>` öğesine bakıyordu, oyunlar Web Audio kullanıyor. Güçlendirince Merge Garden'da gerçek hata çıktı (ilk dokunuştan önce müzik). Ders: kapının kendisini de test et.
3. **Revizyon "daha sıcak renkler" isteğinde pes etti:** turuncu tema CTA kontrastını bozdu, yalnız orkestratör CTA rengini yeniden deniyordu. Düzeltme: revizyon yolu aynı yeniden denemeyi kullanıyor.
4. **Altın seti kim etiketledi?** Ben "AI'a ait" demiştim; sen etiketlemiştin. Hata düzeltildi, hafızaya yazıldı. Ders: iddiayı dosyadan doğrula.
5. **Sahne kayması Gp'yi kör etti** (karar 10) ve **titreşim G4'ü kırdı** (karar 11): ikisi de süs eklerken kapıların gerçekten çalıştığını gösterdi.
6. **Runner "üç bacaklı":** 🏃 emojisi hareket çizgileriyle üç bacak gibi görünüyordu; oyuncu kutusunu büyütünce hem görünüm hem çarpışma alanı değişti (hareketsiz oyuncu para toplamaya başladı). Ders: görseli büyütürken çarpışma alanından ayır.
7. **Font harf kontrolü:** Türkçe harf kontrolünde karakterle kod noktasını karşılaştırdım; test yakaladı.
8. **Sahneler G6'yı kırdı:** sahneleri temadan bağımsız sabit renklerle çizince 45 yapılandırmanın 19'u CTA kontrastından düştü. Gerçek sebep: buton ile boyalı zemin aynı parlaklıktaydı. Düzeltme: CTA'nın arkasına renk duyarlı plaka (0/45). Sonradan plaka oyun bitince yerinde kalıp siyah leke oldu, GIF çekerken fark ettim.
9. **Match-3 paket taşları dokunulamaz oldu:** animasyonlu sprite desteği için eklenen `.spr` sınıfı `pointer-events:none` içeriyordu, paket taşları da bu sınıfı kullanıyordu. Testler yakalamamıştı; demo videosu çekerken oynanabilirlik kapısı (Gp) yakaladı. Düzeltme: sınıfı ayırdım, eski kodda düşen regresyon testi ekledim. Ders: "testler geçti" ile "her kombinasyon denendi" aynı şey değil.

## 5c. İlk teach-back oturumu (sen yapacaksın, ben dinleyeceğim)

Süre: 45 dk. Hazırlık: bölüm 0 ve 1'i oku, `studio/orchestrator.py` ve `studio/gates.py`'ı aç.
1. 60 saniyelik anlatımı sesli yap (bölüm 0).
2. Mimari haritayı kâğıda çiz, ben bakmadan.
3. Sorular 1, 3, 5, 6, 21 (sesli, kendi sözlerinle). Bilmediğin yerde "bilmiyorum, şuna bakarım" de; ben eksiği söyleyeyim.
4. Bir hata hikâyesini (5b) baştan sona anlat.
Ben her cevaptan sonra: doğru olanı, eksik olanı, yanlış olanı ayrı söyleyeceğim. Oturum sonunda zayıf kalan 3 konuyu bu rehbere işleyeceğim.

---

## 6. Yedi günlük plan (günde 45–60 dakika)

| Gün | Konu | Yap |
| --- | --- | --- |
| 1 | Config şeması | `config.py`'yi oku, bir kural ekle, test yaz |
| 2 | Orkestratör | Grafı kâğıda çiz, sahte LLM testini oku, `give_up` testi yaz |
| 3 | Render + bir oyun şablonu | `render.py` ve `match3.js`'yi oku; config değiştirip çıktıyı gör |
| 4 | Kapılar | G6 ve Gp'yi oku; bir fixture ekle |
| 5 | Ölçüm deneyleri | 002, 004, 006 README'lerini kendi cümlelerinle özetle |
| 6 | Revizyon + arayüz | `revise.py` ve `decisions.jsonl` akışını izle |
| 7 | Anlatım provası | 5 dakikalık anlatım, 10 soruyu sesli cevapla |

Her günün sonunda bana **geri anlat**; ben eksikleri ve yanlışları söyleyeyim.

---

## 7. Sözlük

- **Playable ad:** reklamda oynanan mini oyun (tek HTML dosya, ≤5 MB).
- **CTA:** "Install / Play now" düğmesi.
- **MRAID:** reklam ağı ile reklam arasındaki standart arayüz (`mraid.open`).
- **Pydantic:** Python'da veri şeması ve doğrulama.
- **LangGraph:** durum grafı olarak akış tanımlamak için kütüphane.
- **Playwright:** otomatik tarayıcı kontrolü.
- **VLM:** görsel-dil modeli (görüntüye bakıp soruya cevap verir).
- **Kappa:** iki değerlendiricinin (insan-insan veya insan-hakem) şans düzeltmeli uyum ölçüsü.
- **LoRA:** büyük bir modele küçük bir uyarlama katmanı eğitmek.
- **Tohum (seed):** rastgeleliği tekrar edilebilir kılan başlangıç sayısı.
- **Fixture:** bilerek bozulmuş test örneği (kapının doğru kırıldığını doğrulamak için).
