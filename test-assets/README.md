# Test varlık paketi: Jelly Critters

Stüdyonun sanatçı varlık sistemini denemek için **kodla çizilmiş / sentezlenmiş** özgün bir paket (3. taraf telif yok, gerçek bir sanatçının eseri değil).
Yeniden üretmek için: `.venv/bin/python scripts/make_test_pack.py` (çıktı: `test-assets/jelly-critters/`, zip: `jelly-critters.zip`).

## Nasıl denenir
1. http://localhost:8767 → **Assets** sekmesi → **+ New pack** → ad/firma yaz, hak beyanı kutusunu işaretle (bu paket için doğru: içerik bu projede üretildi) → **Create pack**.
2. Paket açılınca `jelly-critters/` klasöründeki **38 dosyanın hepsini** birden sürükle. Dosya adından **rol ve etiket kendiliğinden doldurulur** (kontrol et) → **Upload**.
3. **Create** sekmesinde **Asset pack** listesinden paketi seç, bir oyun üret. Paketteki roller yerleşik ikon/ses yerine kullanılır.

## Dosya adı -> rol / etiket
| Dosya | Rol | Etiket |
| --- | --- | --- |
| `character__idle/happy/sad/wow.png` | character (maskot) | idle / happy / sad / wow (ifade) |
| `tile__group-a__*.png` (çilek, limon, üzüm, kiraz) | tile | group-a + ad (Sort oyunu 1. kutu) |
| `tile__group-b__*.png` (kedi, köpek, tavşan, kurbağa) | tile | group-b + ad (Sort oyunu 2. kutu) |
| `item__star/coin/heart/gem.png` | item | Pop Party, Star Catcher hedefleri |
| `hazard__bomb/spike.png` | hazard | Star Catcher'da kaçınılan nesne |
| `obstacle__rock/cactus.png` | obstacle | Dash! engeli |
| `background__candy-hills.png` | background | sahne yerine arka plan |
| `logo__jelly-critters.png` | logo | bitiş ekranı (CTA altı) |
| `tap pop coin match flip error win jump land whoosh pour snap bomb .wav` | ses olayı (dosya adı = olay) | — |
| `cta.wav` | bitişte "PLAY NOW" belirirken çalan ses | — |
| `lose.wav` | kaybedince çalan üzgün ses | — |
| `music.mp3` | fon müziği (verilirse üretilen müziğin yerine geçer) | — |

## Beklenenler
- Modül başına kapsam: tap_score/catch -> item (+hazard), memory/match3/drag_drop -> 8 tile (6/5/4 gerekir), sort -> group-a + group-b, runner -> obstacle; maskot, arka plan, logo ve sesler hepsinde.
- Sekiz modülün hepsi kapılardan (G1–G17) geçer; oyun ~1.2 MB (sınır 2.6 MB).
- Boyut sınırları: paket 3 MB, ses dosyası 300 KB, görsel 8 MB.
