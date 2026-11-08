# Farklıyı bul (`odd_one`)

Bu modül `python -m studio.newmodule` ile üretilen bir iskelettir. Düzenlenecek dosyalar:

- `module.py`: parametre şeması (`Params`), kurallar (`validate`), LLM açıklaması (`doc`), menüde görünen etiket ve varsayılan mekanik tarifi, varyant hook'ları, geçerli örnek config.
- `odd_one.js`: oyun mantığı. Hazır nesneler: `Art` (efekt), `Sound` (ses), `Chars`/`Mascot` (karakter), `cfg` (config).
- `odd_one.css`: oyun alanı stilleri (modüle özel sınıf adlarını `odd_one-` önekiyle yaz).

Kazanma: `#cta` düğmesine `pulse` sınıfı eklemek yeterli. Test: `pytest tests/ -k odd_one`.
Ayrıntılı kılavuz: `docs/ADDING_A_MODULE.md`.
