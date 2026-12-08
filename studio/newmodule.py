"""Generates a skeleton for a new game module: studio/ext_modules/<name>/ (module.py, <name>.js, <name>.css, README.md).
The skeleton is a small working game ("tap everything"); replace it with your own game logic. Usage: python -m studio.newmodule <name> "Menu label"
Details: docs/ADDING_A_MODULE.md"""
import sys
from pathlib import Path

from .registry import EXT_DIR, NAME_RE

MODULE_PY = '''"""__LABEL__ modülü. İskeleti kendi oyununa göre düzenle (docs/ADDING_A_MODULE.md)."""
from pydantic import BaseModel, Field, field_validator

from studio.config import _check_emojis
from studio.registry import ModuleSpec


class Params(BaseModel):
    """Modüle özel parametreler. LLM bu şemaya göre doldurur; alan sınırları doğrulamayı da belirler."""
    count: int = Field(ge=3, le=12)                         # how many targets
    emojis: list[str] = Field(min_length=1, max_length=4)   # symbols shown on the targets
    _e = field_validator("emojis")(lambda cls, v: _check_emojis(v))


def validate(params: dict, difficulty: list) -> None:
    """İsteğe bağlı modül kuralları: geçersizse ValueError fırlat (mesaj LLM'e geri bildirim olarak gider)."""
    if params["count"] > 12:
        raise ValueError("params.count en çok 12")


SPEC = ModuleSpec(
    name="__NAME__",
    label="__LABEL__",
    doc="__DOC__",
    default_mechanic="__MECHANIC__",
    params=Params,
    keyframe=None,                                          # None if no difficulty keyframe is needed (difficulty stays empty)
    validate=validate,
    hooks=["Tap them all!", "Can you get every one?", "Quick, tap!"],
    rules="count 3-12; emojis only emoji characters (1-4).",
    example={                                               # a valid and COMPLETE config: the gate tests run it automatically
        "module": "__NAME__", "seed": 3, "style": "polished", "font": "rounded", "scene": "none", "character": "none", "sound": True,
        "theme": {"bg": "#1b2a49", "fg": "#ffffff", "accent": "#ffb703", "cta_bg": "#2ecc71", "cta_fg": "#08210f"},
        "texts": {"title": "__LABEL__", "hook": "Tap them all!", "win": "All done!", "cta": "PLAY FREE"},
        "params": {"count": 6, "emojis": ["⭐", "🌟"]},
        "difficulty": [],
    },
)
'''

MODULE_JS = '''(function(){
  // Ready-made objects: cfg (config), Art (effects/particles/jelly), Sound, Chars/Mascot (character). #field is the play area, #score the score badge, #cta the button.
  var cfg = JSON.parse(document.getElementById('ad-config').textContent);
  var P = cfg.params;
  var field = document.getElementById('field'), scoreEl = document.getElementById('score'), hookEl = document.getElementById('hook');
  document.getElementById('title').textContent = cfg.texts.title;
  hookEl.textContent = cfg.texts.hook;
  var cta = document.getElementById('cta'); cta.textContent = cfg.texts.cta;
  var ACC = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim();
  var seed = cfg.seed >>> 0;
  function rnd(){ seed = (seed + 0x6D2B79F5) >>> 0; var t = seed; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  var done = 0, won = false, fw = field.clientWidth, fh = field.clientHeight, size = Math.min(fw, fh) / 4;
  for(var i = 0; i < P.count; i++){
    var el = document.createElement('div'); el.className = '__NAME__-t'; Art.jelly(el, ACC);
    el.style.width = el.style.height = size + 'px'; el.style.left = (rnd() * (fw - size)) + 'px'; el.style.top = (rnd() * (fh - size)) + 'px';
    var gi = document.createElement('span'); gi.className = 'gi plate'; gi.textContent = P.emojis[i % P.emojis.length]; gi.style.fontSize = size * 0.5 + 'px'; el.appendChild(gi);
    (function(e){ e.addEventListener('click', function(){
      if(e.classList.contains('gone')){ return; }
      e.classList.add('gone'); var q = Art.at(e); Art.burst(q.x, q.y, { colors: [ACC, '#ffffff'], count: 10, size: 4, ring: q.w * 0.6 }); Art.text(q.x, q.y - 6, '+1', '#ffffff', 22); Sound.play('pop');
      done++; scoreEl.textContent = done + ' / ' + P.count;
      if(!won && done >= P.count){ won = true; hookEl.textContent = cfg.texts.win; cta.classList.add('pulse'); }   // the 'pulse' class triggers the win screen (dimming, confetti, sound, mascot)
    }); })(el);
    field.appendChild(el);
  }
  scoreEl.textContent = '0 / ' + P.count;
})();
'''

MODULE_CSS = '''.__NAME__-t{position:absolute;border-radius:50%;cursor:pointer;transition:transform .15s,opacity .2s}
.__NAME__-t .gi{position:absolute;left:15%;top:15%;right:15%;bottom:15%;border-radius:50%;display:flex;align-items:center;justify-content:center;line-height:1}
.__NAME__-t.gone{transform:scale(1.5);opacity:0;pointer-events:none}
'''

README = '''# __LABEL__ (`__NAME__`)

Bu modül `python -m studio.newmodule` ile üretilen bir iskelettir. Düzenlenecek dosyalar:

- `module.py`: parametre şeması (`Params`), kurallar (`validate`), LLM açıklaması (`doc`), menüde görünen etiket ve varsayılan mekanik tarifi, varyant hook'ları, geçerli örnek config.
- `__NAME__.js`: oyun mantığı. Hazır nesneler: `Art` (efekt), `Sound` (ses), `Chars`/`Mascot` (karakter), `cfg` (config).
- `__NAME__.css`: oyun alanı stilleri (modüle özel sınıf adlarını `__NAME__-` önekiyle yaz).

Kazanma: `#cta` düğmesine `pulse` sınıfı eklemek yeterli. Test: `pytest tests/ -k __NAME__`.
Ayrıntılı kılavuz: `docs/ADDING_A_MODULE.md`.
'''


def scaffold(name: str, label: str, ext_dir: Path | None = None, doc: str = "", mechanic: str = "") -> Path:
    if not NAME_RE.match(name):
        raise ValueError(f"geçersiz modül adı '{name}': küçük harf, rakam ve alt çizgi; harfle başlamalı; 3-25 karakter")
    base = Path(ext_dir or EXT_DIR)
    d = base / name
    if d.exists():
        raise FileExistsError(f"{d} zaten var")
    d.mkdir(parents=True)
    doc = doc or f"{label}: describe in one English sentence what the player sees and does (replace this text)"
    mechanic = mechanic or f"Describe in English how the {label} game is played: what appears and what the player does to win."
    for fn, tpl in (("module.py", MODULE_PY), (f"{name}.js", MODULE_JS), (f"{name}.css", MODULE_CSS), ("README.md", README)):
        (d / fn).write_text(tpl.replace("__NAME__", name).replace("__LABEL__", label).replace("__DOC__", doc.replace('"', "'")).replace("__MECHANIC__", mechanic.replace('"', "'")), encoding="utf-8")
    return d


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    d = scaffold(sys.argv[1], sys.argv[2])
    print(f"Oluşturuldu: {d}\nSıradaki adımlar: module.py ve {sys.argv[1]}.js dosyalarını düzenle, sonra: pytest tests -k {sys.argv[1]}  (kılavuz: docs/ADDING_A_MODULE.md)")


if __name__ == "__main__":
    main()
