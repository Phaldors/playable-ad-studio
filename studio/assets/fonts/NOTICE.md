# Gömülü fontlar (üçüncü taraf)

Playable'lara gömülen fontlar SIL Open Font License 1.1 (OFL) altındadır; tam metinler `src/OFL-*.txt` dosyalarındadır. Kaynak: https://github.com/google/fonts (ofl/).
Fontlar `scripts/build_fonts.py` ile Bold'a sabitlenip yalnızca Latin + Latin Ek-A + noktalama glifleri tutularak küçültülmüş (subset) ve iç adları nötr adlara çevrilmiştir
(Orbitron "Reserved Font Name" ilan eder; değiştirilmiş sürüm o adla dağıtılmaz). Telif satırları font dosyalarının içinde korunur.

| anahtar | font | telif | Türkçe ğ ş İ |
| --- | --- | --- | --- |
| rounded | Fredoka | 2016 The Fredoka Project Authors | yok |
| chunky | Lilita One | Juan Montoreano | yok |
| fantasy | Cinzel | 2020 The Cinzel Project Authors | var |
| scifi | Orbitron | 2018 The Orbitron Project Authors (RFN: Orbitron) | yok |
| comic | Bangers | 2010 The Bangers Project Authors | var |

Font olmayan yazılar için doğrulama: `studio/config.py::validate_config` seçilen fontta olmayan harfleri reddeder.
