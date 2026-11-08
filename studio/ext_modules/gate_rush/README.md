# Kapı seç (`gate_rush`)

Bu modül `python -m studio.newmodule` ile üretilen bir iskelettir. Düzenlenecek dosyalar:

- `module.py`: parametre şeması (`Params`), kurallar (`validate`), LLM açıklaması (`doc`), menüde görünen etiket ve varsayılan mekanik tarifi, varyant hook'ları, geçerli örnek config.
- `gate_rush.js`: oyun mantığı. Hazır nesneler: `Art` (efekt), `Sound` (ses), `Chars`/`Mascot` (karakter), `cfg` (config).
- `gate_rush.css`: oyun alanı stilleri (modüle özel sınıf adlarını `gate_rush-` önekiyle yaz).

Kazanma: `#cta` düğmesine `pulse` sınıfı eklemek yeterli. Test: `pytest tests/ -k gate_rush`.
Ayrıntılı kılavuz: `docs/ADDING_A_MODULE.md`.
