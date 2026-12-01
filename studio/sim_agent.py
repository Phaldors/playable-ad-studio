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
        best_act = max({m["action"] for m in moves}, key=lambda a: qrow[a])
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
        best_act = max({m["action"] for m in moves}, key=lambda a: qrow[a])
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
