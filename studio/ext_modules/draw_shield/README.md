# Kalkan çiz (`draw_shield`)

Bu modül `python -m studio.newmodule` ile üretilen bir iskelettir. Düzenlenecek dosyalar:

- `module.py`: parametre şeması (`Params`), kurallar (`validate`), LLM açıklaması (`doc`), menüde görünen etiket ve varsayılan mekanik tarifi, varyant hook'ları, geçerli örnek config.
- `draw_shield.js`: oyun mantığı. Hazır nesneler: `Art` (efekt), `Sound` (ses), `Chars`/`Mascot` (karakter), `cfg` (config).
- `draw_shield.css`: oyun alanı stilleri (modüle özel sınıf adlarını `draw_shield-` önekiyle yaz).

Kazanma: `#cta` düğmesine `pulse` sınıfı eklemek yeterli. Test: `pytest tests/ -k draw_shield`.
Ayrıntılı kılavuz: `docs/ADDING_A_MODULE.md`.
