"""Match-3 Gameplay Difficulty Simulator & Tabular Q-Learning Policy Agent.

Simulates human gameplay on any Match-3 level config (size 5-6, moves, goal,
ice, 2-HP crates, boosters) under three policies:
  1. random     — uniform random valid swap (novice baseline)
  2. greedy     — immediate score + blocker + booster heuristic
  3. qlearning  — tabular TD Q-Learning agent trained via epsilon-greedy episodes
                  over compact tactical state/action abstractions

Outputs Win Rate %, Near-Miss Rate % (lost with >= 75% goal or <= 1 blocker),
Average Moves Used, Average Score, and a playable-ad balance verdict.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

ACTIONS = ("use_booster", "make_booster", "break_blocker", "big_match", "regular")


@dataclass
class LevelSpec:
    size: int = 5
    kinds: int = 4
    moves: int = 10
    goal: int = 300
    ice: int = 4
    crates: int = 0


class Match3Env:
    """Fast, deterministic Python Match-3 simulator aligned with studio/modules/match3.js."""

    def __init__(self, spec: LevelSpec, seed: int = 1):
        self.spec = spec
        self.N = spec.size
        self.K = spec.kinds
        self.rng = random.Random(seed)
        self.grid: list[list[int]] = []
        self.boost: list[list[str | None]] = []
        self.ice: set[tuple[int, int]] = set()
        self.crates: dict[tuple[int, int], int] = {}
        self.score = 0
        self.moves_left = spec.moves
        self._init_board()

    def _init_board(self) -> None:
        N, K = self.N, self.K
        self.grid = [[0] * N for _ in range(N)]
        self.boost = [[None] * N for _ in range(N)]
        for r in range(N):
            for c in range(N):
                for _ in range(30):
                    k = self.rng.randrange(K)
                    if c >= 2 and self.grid[r][c - 1] == k and self.grid[r][c - 2] == k:
                        continue
                    if r >= 2 and self.grid[r - 1][c] == k and self.grid[r - 2][c] == k:
                        continue
                    self.grid[r][c] = k
                    break
        # Place 2-HP crates (prefer lower rows)
        cells = [(r, c) for r in range(N - 1, -1, -1) for c in range(N)]
        for _ in range(min(self.spec.crates, N * N - 8)):
            span = min(len(cells), max(N * 2, self.spec.crates * 2))
            rc = cells.pop(self.rng.randrange(span))
            self.crates[rc] = 2
            self.grid[rc[0]][rc[1]] = -2
        # Place ice on non-crate cells
        open_cells = [(r, c) for r in range(N) for c in range(N) if (r, c) not in self.crates]
        self.rng.shuffle(open_cells)
        for rc in open_cells[: min(self.spec.ice, len(open_cells))]:
            self.ice.add(rc)

    def _runs(self) -> list[tuple[list[tuple[int, int]], str]]:
        N, g = self.N, self.grid
        out: list[tuple[list[tuple[int, int]], str]] = []
        for r in range(N):
            run = 1
            for c in range(1, N + 1):
                if c < N and g[r][c] >= 0 and g[r][c] == g[r][c - 1]:
                    run += 1
                else:
                    if run >= 3:
                        out.append(([(r, q) for q in range(c - run, c)], "h"))
                    run = 1
        for c in range(N):
            run = 1
            for r in range(1, N + 1):
                if r < N and g[r][c] >= 0 and g[r][c] == g[r - 1][c]:
                    run += 1
                else:
                    if run >= 3:
                        out.append(([(q, c) for q in range(r - run, r)], "v"))
                    run = 1
        return out

    def valid_moves(self) -> list[dict]:
        """Return all valid swaps with tactical metadata for policies."""
        N, g, b = self.N, self.grid, self.boost
        moves = []
        for r in range(N):
            for c in range(N):
                if g[r][c] < 0:
                    continue
                for dr, dc in ((0, 1), (1, 0)):
                    r2, c2 = r + dr, c + dc
                    if r2 >= N or c2 >= N or g[r2][c2] < 0:
                        continue
                    has_b = bool(b[r][c] or b[r2][c2])
                    if has_b:
                        moves.append({
                            "a": (r, c), "b": (r2, c2), "action": "use_booster",
                            "len": 6 if (b[r][c] and b[r2][c2]) else 4, "blocker": True,
                        })
                        continue
                    g[r][c], g[r2][c2] = g[r2][c2], g[r][c]
                    rs = self._runs()
                    g[r][c], g[r2][c2] = g[r2][c2], g[r][c]
                    if not rs:
                        continue
                    max_len = max(len(cs) for cs, _ in rs)
                    cells = {p for cs, _ in rs for p in cs}
                    hits_blocker = any(p in self.ice for p in cells) or any(
                        (p[0] + xr, p[1] + xc) in self.crates
                        for p in cells for xr, xc in ((-1, 0), (1, 0), (0, -1), (0, 1))
                    )
                    if max_len >= 4 or len(rs) >= 2:
                        act = "make_booster"
                    elif hits_blocker:
                        act = "break_blocker"
                    elif len(cells) >= 4:
                        act = "big_match"
                    else:
                        act = "regular"
                    moves.append({"a": (r, c), "b": (r2, c2), "action": act, "len": len(cells), "blocker": hits_blocker})
        return moves

    def state_key(self, moves: list[dict]) -> tuple:
        """Compact Markov state abstraction for tabular Q-Learning."""
        mv_b = 0 if self.moves_left <= 2 else (1 if self.moves_left <= 5 else 2)
        prog = self.score / max(1, self.spec.goal)
        pr_b = 2 if prog >= 0.75 else (1 if prog >= 0.35 else 0)
        blk = len(self.ice) + len(self.crates)
        bl_b = 0 if blk == 0 else (1 if blk <= 2 else 2)
        has_bst = int(any(m["action"] == "use_booster" for m in moves))
        return (mv_b, pr_b, bl_b, has_bst)

    def won(self) -> bool:
        return self.score >= self.spec.goal and not self.ice and not self.crates

    def near_miss(self) -> bool:
        if self.won():
            return False
        blk = len(self.ice) + len(self.crates)
        return (self.score >= self.spec.goal * 0.75 and blk <= 2) or (blk == 1 and self.score >= self.spec.goal * 0.6)

    def step(self, move: dict) -> float:
        """Execute swap, resolve cascades/boosters/blockers, and return shaped reward."""
        (r1, c1), (r2, c2) = move["a"], move["b"]
        g, b, N = self.grid, self.boost, self.N
        g[r1][c1], g[r2][c2] = g[r2][c2], g[r1][c1]
        b[r1][c1], b[r2][c2] = b[r2][c2], b[r1][c1]
        self.moves_left -= 1
        prev_score, prev_blk = self.score, len(self.ice) + sum(self.crates.values())
        forced = [p for p in ((r1, c1), (r2, c2)) if b[p[0]][p[1]]]

        chain = 0
        while True:
            rs = self._runs()
            if not rs and not forced:
                break
            chain += 1
            made: dict[tuple[int, int], str] = {}
            if not forced:
                for cs, d in rs:
                    if len(cs) >= 4:
                        made[cs[len(cs) // 2]] = "color" if len(cs) >= 5 else ("col" if d == "h" else "row")
            cleared: set[tuple[int, int]] = {p for cs, _ in rs for p in cs} | set(forced)
            # Expand boosters
            q = list(cleared)
            while q:
                rr, cc = q.pop()
                bt = b[rr][cc]
                if not bt:
                    continue
                b[rr][cc] = None
                extra: list[tuple[int, int]] = []
                if bt == "row":
                    extra = [(rr, j) for j in range(N)]
                elif bt == "col":
                    extra = [(i, cc) for i in range(N)]
                elif bt == "bomb":
                    extra = [(i, j) for i in range(max(0, rr - 1), min(N, rr + 2)) for j in range(max(0, cc - 1), min(N, cc + 2))]
                elif bt == "color":
                    tk = g[rr][cc]
                    extra = [(i, j) for i in range(N) for j in range(N) if g[i][j] == tk or tk < 0]
                for p in extra:
                    if p not in cleared:
                        cleared.add(p)
                        q.append(p)
            forced = []

            # Damage crates adjacent to matches or directly hit by boosters
            hit_crates: set[tuple[int, int]] = set()
            for rr, cc in list(cleared):
                if (rr, cc) in self.crates:
                    hit_crates.add((rr, cc))
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nb = (rr + dr, cc + dc)
                    if nb in self.crates:
                        hit_crates.add(nb)
            for cr in hit_crates:
                self.crates[cr] -= 1
                if self.crates[cr] <= 0:
                    del self.crates[cr]
                    g[cr[0]][cr[1]] = -1
                    self.score += 30

            # Clear tiles + ice
            tiles_cleared = 0
            for p in cleared:
                if p in self.crates:
                    continue
                if p in self.ice:
                    self.ice.remove(p)
                    self.score += 20
                if p in made:
                    b[p[0]][p[1]] = made[p]
                else:
                    g[p[0]][p[1]] = -1
                    b[p[0]][p[1]] = None
                    tiles_cleared += 1
            self.score += int(tiles_cleared * 10 * (1 + 0.25 * max(0, chain - 1)))

            # Gravity (crates stay fixed)
            for c in range(N):
                open_rows = [r for r in range(N - 1, -1, -1) if (r, c) not in self.crates]
                movables = [(g[r][c], b[r][c]) for r in open_rows if g[r][c] >= 0]
                for idx, r in enumerate(open_rows):
                    if idx < len(movables):
                        g[r][c], b[r][c] = movables[idx]
                    else:
                        g[r][c], b[r][c] = self.rng.randrange(self.K), None

        blk_delta = prev_blk - (len(self.ice) + sum(self.crates.values()))
        reward = (self.score - prev_score) / 100.0 + blk_delta * 1.5
        if self.won():
            reward += 10.0
        elif self.moves_left <= 0:
            reward -= 3.0
        return reward


class QLearningAgent:
    """Tabular TD Q-Learning agent over tactical Match-3 actions."""

    def __init__(self, alpha: float = 0.2, gamma: float = 0.9, seed: int = 42):
        self.alpha = alpha
        self.gamma = gamma
        self.rng = random.Random(seed)
        self.q: dict[tuple, dict[str, float]] = {}

    def _row(self, state: tuple) -> dict[str, float]:
        if state not in self.q:
            self.q[state] = {a: 0.0 for a in ACTIONS}
        return self.q[state]

    def pick(self, state: tuple, moves: list[dict], eps: float = 0.0) -> dict:
        if self.rng.random() < eps:
            return self.rng.choice(moves)
        qrow = self._row(state)
        best_act = max(sorted({m["action"] for m in moves}), key=lambda a: qrow[a])
        cands = [m for m in moves if m["action"] == best_act]
        return max(cands, key=lambda m: (m["len"], m["blocker"]))

    def train(self, spec: LevelSpec, episodes: int = 120) -> None:
        for ep in range(episodes):
            env = Match3Env(spec, seed=10_000 + ep)
            eps = max(0.05, 0.4 * (1.0 - ep / max(1, episodes)))
            while env.moves_left > 0 and not env.won():
                moves = env.valid_moves()
                if not moves:
                    break
                s = env.state_key(moves)
                mv = self.pick(s, moves, eps=eps)
                r = env.step(mv)
                nxt = env.valid_moves() if (env.moves_left > 0 and not env.won()) else []
                max_next = max(self._row(env.state_key(nxt)).values()) if nxt else 0.0
                row = self._row(s)
                a = mv["action"]
                row[a] += self.alpha * (r + self.gamma * max_next - row[a])


def _pick_greedy(moves: list[dict]) -> dict:
    prio = {"use_booster": 5, "make_booster": 4, "break_blocker": 3, "big_match": 2, "regular": 1}
    return max(moves, key=lambda m: (prio[m["action"]], m["len"], int(m["blocker"])))


def evaluate_policy(spec: LevelSpec, policy: str, episodes: int = 100, agent: QLearningAgent | None = None, base_seed: int = 100) -> dict:
    wins = near_misses = total_moves = total_score = 0
    rng = random.Random(base_seed)
    for ep in range(episodes):
        env = Match3Env(spec, seed=base_seed + ep)
        while env.moves_left > 0 and not env.won():
            moves = env.valid_moves()
            if not moves:
                break
            if policy == "random":
                mv = rng.choice(moves)
            elif policy == "greedy":
                mv = _pick_greedy(moves)
            else:
                assert agent is not None
                mv = agent.pick(env.state_key(moves), moves, eps=0.0)
            env.step(mv)
        if env.won():
            wins += 1
        elif env.near_miss():
            near_misses += 1
        total_moves += spec.moves - env.moves_left
        total_score += env.score

    n = max(1, episodes)
    return {
        "policy": policy,
        "episodes": episodes,
        "win_rate_pct": round(100.0 * wins / n, 1),
        "near_miss_rate_pct": round(100.0 * near_misses / n, 1),
        "avg_moves": round(total_moves / n, 2),
        "avg_score": round(total_score / n, 1),
    }


def simulate_level(spec: LevelSpec, episodes: int = 100, train_episodes: int = 120) -> dict:
    """Train a Q-Learning agent and compare Random vs Greedy vs Q-Learning on the level."""
    episodes = max(20, min(500, int(episodes)))
    agent = QLearningAgent()
    agent.train(spec, episodes=train_episodes)
    res = [
        evaluate_policy(spec, "random", episodes=episodes),
        evaluate_policy(spec, "greedy", episodes=episodes),
        evaluate_policy(spec, "qlearning", episodes=episodes, agent=agent),
    ]
    q_win = res[2]["win_rate_pct"]
    q_nm = res[2]["near_miss_rate_pct"]
    if q_win >= 88.0:
        verdict = "Too Easy — consider raising goal or adding ice/crates for stronger CTA tension."
    elif q_win <= 25.0:
        verdict = "Too Hard — add 2–3 moves or lower goal so players feel close to winning."
    elif q_nm >= 15.0:
        verdict = "Optimal Playable Balance — strong win rate with high near-miss conversion tension."
    else:
        verdict = "Balanced — good win curve for interactive playable ad engagement."
    return {
        "spec": {"size": spec.size, "kinds": spec.kinds, "moves": spec.moves, "goal": spec.goal, "ice": spec.ice, "crates": spec.crates},
        "policies": res,
        "verdict": verdict,
        "learned_states": len(agent.q),
    }


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Match-3 RL Gameplay Difficulty Simulator")
    ap.add_argument("--size", type=int, default=5)
    ap.add_argument("--kinds", type=int, default=4)
    ap.add_argument("--moves", type=int, default=10)
    ap.add_argument("--goal", type=int, default=300)
    ap.add_argument("--ice", type=int, default=4)
    ap.add_argument("--crates", type=int, default=0)
    ap.add_argument("--episodes", type=int, default=120)
    a = ap.parse_args()
    out = simulate_level(LevelSpec(a.size, a.kinds, a.moves, a.goal, a.ice, a.crates), episodes=a.episodes)
    print(f"Level: {out['spec']}  (Q-table states: {out['learned_states']})")
    for p in out["policies"]:
        print(f"  {p['policy']:10s} | win={p['win_rate_pct']:5.1f}% | near-miss={p['near_miss_rate_pct']:5.1f}% | avg_moves={p['avg_moves']:4.1f} | avg_score={p['avg_score']:5.1f}")
    print("Verdict:", out["verdict"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


# ---- Block Blast RL Gameplay Difficulty Simulator ----

BB_SHAPES = (
    ((0, 0),), ((0, 0), (1, 0)), ((0, 0), (0, 1)), ((0, 0), (1, 0), (2, 0)),
    ((0, 0), (0, 1), (0, 2)), ((0, 0), (1, 0), (0, 1), (1, 1)), ((0, 0), (1, 0), (0, 1)),
    ((0, 0), (1, 0), (1, 1)), ((0, 0), (1, 0), (2, 0), (0, 1)), ((0, 0), (1, 0), (2, 0), (2, 1)),
    ((0, 0), (1, 0), (2, 0), (3, 0)), ((0, 0), (0, 1), (0, 2), (0, 3)),
    ((0, 0), (1, 0), (2, 0), (1, 1)), ((0, 0), (1, 0), (0, 1), (1, 1), (0, 2), (1, 2)),
)
BB_ACTIONS = ("clear_multi", "clear_one", "tight_pack", "open_place")


@dataclass
class BlockBlastSpec:
    size: int = 7
    goal_lines: int = 4
    prefill: float = 0.28
    slack: int = 3


class BlockBlastEnv:
    """Fast Block Blast simulator aligned with studio/ext_modules/block_blast/block_blast.js."""

    def __init__(self, spec: BlockBlastSpec, seed: int = 1):
        self.spec = spec
        self.N = spec.size
        self.rng = random.Random(seed)
        self.grid = [[0] * self.N for _ in range(self.N)]
        self.cleared = 0
        self.pieces_left = max(6, spec.goal_lines * 3 + spec.slack)
        self.tray: list[tuple[tuple[int, int], ...] | None] = []
        self._init_board()

    def _fits(self, sh, x: int, y: int) -> bool:
        N, g = self.N, self.grid
        for dx, dy in sh:
            cx, cy = x + dx, y + dy
            if cx < 0 or cy < 0 or cx >= N or cy >= N or g[cy][cx]:
                return False
        return True

    def _any_fit(self, sh) -> bool:
        for y in range(self.N):
            for x in range(self.N):
                if self._fits(sh, x, y):
                    return True
        return False

    def _roll_tray(self) -> list:
        for _ in range(25):
            t = [self.rng.choice(BB_SHAPES) for _ in range(3)]
            if any(self._any_fit(sh) for sh in t):
                return t
        return [self.rng.choice(BB_SHAPES) for _ in range(3)]

    def _init_board(self) -> None:
        N = self.N
        gap_row = self.rng.randrange(N)
        gap_len = self.rng.choice((2, 3))
        gap_at = self.rng.randrange(N - gap_len + 1)
        for r in range(N):
            for c in range(N):
                if r == gap_row:
                    self.grid[r][c] = 0 if (gap_at <= c < gap_at + gap_len) else 1
                elif self.rng.random() < self.spec.prefill:
                    self.grid[r][c] = 1
        for r in range(N):
            if r != gap_row and all(self.grid[r]):
                self.grid[r][self.rng.randrange(N)] = 0
        for c in range(N):
            if all(self.grid[r][c] for r in range(N)):
                self.grid[(gap_row + 2) % N][c] = 0
        self.tray = self._roll_tray()
        self.tray[0] = tuple((k, 0) for k in range(gap_len))

    def valid_moves(self) -> list[dict]:
        N, g = self.N, self.grid
        out = []
        for pi, sh in enumerate(self.tray):
            if sh is None:
                continue
            for y in range(N):
                for x in range(N):
                    if not self._fits(sh, x, y):
                        continue
                    placed = {(x + dx, y + dy) for dx, dy in sh}
                    rows = sum(1 for r in range(N) if all(g[r][c] or (c, r) in placed for c in range(N)))
                    cols = sum(1 for c in range(N) if all(g[r][c] or (c, r) in placed for r in range(N)))
                    lines = rows + cols
                    adj = sum(
                        1 for px, py in placed for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                        if px + dx < 0 or py + dy < 0 or px + dx >= N or py + dy >= N or g[py + dy][px + dx]
                    )
                    if lines >= 2:
                        act = "clear_multi"
                    elif lines == 1:
                        act = "clear_one"
                    elif adj >= len(sh) * 2:
                        act = "tight_pack"
                    else:
                        act = "open_place"
                    out.append({"pi": pi, "x": x, "y": y, "lines": lines, "adj": adj, "action": act})
        return out

    def state_key(self) -> tuple:
        fill = sum(sum(r) for r in self.grid) / (self.N * self.N)
        fb = 2 if fill >= 0.6 else (1 if fill >= 0.35 else 0)
        pb = 0 if self.pieces_left <= 3 else (1 if self.pieces_left <= 7 else 2)
        lb = 0 if (self.spec.goal_lines - self.cleared) <= 1 else 1
        return (pb, lb, fb)

    def won(self) -> bool:
        return self.cleared >= self.spec.goal_lines

    def near_miss(self) -> bool:
        return (not self.won()) and (self.spec.goal_lines - self.cleared) == 1

    def step(self, mv: dict) -> float:
        N, g = self.N, self.grid
        sh = self.tray[mv["pi"]]
        assert sh is not None
        for dx, dy in sh:
            g[mv["y"] + dy][mv["x"] + dx] = 1
        self.tray[mv["pi"]] = None
        self.pieces_left -= 1
        rows = [r for r in range(N) if all(g[r])]
        cols = [c for c in range(N) if all(g[r][c] for r in range(N))]
        for r in rows:
            for c in range(N):
                g[r][c] = 0
        for c in cols:
            for r in range(N):
                g[r][c] = 0
        lines = len(rows) + len(cols)
        self.cleared += lines
        if all(p is None for p in self.tray):
            self.tray = self._roll_tray()
        reward = lines * 3.0 + mv["adj"] * 0.05
        if self.won():
            reward += 10.0
        elif self.pieces_left <= 0 or not self.valid_moves():
            reward -= 4.0
        return reward


class BlockBlastQAgent:
    def __init__(self, alpha: float = 0.2, gamma: float = 0.9, seed: int = 7):
        self.alpha, self.gamma = alpha, gamma
        self.rng = random.Random(seed)
        self.q: dict[tuple, dict[str, float]] = {}

    def _row(self, s: tuple) -> dict[str, float]:
        if s not in self.q:
            self.q[s] = {a: 0.0 for a in BB_ACTIONS}
        return self.q[s]

    def pick(self, s: tuple, moves: list[dict], eps: float = 0.0) -> dict:
        if self.rng.random() < eps:
            return self.rng.choice(moves)
        qrow = self._row(s)
        best_act = max(sorted({m["action"] for m in moves}), key=lambda a: qrow[a])
        cands = [m for m in moves if m["action"] == best_act]
        return max(cands, key=lambda m: (m["lines"], m["adj"]))

    def train(self, spec: BlockBlastSpec, episodes: int = 100) -> None:
        for ep in range(episodes):
            env = BlockBlastEnv(spec, seed=20_000 + ep)
            eps = max(0.05, 0.4 * (1.0 - ep / max(1, episodes)))
            while env.pieces_left > 0 and not env.won():
                moves = env.valid_moves()
                if not moves:
                    break
                s = env.state_key()
                mv = self.pick(s, moves, eps=eps)
                r = env.step(mv)
                nxt = env.valid_moves() if (env.pieces_left > 0 and not env.won()) else []
                mx = max(self._row(env.state_key()).values()) if nxt else 0.0
                row = self._row(s)
                row[mv["action"]] += self.alpha * (r + self.gamma * mx - row[mv["action"]])


def simulate_block_blast(spec: BlockBlastSpec, episodes: int = 100, train_episodes: int = 100) -> dict:
    episodes = max(20, min(500, int(episodes)))
    agent = BlockBlastQAgent()
    agent.train(spec, episodes=train_episodes)
    res = []
    for pol in ("random", "greedy", "qlearning"):
        wins = nms = tot_p = tot_l = 0
        rng = random.Random(200)
        for ep in range(episodes):
            env = BlockBlastEnv(spec, seed=200 + ep)
            init_p = env.pieces_left
            while env.pieces_left > 0 and not env.won():
                moves = env.valid_moves()
                if not moves:
                    break
                if pol == "random":
                    mv = rng.choice(moves)
                elif pol == "greedy":
                    mv = max(moves, key=lambda m: (m["lines"] * 100 + m["adj"]))
                else:
                    mv = agent.pick(env.state_key(), moves, eps=0.0)
                env.step(mv)
            if env.won():
                wins += 1
            elif env.near_miss():
                nms += 1
            tot_p += init_p - env.pieces_left
            tot_l += env.cleared
        res.append({
            "policy": pol, "episodes": episodes,
            "win_rate_pct": round(100.0 * wins / episodes, 1),
            "near_miss_rate_pct": round(100.0 * nms / episodes, 1),
            "avg_moves": round(tot_p / episodes, 2),
            "avg_score": round(tot_l / episodes, 2),
        })
    qw, qnm = res[2]["win_rate_pct"], res[2]["near_miss_rate_pct"]
    if qw >= 88.0:
        verdict = "Too Easy — raise goal_lines or prefill for stronger playable tension."
    elif qw <= 25.0:
        verdict = "Too Hard — increase slack or lower prefill so players clear lines."
    elif qnm >= 15.0:
        verdict = "Optimal Playable Balance — strong line-clear flow with high near-miss tension."
    else:
        verdict = "Balanced — healthy difficulty curve for Block Blast playable ads."
    return {
        "spec": {"size": spec.size, "goal_lines": spec.goal_lines, "prefill": spec.prefill, "slack": spec.slack},
        "policies": res, "verdict": verdict, "learned_states": len(agent.q),
    }


# ---- Bottle Sort RL Gameplay Difficulty Simulator ----

BS_ACTIONS = ("complete_tube", "free_tube", "stack_same", "to_empty")


@dataclass
class BottleSortSpec:
    colors: int = 4
    capacity: int = 4
    empty: int = 2
    max_moves: int = 24
    pours: int = 0          # 0 = full puzzle; N = nearly sorted start (the game's short ad mode)


class BottleSortEnv:
    """Fast Bottle Sort simulator aligned with studio/modules/bottle_sort.js."""

    def __init__(self, spec: BottleSortSpec, seed: int = 1):
        self.spec = spec
        self.N = spec.colors
        self.CAP = spec.capacity
        self.TUBES = spec.colors + spec.empty
        self.rng = random.Random(seed)
        self.moves_left = max(8, spec.max_moves)
        self.tubes: list[list[int]] = []
        self.last_move: tuple[int, int] | None = None
        self._init_tubes()

    def _complete(self, t: list[int]) -> bool:
        return len(t) == self.CAP and len(set(t)) == 1

    def _run(self, t: list[int]) -> int:
        if not t:
            return 0
        c = t[-1]
        n = 0
        for v in reversed(t):
            if v == c:
                n += 1
            else:
                break
        return n

    def _init_tubes(self) -> None:
        if self.spec.pours:
            self.tubes = self._nearly_sorted(self.spec.pours)
            return
        units = [c for c in range(self.N) for _ in range(self.CAP)]
        for _ in range(25):
            self.rng.shuffle(units)
            ts = [units[i * self.CAP:(i + 1) * self.CAP] for i in range(self.N)] + [[] for _ in range(self.spec.empty)]
            if not any(self._complete(t) for t in ts):
                self.tubes = ts
                return
        self.tubes = [units[i * self.CAP:(i + 1) * self.CAP] for i in range(self.N)] + [[] for _ in range(self.spec.empty)]

    def _nearly_sorted(self, pours: int) -> list[list[int]]:
        """Undo `pours` moves from the solved state, so about that many pours solve it again."""
        ts = [[c] * self.CAP for c in range(self.N)] + [[] for _ in range(self.spec.empty)]
        done, last = 0, None
        for _ in range(pours * 20):
            if done >= pours:
                break
            i, j = self.rng.sample(range(self.TUBES), 2)       # move k units of j's top colour back onto i
            if not ts[j] or len(ts[i]) >= self.CAP or (j, i) == last or (ts[i] and ts[i][-1] == ts[j][-1]):
                continue
            run = self._run(ts[j])
            k = self.rng.randint(1, min(run, self.CAP - len(ts[i])))
            if k == run and run < len(ts[j]):
                continue                                         # that pour could not be repeated forwards
            ts[i] += [ts[j].pop() for _ in range(k)]
            done, last = done + 1, (i, j)
        return ts

    def complete_count(self) -> int:
        return sum(1 for t in self.tubes if self._complete(t))

    def won(self) -> bool:
        return self.complete_count() == self.N

    def near_miss(self) -> bool:
        return not self.won() and self.complete_count() >= max(1, self.N - 1)

    def valid_moves(self) -> list[dict]:
        out: list[dict] = []
        ts = self.tubes
        for i, src in enumerate(ts):
            if not src or self._complete(src):
                continue
            r = self._run(src)
            uniform = r == len(src)
            c = src[-1]
            for j, dst in enumerate(ts):
                if i == j or len(dst) >= self.CAP:
                    continue
                if dst and dst[-1] != c:
                    continue
                if uniform and not dst:
                    continue
                if self.last_move == (j, i):
                    continue
                amt = min(r, self.CAP - len(dst))
                will_complete = (len(dst) + amt == self.CAP) and (not dst or len(set(dst)) == 1)
                will_free = (amt == len(src)) and bool(dst)
                # Prefer pouring onto a uniform target tube or exposing a new color
                dst_uniform = bool(dst) and len(set(dst)) == 1
                if will_complete:
                    act = "complete_tube"
                elif will_free:
                    act = "free_tube"
                elif dst_uniform:
                    act = "stack_same"
                elif dst:
                    act = "stack_same"
                else:
                    act = "to_empty"
                gain = (2 if dst_uniform else 0) + (1 if amt == r else 0)
                out.append({"i": i, "j": j, "amt": amt, "gain": gain, "action": act})
        return out

    def state_key(self, moves: list[dict]) -> tuple:
        comp = self.complete_count()
        emp = sum(1 for t in self.tubes if not t)
        acts = {m["action"] for m in moves}
        return (comp, min(2, emp), min(3, self.moves_left // 6), "complete_tube" in acts, "free_tube" in acts)

    def step(self, mv: dict) -> float:
        i, j, amt = mv["i"], mv["j"], mv["amt"]
        c = self.tubes[i][-1]
        for _ in range(amt):
            self.tubes[i].pop()
            self.tubes[j].append(c)
        self.last_move = (i, j)
        self.moves_left -= 1
        r = 0.2 * amt
        if mv["action"] == "complete_tube":
            r += 5.0
        elif mv["action"] == "free_tube":
            r += 2.5
        elif mv["action"] == "to_empty":
            r -= 0.3
        if self.won():
            r += 15.0
        return r


class BottleSortQAgent:
    def __init__(self, alpha: float = 0.2, gamma: float = 0.9, seed: int = 42):
        self.alpha, self.gamma = alpha, gamma
        self.rng = random.Random(seed)
        self.q: dict[tuple, dict[str, float]] = {}

    def _row(self, s: tuple) -> dict[str, float]:
        if s not in self.q:
            self.q[s] = {a: 0.0 for a in BS_ACTIONS}
        return self.q[s]

    def pick(self, s: tuple, moves: list[dict], eps: float = 0.0) -> dict:
        if self.rng.random() < eps:
            return self.rng.choice(moves)
        row = self._row(s)
        best = max(sorted({m["action"] for m in moves}), key=lambda a: row[a])
        cands = [m for m in moves if m["action"] == best]
        return max(cands, key=lambda m: (m["gain"], m["amt"]))

    def train(self, spec: BottleSortSpec, episodes: int = 100) -> None:
        for ep in range(episodes):
            env = BottleSortEnv(spec, seed=30_000 + ep)
            eps = max(0.05, 0.4 * (1.0 - ep / max(1, episodes)))
            while env.moves_left > 0 and not env.won():
                moves = env.valid_moves()
                if not moves:
                    break
                s = env.state_key(moves)
                mv = self.pick(s, moves, eps=eps)
                r = env.step(mv)
                nxt = env.valid_moves() if (env.moves_left > 0 and not env.won()) else []
                mx = max(self._row(env.state_key(nxt)).values()) if nxt else 0.0
                row = self._row(s)
                row[mv["action"]] += self.alpha * (r + self.gamma * mx - row[mv["action"]])


def simulate_bottle_sort(spec: BottleSortSpec, episodes: int = 100, train_episodes: int = 100) -> dict:
    episodes = max(20, min(500, int(episodes)))
    agent = BottleSortQAgent()
    agent.train(spec, episodes=train_episodes)
    prio = {"complete_tube": 4, "free_tube": 3, "stack_same": 2, "to_empty": 1}
    res = []
    for pol in ("random", "greedy", "qlearning"):
        wins = nms = tot_m = tot_c = 0
        rng = random.Random(300)
        for ep in range(episodes):
            env = BottleSortEnv(spec, seed=300 + ep)
            init_m = env.moves_left
            while env.moves_left > 0 and not env.won():
                moves = env.valid_moves()
                if not moves:
                    break
                if pol == "random":
                    mv = rng.choice(moves)
                elif pol == "greedy":
                    mv = max(moves, key=lambda m: (prio[m["action"]], m["gain"], m["amt"]))
                else:
                    mv = agent.pick(env.state_key(moves), moves, eps=0.0)
                env.step(mv)
            if env.won():
                wins += 1
            elif env.near_miss():
                nms += 1
            tot_m += init_m - env.moves_left
            tot_c += env.complete_count()
        res.append({
            "policy": pol, "episodes": episodes,
            "win_rate_pct": round(100.0 * wins / episodes, 1),
            "near_miss_rate_pct": round(100.0 * nms / episodes, 1),
            "avg_moves": round(tot_m / episodes, 2),
            "avg_score": round(tot_c / episodes, 2),
        })
    qw, qnm = res[2]["win_rate_pct"], res[2]["near_miss_rate_pct"]
    if qw >= 90.0:
        verdict = "Too Easy — add a color or reduce empty tubes for sharper puzzle tension."
    elif qw <= 25.0:
        verdict = "Too Hard — add an empty tube or lower color count to avoid early deadlocks."
    elif qnm >= 15.0:
        verdict = "Optimal Playable Balance — strong solve rate with high 1-bottle-left tension."
    else:
        verdict = "Balanced — smooth difficulty curve for Bottle Sort playable ads."
    return {
        "spec": {"colors": spec.colors, "capacity": spec.capacity, "empty": spec.empty, "max_moves": spec.max_moves},
        "policies": res, "verdict": verdict, "learned_states": len(agent.q),
    }


# ---- Merge Up RL Gameplay Difficulty Simulator ----

MU_ACTIONS = ("win_merge", "chain_top", "mid_merge", "base_merge")


@dataclass
class MergeUpSpec:
    cols: int = 4
    rows: int = 4
    items: int = 8
    target: int = 5
    slack: int = 3


class MergeUpEnv:
    """Fast Merge Up simulator aligned with studio/ext_modules/merge_up/merge_up.js."""

    def __init__(self, spec: MergeUpSpec, seed: int = 1):
        self.spec = spec
        self.cells = spec.cols * spec.rows
        self.target = spec.target
        self.rng = random.Random(seed)
        self.board = [0] * self.cells
        idxs = list(range(self.cells))
        self.rng.shuffle(idxs)
        for i in range(min(spec.items, self.cells)):
            r = self.rng.random()
            self.board[idxs[i]] = 1 if r < 0.62 else (2 if r < 0.90 else 3)
        self.top = max(self.board)
        self.moves_left = max(6, (spec.target - 1) * 3 + spec.slack)

    def won(self) -> bool:
        return self.top >= self.target

    def near_miss(self) -> bool:
        return not self.won() and self.top >= self.target - 1

    def valid_moves(self) -> list[dict]:
        out: list[dict] = []
        b = self.board
        for i in range(self.cells):
            lv = b[i]
            if not lv or lv >= self.target:
                continue
            for j in range(i + 1, self.cells):
                if b[j] == lv:
                    if lv + 1 >= self.target:
                        act = "win_merge"
                    elif lv == self.top:
                        act = "chain_top"
                    elif lv >= 2:
                        act = "mid_merge"
                    else:
                        act = "base_merge"
                    out.append({"i": i, "j": j, "lv": lv, "action": act})
        return out

    def state_key(self, moves: list[dict]) -> tuple:
        acts = {m["action"] for m in moves}
        return (self.top, min(3, self.moves_left // 3), "win_merge" in acts, "chain_top" in acts, min(3, len(moves) // 2))

    def step(self, mv: dict) -> float:
        i, j, lv = mv["i"], mv["j"], mv["lv"]
        nlv = lv + 1
        self.board[i] = 0
        self.board[j] = nlv
        if nlv > self.top:
            self.top = nlv
        self.moves_left -= 1
        if nlv < self.target:
            emp = [k for k, v in enumerate(self.board) if v == 0]
            if emp:
                self.board[self.rng.choice(emp)] = 1
        r = 0.5 * nlv
        if nlv >= self.target:
            r += 15.0
        elif mv["action"] == "chain_top":
            r += 3.0
        return r


class MergeUpQAgent:
    def __init__(self, alpha: float = 0.2, gamma: float = 0.9, seed: int = 42):
        self.alpha, self.gamma = alpha, gamma
        self.rng = random.Random(seed)
        self.q: dict[tuple, dict[str, float]] = {}

    def _row(self, s: tuple) -> dict[str, float]:
        if s not in self.q:
            self.q[s] = {a: 0.0 for a in MU_ACTIONS}
        return self.q[s]

    def pick(self, s: tuple, moves: list[dict], eps: float = 0.0) -> dict:
        if self.rng.random() < eps:
            return self.rng.choice(moves)
        row = self._row(s)
        best = max(sorted({m["action"] for m in moves}), key=lambda a: row[a])
        cands = [m for m in moves if m["action"] == best]
        return max(cands, key=lambda m: m["lv"])

    def train(self, spec: MergeUpSpec, episodes: int = 100) -> None:
        for ep in range(episodes):
            env = MergeUpEnv(spec, seed=40_000 + ep)
            eps = max(0.05, 0.4 * (1.0 - ep / max(1, episodes)))
            while env.moves_left > 0 and not env.won():
                moves = env.valid_moves()
                if not moves:
                    break
                s = env.state_key(moves)
                mv = self.pick(s, moves, eps=eps)
                r = env.step(mv)
                nxt = env.valid_moves() if (env.moves_left > 0 and not env.won()) else []
                mx = max(self._row(env.state_key(nxt)).values()) if nxt else 0.0
                row = self._row(s)
                row[mv["action"]] += self.alpha * (r + self.gamma * mx - row[mv["action"]])


def simulate_merge_up(spec: MergeUpSpec, episodes: int = 100, train_episodes: int = 100) -> dict:
    episodes = max(20, min(500, int(episodes)))
    agent = MergeUpQAgent()
    agent.train(spec, episodes=train_episodes)
    res = []
    for pol in ("random", "greedy", "qlearning"):
        wins = nms = tot_m = tot_top = 0
        rng = random.Random(400)
        for ep in range(episodes):
            env = MergeUpEnv(spec, seed=400 + ep)
            init_m = env.moves_left
            while env.moves_left > 0 and not env.won():
                moves = env.valid_moves()
                if not moves:
                    break
                if pol == "random":
                    mv = rng.choice(moves)
                elif pol == "greedy":
                    mv = max(moves, key=lambda m: m["lv"])
                else:
                    mv = agent.pick(env.state_key(moves), moves, eps=0.0)
                env.step(mv)
            if env.won():
                wins += 1
            elif env.near_miss():
                nms += 1
            tot_m += init_m - env.moves_left
            tot_top += env.top
        res.append({
            "policy": pol, "episodes": episodes,
            "win_rate_pct": round(100.0 * wins / episodes, 1),
            "near_miss_rate_pct": round(100.0 * nms / episodes, 1),
            "avg_moves": round(tot_m / episodes, 2),
            "avg_score": round(tot_top / episodes, 2),
        })
    qw, qnm = res[2]["win_rate_pct"], res[2]["near_miss_rate_pct"]
    if qw >= 88.0:
        verdict = "Too Easy — raise target tier or trim slack for stronger merge tension."
    elif qw <= 25.0:
        verdict = "Too Hard — add slack moves or more starting items to reach target tier."
    elif qnm >= 15.0:
        verdict = "Optimal Playable Balance — strong merge flow with high 1-tier-away near-miss rate."
    else:
        verdict = "Balanced — healthy progression curve for Merge Up playable ads."
    return {
        "spec": {"cols": spec.cols, "rows": spec.rows, "items": spec.items, "target": spec.target, "slack": spec.slack},
        "policies": res, "verdict": verdict, "learned_states": len(agent.q),
    }


# What the web UI may ask for: spec class, simulator, default episode count, and (min, max, default) per field.
REQUESTS = {
    "match3": (LevelSpec, simulate_level, 120, {"size": (5, 6, 5), "kinds": (3, 5, 4), "moves": (5, 20, 10), "goal": (90, 600, 300),
                                                "ice": (0, 12, 4), "crates": (0, 8, 0)}),
    "block_blast": (BlockBlastSpec, simulate_block_blast, 100, {"size": (6, 8, 7), "goal_lines": (2, 6, 4), "prefill": (0.05, 0.4, 0.28),
                                                                "slack": (1, 8, 3)}),
    "bottle_sort": (BottleSortSpec, simulate_bottle_sort, 100, {"colors": (2, 6, 4), "capacity": (3, 5, 4), "empty": (1, 3, 2),
                                                                "max_moves": (10, 50, 24), "pours": (0, 30, 0)}),
    "merge_up": (MergeUpSpec, simulate_merge_up, 100, {"cols": (3, 5, 4), "rows": (3, 5, 4), "items": (4, 16, 8), "target": (3, 7, 5),
                                                       "slack": (0, 10, 3)}),
}


def simulate_request(game: str, body: dict) -> dict:
    """Run one simulation from untrusted input: every field is converted to the default's type and clamped to its range."""
    spec_class, simulate, default_episodes, limits = REQUESTS[game]
    spec = spec_class(**{name: max(low, min(high, type(default)(body.get(name, default)))) for name, (low, high, default) in limits.items()})
    return simulate(spec, episodes=max(20, min(400, int(body.get("episodes", default_episodes)))))
