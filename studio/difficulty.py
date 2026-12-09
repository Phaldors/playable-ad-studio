"""Difficulty: bots play the real built ad (the same JavaScript a player gets), on the level that ad ships with.

Two players are measured:
  careful  takes the best move it can see on every turn (one run: the level and the player are both fixed, so repeating it changes nothing)
  casual   takes that best move half of the time and a random legal move otherwise (many runs, seeded)
The page clock is faked, so animations cost no real time. `seconds` is an estimate (moves x SECONDS_PER_MOVE plus the opening), not a human timing.
Cannon Smash runs the game's own logic and physics in Node instead of a browser, same two players, same level seed.
Only the games in GAMES can be measured. Usage: python -m studio.difficulty runs/<run>/variants/v00.config.json [--runs 30]"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from .config import validate_config
from .render import render_html

SECONDS_PER_MOVE = 1.4      # assumption: a person looking for the move, then two taps or one drag
OPENING_S = 2.0
TOO_EASY_CASUAL_PCT = 80
TOO_LONG_S = 30
PARALLEL = 6
STEP_MS = {"match3": 500, "merge_up": 400, "bottle_sort": 200, "block_blast": 700}   # game time given to each move before the bot looks again
CHEAP_FRAMES = "window.requestAnimationFrame = cb => setTimeout(() => cb(performance.now()), 250);"      # frames only draw effects in these games

# Each bot is a page function (useBest) -> "won" | "lost" | "moved": it picks one move, plays it, and says where the game stands.
BOTS = {
    "match3": """useBest => {
        const a = window.__ad; if (a.won()) return 'won'; if (a.moves() <= 0) return 'lost'; if (a.busy()) return 'wait';
        let move = useBest ? a.bestMove() : null;
        if (!move) {
            const k = a.kinds(), n = a.size, boost = new Set(a.boosters().map(b => b.r + ',' + b.c)), legal = [];
            const run = (r, c) => { const v = k[r][c]; let h = 1, w = 1;
                for (let i = c - 1; i >= 0 && k[r][i] === v; i--) h++; for (let i = c + 1; i < n && k[r][i] === v; i++) h++;
                for (let i = r - 1; i >= 0 && k[i][c] === v; i--) w++; for (let i = r + 1; i < n && k[i][c] === v; i++) w++; return Math.max(h, w) >= 3; };
            for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) for (const [dr, dc] of [[0, 1], [1, 0]]) {
                const r2 = r + dr, c2 = c + dc; if (r2 >= n || c2 >= n || a.crateAt(r, c) || a.crateAt(r2, c2)) continue;
                const swap = () => { const t = k[r][c]; k[r][c] = k[r2][c2]; k[r2][c2] = t; };
                swap(); if (run(r, c) || run(r2, c2) || boost.has(r + ',' + c) || boost.has(r2 + ',' + c2)) legal.push({ a: [r, c], b: [r2, c2] }); swap();
            }
            if (!legal.length) return 'lost';
            move = legal[Math.floor(window.__rnd() * legal.length)];
        }
        a.tap(move.a[0], move.a[1]); a.tap(move.b[0], move.b[1]); return 'moved';
    }""",
    "merge_up": """useBest => {
        const a = window.__ad; if (a.solved()) return 'won'; if (a.movesLeft() <= 0) return 'lost';
        let pair = useBest ? a.pair() : null;
        if (!pair) {
            const b = a.board(), legal = [];
            for (let i = 0; i < b.length; i++) for (let j = i + 1; j < b.length; j++) if (b[i] && b[i] === b[j] && b[i] < a.target) legal.push([i, j]);
            if (!legal.length) return 'lost';
            pair = legal[Math.floor(window.__rnd() * legal.length)];
        }
        a.tap(pair[0]); a.tap(pair[1]); return 'moved';
    }""",
    "bottle_sort": """useBest => {
        const a = window.__ad; if (a.solved()) return 'won'; if (a.deadlocked()) return 'lost';
        if (window.__cap === undefined) window.__cap = 2 * (a.solve() || []).length + 6;      // no move limit in the game: a player gives up at about twice the shortest way
        if (a.moves() >= window.__cap) return 'lost';
        let pour = useBest ? (a.solve() || [])[0] : null;
        if (!pour) {
            const t = a.tubes(), size = Math.max(...t.map(x => x.length)), legal = [];
            const top = x => x[x.length - 1], plain = x => x.every(v => v === x[0]);
            for (let i = 0; i < t.length; i++) for (let j = 0; j < t.length; j++) {
                if (i === j || !t[i].length || t[j].length >= size) continue;
                if (t[j].length ? top(t[j]) === top(t[i]) : !plain(t[i])) legal.push([i, j]);
            }
            if (!legal.length) return 'lost';
            pour = legal[Math.floor(window.__rnd() * legal.length)];
        }
        const tubes = document.querySelectorAll('.btube'); tubes[pour[0]].click(); tubes[pour[1]].click(); return 'moved';
    }""",
    "block_blast": """useBest => {
        const a = window.__ad; if (a.solved()) return 'won'; if (a.over()) return 'lost';
        const g = a.grid(), n = a.size, legal = [];
        a.tray().forEach((p, i) => { if (p.used) return;
            for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
                if (!p.sh.every(([dx, dy]) => x + dx < n && y + dy < n && x + dx >= 0 && y + dy >= 0 && !g[y + dy][x + dx])) continue;
                const h = g.map(r => r.slice()); p.sh.forEach(([dx, dy]) => h[y + dy][x + dx] = 1);
                let lines = 0, near = 0;
                for (let k = 0; k < n; k++) { const row = h[k].filter(Boolean).length, col = h.filter(r => r[k]).length;
                    lines += (row === n) + (col === n); near += row * row + col * col; }
                legal.push({ i, x, y, score: lines * 10000 + near });                         // clear a line first, otherwise build up the fullest lines
            } });
        if (!legal.length) return 'lost';
        const m = useBest ? legal.reduce((p, q) => q.score > p.score ? q : p) : legal[Math.floor(window.__rnd() * legal.length)];
        a.place(m.i, m.x, m.y); return 'moved';
    }""",
}


async def _play(browser, url: str, module: str, best_share: float, seed: int) -> tuple[bool, int]:
    """One game in its own tab. Returns (won, moves made)."""
    context = await browser.new_context(viewport={"width": 390, "height": 760})
    try:
        page = await context.new_page()
        await page.clock.install(time=0)
        await page.add_init_script(CHEAP_FRAMES)
        await page.goto(url)
        await page.clock.pause_at(5000)                                       # from here on game time moves only when the bot says so
        await page.clock.run_for(3500)                                        # the ad's own opening move, if any
        await page.evaluate("""s => { let a = s >>> 0; window.__rnd = () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ t >>> 15, t | 1);
            t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }""", seed)
        moves = 0
        for _ in range(240):
            state = await page.evaluate(f"([share]) => ({BOTS[module]})(window.__rnd() < share)", [best_share])
            if state in ("won", "lost"):
                return state == "won", moves
            moves += state == "moved"
            await page.clock.run_for(STEP_MS[module])
        return False, moves
    finally:
        await context.close()


async def _play_all(url: str, module: str, runs: int) -> list[tuple[bool, int]]:
    """The careful game first, then the casual ones, a few tabs at a time."""
    from playwright.async_api import async_playwright
    gate = asyncio.Semaphore(PARALLEL)
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome", headless=True)

        async def one(share: float, seed: int):
            async with gate:
                return await _play(browser, url, module, share, seed)
        try:
            return await asyncio.gather(one(1.0, 1), *(one(0.5, 100 + i) for i in range(runs)))
        finally:
            await browser.close()


CANNON_DIR = Path(__file__).parent / "ext_modules" / "cannon_smash"
CANNON_SECONDS_PER_SHOT = 2.0       # assumption: aim, fire and watch most of the fall
GAMES = (*BOTS, "cannon_smash")
CANNON_JS = r"""
const fs = require('fs'); global.Matter = require(%(matter)s);
eval(fs.readFileSync(%(logic)s, 'utf8') + ';global.CSLogic = CSLogic;');
const params = %(params)s, SEED = %(seed)s;
function play(share, botSeed){
  const L = CSLogic.makeLayout(params, CSLogic.rngOf(SEED)), w = new CSLogic.World(L), rnd = CSLogic.rngOf(botSeed), need = Math.ceil(L.TOTAL * params.goal / 100);
  if (params.intro){ const s = CSLogic.introShot(L); w.hit(s.t, s.lx, s.ly); w.runToRest(420); }
  let shots = 0;
  while (shots < params.shots && w.cleared() < need){
    let aim = rnd() < share ? w.bestShot(6) : null;
    if (!aim){
      const live = w.items.filter(it => !it.gone && !it.fell); if (!live.length) break;
      const it = live[Math.floor(rnd() * live.length)], c = w.center(it);
      aim = { t: it.t, lx: c.x + (rnd() - .5) * it.w * .6, ly: c.y + (rnd() - .5) * it.h * .6 };
    }
    w.hit(aim.t, aim.lx, aim.ly); w.runToRest(420); shots++;
  }
  const won = w.cleared() >= need; w.destroy(); return [won, shots];
}
const out = [play(1, 1)];
for (let i = 0; i < %(runs)d; i++) out.push(play(0.5, 100 + i));
console.log(JSON.stringify(out));
"""


def _play_cannon(params: dict, seed: int, runs: int) -> list[tuple[bool, int]]:
    node = shutil.which("node")
    if not node:
        raise RuntimeError("node is not installed")
    js = CANNON_JS % {"matter": json.dumps(str(CANNON_DIR / "matter.min.js")), "logic": json.dumps(str(CANNON_DIR / "cannon_smash.logic.js")),
                      "params": json.dumps(params), "seed": json.dumps(seed), "runs": runs}
    out = subprocess.run([node, "-e", js], capture_output=True, text=True, timeout=600)
    if out.returncode != 0:
        raise RuntimeError(out.stderr[-300:])
    return [(bool(w), int(n)) for w, n in json.loads(out.stdout.strip().splitlines()[-1])]


def verdict(careful_won: bool, casual_pct: float, seconds: float) -> dict:
    if not careful_won:
        return {"band": "Too Hard", "color": "#ef4444", "summary": "Even the best move on every turn does not finish this level."}
    if casual_pct >= TOO_EASY_CASUAL_PCT:
        return {"band": "Too Easy", "color": "#f59e0b", "summary": f"A casual player wins {casual_pct:.0f}% of the time: there is no tension."}
    if seconds > TOO_LONG_S:
        return {"band": "Too Long", "color": "#f59e0b", "summary": f"About {seconds:.0f} s to finish: long for an ad."}
    return {"band": "Balanced", "color": "#22c55e", "summary": "Winnable with attention, losable without it."}


def measure(config: dict, runs: int = 30) -> dict:
    """Plays the level of `config` and returns win rates, moves, estimated seconds and a verdict."""
    cfg, errors = validate_config(config)
    if errors:
        raise ValueError("; ".join(errors[:3]))
    if cfg.module not in GAMES:
        raise ValueError(f"no difficulty bot for {cfg.module}")
    if cfg.module == "cannon_smash":
        results, per_move = _play_cannon(cfg.model_dump(mode="json")["params"], cfg.seed, runs), CANNON_SECONDS_PER_SHOT
    else:
        with tempfile.TemporaryDirectory() as tmp:
            html = Path(tmp) / "ad.html"
            html.write_text(render_html(cfg))
            results, per_move = asyncio.run(_play_all(html.as_uri(), cfg.module, runs)), SECONDS_PER_MOVE
    (careful_won, careful_moves), casual = results[0], results[1:]
    casual_pct = round(100 * sum(w for w, _ in casual) / len(casual), 1)
    seconds = round(OPENING_S + careful_moves * per_move, 1)
    return {"module": cfg.module, "careful_won": careful_won, "careful_moves": careful_moves, "casual_win_pct": casual_pct, "runs": runs,
            "seconds": seconds, "verdict": verdict(careful_won, casual_pct, seconds)}


def _key(config: dict) -> str:
    """Changes when anything that decides a result changes: the level, the game's code, or the bots."""
    h = hashlib.sha256(json.dumps([config.get("module"), config.get("seed"), config.get("params")], sort_keys=True).encode())
    root, module = Path(__file__).parent, str(config.get("module"))
    for path in [Path(__file__), root / "modules" / f"{module}.js", *sorted((root / "ext_modules" / module).glob("*.js"))]:
        if path.is_file():
            h.update(path.read_bytes())
    return h.hexdigest()[:16]


def saved(run_dir: Path, variant: str, config: dict) -> dict | None:
    """The stored result of a variant, unless the level or the game has changed since."""
    try:
        result = json.loads((run_dir / "difficulty" / f"{variant}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return result if result.get("key") == _key(config) else None


def measure_variant(run_dir: Path, variant: str) -> dict:
    """Result of one variant of a run: the stored one, or a new measurement that is then stored."""
    config = json.loads((run_dir / "variants" / f"{variant}.config.json").read_text(encoding="utf-8"))
    result = saved(run_dir, variant, config)
    if result is None:
        result = {**measure(config), "key": _key(config)}
        (run_dir / "difficulty").mkdir(exist_ok=True)
        (run_dir / "difficulty" / f"{variant}.json").write_text(json.dumps(result), encoding="utf-8")
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("configs", nargs="+")
    ap.add_argument("--runs", type=int, default=30)
    a = ap.parse_args()
    for path in a.configs:
        r = measure(json.loads(Path(path).read_text()), a.runs)
        print(f"{r['module']:12} careful {'wins' if r['careful_won'] else 'LOSES'} in {r['careful_moves']:2} moves (~{r['seconds']} s) | "
              f"casual wins {r['casual_win_pct']:5}% | {r['verdict']['band']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
