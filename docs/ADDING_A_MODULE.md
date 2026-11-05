# Yeni oyun modülü ekleme

Her oyun türü bir **modüldür** (8 yerleşik: tap_score, memory, catch, sort, runner, drag_drop, match3, bottle_sort; 4 trend mekanik de aynı eklenti sistemiyle gelir ve menüde "eklenti" yazmaz: `pin_pull`, `tap_away`, `merge_up`, `block_blast`. `SPEC.shipped=True`, `SPEC.emoji`, `SPEC.label_en` ile). Yeni bir tür eklemek için çekirdek kodu değiştirmen gerekmez:
modül, `studio/ext_modules/<ad>/` klasörüne bırakılır ve kendiliğinden keşfedilir.

## 1. İskelet üret

```bash
python -m studio.newmodule bubble_shooter "Balon patlatma"
```

`studio/ext_modules/bubble_shooter/` altında çalışan küçük bir oyun ("hepsine dokun") oluşur. Ad: küçük harf, rakam, alt çizgi; harfle başlar; 3-25 karakter.

## 2. Düzenle

| Dosya | Ne yapar |
| --- | --- |
| `module.py` | `Params` (LLM'in dolduracağı parametre şeması ve sınırları), `validate` (modül kuralları; mesajı LLM'e geri bildirim olur), `SPEC` (etiket, LLM açıklaması, varsayılan mekanik tarifi, hook'lar, **geçerli örnek config**) |
| `<ad>.js` | Oyun mantığı. Hazır: `Art` (parçacık, konfeti, uçan yazı, jöle), `Sound.play('pop'…)`, `Chars/Mascot`, `cfg` |
| `<ad>.css` | Oyun alanı stilleri (sınıf adlarını `<ad>-` ile başlat) |

Kurallar:
- Kazanma: `#cta` düğmesine `pulse` sınıfı ekle. Karartma, konfeti, kazanma sesi ve maskot kutlaması otomatik gelir.
- Skor: `#score` metnini güncelle (`"3 / 10"`); maskot skor artışına sevinir, düşüşe üzülür.
- Rastgelelik: config'teki `seed` ile tohumlu üret (aynı config = aynı oyun; tekrar oynatma ve G17 buna dayanır).
- **Boşta animasyon yok**: ilk dokunuştan önce ekran değişmemeli (kapılar ve playtest ajanı "ekran değişti mi" ölçer). Efektler etkileşimde çalışsın.
- Dokunma: öğeler `cursor:pointer` ile tıklanabilir görünmeli (kapı bunu arar); sürükleme için `touch-action:none`.
- Tek dosya HTML, harici istek yok: görsel ve ses gömülür.
- **Öğretici el (ortak his katmanı):** modülün sonunda `Juice.hint(function(){ return { from: element, then?: element, to?: element, kind?: 'tap'|'drag' } | null; })` çağır. Fonksiyon şu anki DOĞRU hamleyi döndürür (tek dokunuş, iki dokunuş `then` ile ya da sürükleme `kind:'drag'` + `to`). El ilk dokunuştan önce gecikmeyle ve uzun beklemede görünür, dokunuşta kaybolur; `cfg.juice` ile kapatılır/ayarlanır. Skor rozeti (`#score`) otomatik izlenir: art arda skor artışı combo sayacı, "Nice!/Great!/Awesome!" yazıları ve yükselen ses perdesi verir.
- **Kaybetme:** kaybedince `Art.lose('mesaj')` çağır (üzgün/ağlayan maskot + doğrudan CTA; hedefin %60+'ı yapılmışsa "So close!" yazar). Mağaza kendiliğinden açılmaz.

## 3. Doğrula

```bash
pytest tests -k bubble_shooter
```

`SPEC.example` otomatik olarak tüm kapı testlerine girer: G1-G17 (boyut, kontrast, CTA, MRAID, dokunmatik), 15 varyant, G16/G17, CTA ortalama, playtest işaretleri. Hepsi geçmeden modül yayınlanmış sayılmaz.

## 4. Menüde görünür

Modül kendiliğinden: üretim formundaki modül listesinde ("kilitli seçim"), LLM'in modül seçiminde ve varyantlarda. LLM'in doğru seçmesi için `SPEC.doc` ve `SPEC.rules` önemlidir (İngilizce, tek net cümle/paragraf).

## Varyant özelleştirme (isteğe bağlı)

`SPEC.variation = fn(cfg, axis, rng) -> bool` verirsen palet/hook dışındaki eksenleri (zorluk, emoji) kendin uygularsın; `True` döndürürsen eksen uygulanmış sayılır. Vermezsen `difficulty` ve `emojis` eksenleri bu modülde atlanır.

## Hatalı eklenti

Yüklenemeyen eklenti sistemi bozmaz: `studio.registry.LOAD_ERRORS` içine nedeni yazılır ve atlanır (menüde görünmez).
