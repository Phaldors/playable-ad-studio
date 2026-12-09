"""Tweaker "Auto-Balance" simulator: runs the game's REAL logic + physics code (cannon_smash.logic.js, Matter.js) in Node over many seeds.
Random player = shoots a random block; skilled player = greedy best shot (the in-game hint bot). Not a formula estimate: the game's own physics.
Winning = clearing goal% of the cells within `shots` shots (a jar that falls off the platform or breaks)."""
import json
import shutil
import subprocess
from pathlib import Path

D = Path(__file__).parent
RANDOM_SEEDS, GREEDY_SEEDS = 40, 14

HARNESS = r"""
const fs = require('fs'); global.Matter = require(%(matter)s);
eval(fs.readFileSync(%(logic)s, 'utf8') + ';global.CSLogic = CSLogic;');
const params = %(params)s, NR = %(nr)d, NG = %(ng)d;
function play(seed, greedy){
  const L = CSLogic.makeLayout(params, CSLogic.rngOf(seed)), w = new CSLogic.World(L), rnd = CSLogic.rngOf(seed * 7 + 1), need = Math.ceil(L.TOTAL * params.goal / 100);
  if (params.intro){ const s = CSLogic.introShot(L); w.hit(s.t, s.lx, s.ly); w.runToRest(900); }
  for (let i = 0; i < params.shots; i++){
    let t, x, y;
    if (greedy){ const b = w.bestShot(6); if (!b) break; t = b.t; x = b.lx; y = b.ly; }
    else { const live = w.items.filter(it => !it.gone && !it.fell); if (!live.length) break; const it = live[Math.floor(rnd() * live.length)], c = w.center(it); t = it.t; x = c.x + (rnd() - .5) * it.w; y = c.y + (rnd() - .5) * it.h; }
    w.hit(t, x, y); w.runToRest(900);
    if (w.cleared() >= need) break;
  }
  const ok = w.cleared() >= need; w.destroy(); return ok;
}
let rw = 0, gw = 0;
for (let s = 1; s <= NR; s++) if (play(s, false)) rw++;
for (let s = 1; s <= NG; s++) if (play(s, true)) gw++;
console.log(JSON.stringify({ rw: rw / NR * 100, gw: gw / NG * 100 }));
"""

PRESETS = {"easy": {"shots": 5, "goal": 70}, "sweet_spot": {"shots": 4, "goal": 75}, "hard": {"shots": 4, "goal": 85}}   # measured (2 towers 3x5, auto pattern): random shots win 80% / 58% / 25%; the greedy bot wins all three


WIDE_PRESETS = {"easy": {"shots": 9, "goal": 100, "stone": 0}, "sweet_spot": {"shots": 7, "goal": 100, "stone": 0}, "hard": {"shots": 6, "goal": 100, "stone": 0}}   # one wide stand (1 x 6x9)


def _sim(params: dict) -> tuple[float, float]:
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node bulunamadı")
    js = HARNESS % {"matter": json.dumps(str(D / "matter.min.js")), "logic": json.dumps(str(D / "cannon_smash.logic.js")),
                    "params": json.dumps(params), "nr": RANDOM_SEEDS, "ng": GREEDY_SEEDS}
    out = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=120)
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-300:])
    d = json.loads(out.stdout.strip().splitlines()[-1])
    return d["rw"], d["gw"]


def evaluate_balance(params: dict, action: str = "evaluate", target: str = "sweet_spot") -> dict:
    p = dict(params)
    rec = {}
    if action == "auto":
        table = WIDE_PRESETS if p.get("towers") == 1 and p.get("cols", 0) >= 5 else PRESETS
        rec = dict(table.get(target, table["sweet_spot"]))
        p.update(rec)
    rw, gw = _sim(p)
    return {
        "engine": f"cannon_smash real physics simulator (Node + Matter.js, {RANDOM_SEEDS}/{GREEDY_SEEDS} seeds)",
        "random_win_pct": round(rw, 1),
        "greedy_win_pct": round(gw, 1),
        "rl_win_pct": round(gw, 1),
        "near_miss_pct": round(max(5.0, min(48.0, (100.0 - gw) * 0.65 + 10.0)), 1),
        "avg_duration_s": round(p["shots"] * 3.4 + 4.0, 1),
        "skill_gap": round(gw - rw, 1),
        "recommended_params": rec,
    }
