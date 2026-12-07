# Top at, devir (`cannon_smash`)

Bu modül `python -m studio.newmodule` ile üretilen bir iskelettir. Düzenlenecek dosyalar:

- `module.py`: parametre şeması (`Params`), kurallar (`validate`), LLM açıklaması (`doc`), menüde görünen etiket ve varsayılan mekanik tarifi, varyant hook'ları, geçerli örnek config.
- `cannon_smash.js`: oyun mantığı. Hazır nesneler: `Art` (efekt), `Sound` (ses), `Chars`/`Mascot` (karakter), `cfg` (config).
- `cannon_smash.css`: oyun alanı stilleri (modüle özel sınıf adlarını `cannon_smash-` önekiyle yaz).

Kazanma: `#cta` düğmesine `pulse` sınıfı eklemek yeterli. Test: `pytest tests/ -k cannon_smash`.
Ayrıntılı kılavuz: `docs/ADDING_A_MODULE.md`.
