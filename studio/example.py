"""Hand-written example configs (for tests and first validation)."""
_THEME = {"bg": "#1b2a49", "fg": "#ffffff", "accent": "#ffb703", "cta_bg": "#2ecc71", "cta_fg": "#08210f"}

EXAMPLES = {
    "tap_score": {
        "module": "tap_score", "scene": "candy", "seed": 7, "theme": _THEME,
        "texts": {"title": "Pop Party", "hook": "Tap the stars fast!", "win": "Awesome! Play more!", "cta": "PLAY FREE"},
        "params": {"goal": 14, "emojis": ["⭐", "🌟"], "bombs": 18, "golden": 8, "drift": 7, "lives": 3},
        "difficulty": [{"t": 0, "spawn_ms": 1200, "lifetime_ms": 2500, "size_vmin": 18},
                       {"t": 15, "spawn_ms": 600, "lifetime_ms": 1200, "size_vmin": 13}],
    },
    "memory": {
        "module": "memory", "scene": "castle", "seed": 11, "theme": _THEME,
        "texts": {"title": "Fruit Match", "hook": "Find all the pairs!", "win": "Perfect memory!", "cta": "PLAY FREE"},
        "params": {"pairs": 6, "flip_back_ms": 800, "moves": 14, "peek_ms": 1200, "emojis": ["🍎", "🍊", "🍋", "🍇", "🍓", "🍉", "🍒", "🥝"]},
        "difficulty": [],
    },
    "catch": {
        "module": "catch", "scene": "space", "seed": 5, "theme": _THEME,
        "texts": {"title": "Star Catcher", "hook": "Slide to catch the stars!", "win": "Great catch!", "cta": "PLAY FREE"},
        "params": {"goal": 12, "good": ["⭐", "🌟"], "bad": ["💣"], "basket": "🧺", "basket_vmin": 26, "lives": 3, "golden": 10},
        "difficulty": [{"t": 0, "spawn_ms": 900, "fall_ms": 3300, "bad_pct": 18, "size_vmin": 15},
                       {"t": 15, "spawn_ms": 560, "fall_ms": 2000, "bad_pct": 28, "size_vmin": 12}],
    },
    "sort": {
        "module": "sort", "scene": "city", "seed": 3, "theme": _THEME,
        "texts": {"title": "Sort It!", "hook": "Tap a fruit, then tap its box!", "win": "All sorted!", "cta": "PLAY FREE"},
        "params": {"count": 6, "lives": 3, "timer": 25, "a_label": "Fruit", "a_emojis": ["🍎", "🍌", "🍇"], "b_label": "Animals", "b_emojis": ["🐱", "🐶", "🐰"]},
        "difficulty": [],
    },
    "runner": {
        "module": "runner", "scene": "desert", "character": "fox", "seed": 9, "theme": _THEME,
        "texts": {"title": "Dash!", "hook": "Tap to jump!", "win": "You're fast!", "cta": "PLAY FREE"},
        "params": {"goal": 8, "player": "🏃", "obstacles": ["🌵", "🪨"], "jump_ms": 650, "coins": 45, "flyers": 0, "double_jump": True},
        "difficulty": [{"t": 0, "cross_ms": 3200, "spawn_ms": 1800, "size_vmin": 10},
                       {"t": 20, "cross_ms": 2000, "spawn_ms": 1200, "size_vmin": 11}],
    },
    "drag_drop": {
        "module": "drag_drop", "scene": "city", "seed": 2, "theme": _THEME,
        "texts": {"title": "Match Up", "hook": "Drag each piece to its spot!", "win": "Perfect!", "cta": "PLAY FREE"},
        "params": {"count": 4, "emojis": ["🏠", "🚗", "🌳", "⭐", "🎈"], "timer": 30, "decoys": 1, "moving": 0},
        "difficulty": [],
    },
    "match3": {
        "module": "match3", "scene": "candy", "seed": 4, "music": "royal_harp", "theme": _THEME,
        "texts": {"title": "Gem Match", "hook": "Swap to match 3!", "win": "Sweet combo!", "cta": "PLAY FREE"},
        "params": {"kinds": ["🔴", "🔵", "🟢", "🟡"], "moves": 10, "goal": 300, "ice": 7, "boosters": True, "intro": 1},
        "difficulty": [],
    },
    "bottle_sort": {
        "module": "bottle_sort", "scene": "castle", "seed": 6, "theme": _THEME,
        "texts": {"title": "Color Sort", "hook": "Tap a tube, then pour!", "win": "All sorted!", "cta": "PLAY FREE"},
        "params": {"colors": 4, "capacity": 4, "empty": 2, "scheme": 0, "pours": 7, "intro": 1, "liquid": 1},
        "difficulty": [],
    },
}
EXAMPLE = EXAMPLES["tap_score"]

from .config import EXTERNAL as _EXTERNAL  # noqa: E402  (plugin module examples automatically enter gate tests)

for _n, _sp in _EXTERNAL.items():
    if _sp.example:
        EXAMPLES[_n] = _sp.example
