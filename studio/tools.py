"""The orchestrator's deterministic tools. Things an LLM cannot do in its head (contrast ratios) are computed here."""
from .config import HEX, MIN_CTA_BG_CONTRAST, MIN_TEXT_CONTRAST, contrast


def _mix(c: str, target: str, t: float) -> str:
    a, b = [int(c[i:i + 2], 16) for i in (1, 3, 5)], [int(target[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def adjust_for_contrast(color: str, against: str, minimum: float) -> str:
    """Mixes `color` towards white or black (in the direction that provides more contrast)
    against `against` color until it reaches at least `minimum` contrast; preserves hue as much as possible."""
    target = max(("#ffffff", "#000000"), key=lambda t: contrast(t, against))
    for step in range(0, 21):
        cand = _mix(color, target, step / 20)
        if contrast(cand, against) >= minimum:
            return cand
    return target


def contrast_feedback(theme: dict) -> list[str]:
    """Lists all contrast violations in the theme dictionary with measured values and correction suggestions (requires valid hex)."""
    keys = ("bg", "fg", "cta_bg", "cta_fg")
    if not isinstance(theme, dict) or not all(isinstance(theme.get(k), str) and HEX.match(theme[k]) for k in keys):
        return []
    t = {k: theme[k].lower() for k in keys}
    out = []
    page = contrast(t["cta_bg"], t["bg"])
    label = contrast(t["cta_fg"], t["cta_bg"])
    if page < MIN_CTA_BG_CONTRAST:
        # the button colour has to move, and the label must still be readable on the new one: suggest the pair together (separate tips contradicted each other)
        pair, _ = auto_fix_theme(t)
        also = f" and theme.cta_fg {pair['cta_fg']}" if pair["cta_fg"] != t["cta_fg"] else ""
        out.append(f"theme.cta_bg {t['cta_bg']} on theme.bg {t['bg']} has contrast {page:.2f} (need >= {MIN_CTA_BG_CONTRAST}); "
                   f"try this, in one patch: theme.cta_bg {pair['cta_bg']}{also} (checked together: both rules pass)")
        if label < MIN_TEXT_CONTRAST:
            out.append(f"theme.cta_fg {t['cta_fg']} on theme.cta_bg {t['cta_bg']} has contrast {label:.2f} (need >= {MIN_TEXT_CONTRAST}); try the pair above, not cta_fg alone")
    elif label < MIN_TEXT_CONTRAST:
        out.append(f"theme.cta_fg {t['cta_fg']} on theme.cta_bg {t['cta_bg']} has contrast {label:.2f} (need >= {MIN_TEXT_CONTRAST}); "
                   f"try cta_fg {adjust_for_contrast(t['cta_fg'], t['cta_bg'], MIN_TEXT_CONTRAST)}")
    c = contrast(t["fg"], t["bg"])
    if c < MIN_TEXT_CONTRAST:
        out.append(f"theme.fg {t['fg']} on theme.bg {t['bg']} has contrast {c:.2f} (need >= {MIN_TEXT_CONTRAST}); "
                   f"try fg {adjust_for_contrast(t['fg'], t['bg'], MIN_TEXT_CONTRAST)}")
    return out


def auto_fix_theme(theme: dict) -> tuple[dict, list[str]]:
    """Deterministically fixes contrast violations (when left to the LLM, it would loop between CTA background/text).
    fg: >=4.5 against page background; CTA background: >=3.1 against page and >=4.6 with black or white text (candidate that changes tone the least); CTA text: black/white (best).
    Returns: (new theme, short description of corrections made). Does not touch if there is an invalid hex."""
    keys = ("bg", "fg", "cta_bg", "cta_fg")
    if not isinstance(theme, dict) or not all(isinstance(theme.get(k), str) and HEX.match(theme[k]) for k in keys):
        return theme, []
    t = {**theme, **{k: theme[k].lower() for k in keys}}
    fixes = []
    if contrast(t["fg"], t["bg"]) < MIN_TEXT_CONTRAST:
        new = adjust_for_contrast(t["fg"], t["bg"], MIN_TEXT_CONTRAST + 0.1)
        fixes.append(f"fg {t['fg']} -> {new}")
        t["fg"] = new
    best_fg = lambda bgc: max(("#ffffff", "#111111"), key=lambda x: contrast(x, bgc))   # noqa: E731
    ok_bg = lambda c: contrast(c, t["bg"]) >= MIN_CTA_BG_CONTRAST + 0.1 and contrast(best_fg(c), c) >= MIN_TEXT_CONTRAST + 0.1   # noqa: E731
    if not ok_bg(t["cta_bg"]) or contrast(t["cta_fg"], t["cta_bg"]) < MIN_TEXT_CONTRAST:
        cands = []
        for target in ("#000000", "#ffffff"):
            for step in range(0, 41):
                c = _mix(t["cta_bg"], target, step / 40)
                if ok_bg(c):
                    cands.append((step, c)); break
        if cands:
            new_bg = min(cands)[1]
        else:                                           # if no tone matches: black/white providing most contrast to the page
            new_bg = max(("#ffffff", "#000000"), key=lambda x: contrast(x, t["bg"]))
        if new_bg != t["cta_bg"]:
            fixes.append(f"cta_bg {t['cta_bg']} -> {new_bg}")
            t["cta_bg"] = new_bg
        new_fg = best_fg(t["cta_bg"])
        if new_fg != t["cta_fg"]:
            fixes.append(f"cta_fg {t['cta_fg']} -> {new_fg}")
            t["cta_fg"] = new_fg
    return t, fixes
