# 0007: Never mix languages: no translation, no change

**Status:** accepted (2026-11-08). **Evidence:** `studio/variants.py` (`I18N`), `studio/modules/i18n.js`, `tests/test_i18n.py`, `tests/test_brandkit_lang.py`.

**Decision.** Hook and CTA variants and in-game system strings exist per language from hand-written tables. If there is no translation for a language/module pair, that variant axis does not change anything (and is reported as skipped) rather than inserting an English sentence into a Turkish, Spanish or German ad. A lint test fails if a new English in-game string has no translation key.

**Consequences.** Fewer variants in some languages. The translations were written by me and have not been reviewed by native speakers; Turkish text switches to a font that has the letters (`fantasy` or `comic`) automatically.
