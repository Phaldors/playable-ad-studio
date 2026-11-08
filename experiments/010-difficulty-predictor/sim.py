"""Pure-Python replica of the Tube sort (bottle_sort) rules, puzzle generator and DFS solver from studio/modules/bottle_sort.js.
Purpose: generate thousands of puzzles without a browser. Faithfulness is verified against the real game page in tests/test_tube_sim.py.
Everything here must stay byte-for-byte equivalent to the JS: same PRNG (mulberry32), same shuffle, same retry loop, same solver order."""
from __future__ import annotations

import sys

sys.setrecursionlimit(50000)
MASK = 0xFFFFFFFF


def _imul(a: int, b: int) -> int:
    return (a * b) & MASK


class Rng:
    """mulberry32 exactly as in the game (state is advanced across attempts)."""

    def __init__(self, seed: int):
        self.s = seed & MASK

    def next(self) -> float:
        self.s = (self.s + 0x6D2B79F5) & MASK
        t = self.s
        t = _imul(t ^ (t >> 15), t | 1)
        t ^= (t + _imul(t ^ (t >> 7), t | 61)) & MASK
        return ((t ^ (t >> 14)) & MASK) / 4294967296


def top(t):
    return t[-1] if t else -1


def run(t):
    if not t:
        return 0
    c, n = t[-1], 0
    for x in reversed(t):
        if x != c:
            break
        n += 1
    return n


class Game:
    def __init__(self, colors: int, capacity: int, empty: int):
        self.N, self.CAP, self.EMPTY = colors, capacity, empty

    def can_pour(self, ts, i, j):
        return i != j and len(ts[i]) > 0 and len(ts[j]) < self.CAP and (len(ts[j]) == 0 or top(ts[j]) == top(ts[i]))

    def do_pour(self, ts, i, j):
        a = min(run(ts[i]), self.CAP - len(ts[j]))
        c = top(ts[i])
        for _ in range(a):
            ts[i].pop()
            ts[j].append(c)
        return a

    def complete(self, t):
        return len(t) == self.CAP and run(t) == self.CAP

    def solved(self, ts):
        n = 0
        for t in ts:
            if self.complete(t):
                n += 1
            elif t:
                return False
        return n == self.N

    @staticmethod
    def key(ts):
        return tuple(sorted(tuple(t) for t in ts))

    def moves(self, ts):
        out = []
        for i, ti in enumerate(ts):
            if not ti or self.complete(ti):
                continue
            uniform = run(ti) == len(ti)
            for j in range(len(ts)):
                if not self.can_pour(ts, i, j):
                    continue
                if uniform and len(ts[j]) == 0:
                    continue                                   # moving a single-colour tube into an empty tube is pointless
                out.append((i, j, 0 if ts[j] else 1))
        out.sort(key=lambda m: m[2])                           # stable: same colour first, then empty tube
        return out

    def solve(self, start, budget):
        """DFS with a visited set and a node budget (same order as the JS). Returns (path | None, nodes, exhausted)."""
        seen, path = set(), []
        nodes = 0

        def dfs(ts):
            nonlocal nodes
            if self.solved(ts):
                return True
            nodes += 1
            if nodes > budget:
                return False
            k = self.key(ts)
            if k in seen:
                return False
            seen.add(k)
            for i, j, _ in self.moves(ts):
                nx = [list(t) for t in ts]
                self.do_pour(nx, i, j)
                path.append((i, j))
                if dfs(nx):
                    return True
                path.pop()
            return False

        found = dfs([list(t) for t in start])
        return (list(path) if found else None), nodes, (not found and nodes <= budget)

    def generate(self, seed: int):
        """Same procedure as generate() in bottle_sort.js: shuffle, reject already-complete tubes, accept the first puzzle the solver solves within 40000 nodes."""
        rng = Rng(seed)
        best = None
        for _attempt in range(60):
            units = [i for i in range(self.N) for _ in range(self.CAP)]
            for i in range(len(units) - 1, 0, -1):
                j = int(rng.next() * (i + 1))
                units[i], units[j] = units[j], units[i]
            ts = [units[i * self.CAP:(i + 1) * self.CAP] for i in range(self.N)] + [[] for _ in range(self.EMPTY)]
            if any(self.complete(t) for t in ts):
                continue
            if best is None:
                best = ts
            path, _, _ = self.solve(ts, 40000)
            if path is not None:
                return ts
        return best


def optimal_moves(game: "Game", start, max_states: int = 2_000_000):
    """Shortest solution length (BFS over canonical states, the game's own move set incl. the 'pointless move' pruning). Returns (length | None, states_visited)."""
    from collections import deque
    start = [list(t) for t in start]
    k0 = game.key(start)
    if game.solved(start):
        return 0, 1
    seen = {k0}
    frontier = deque([(start, 0)])
    while frontier:
        ts, d = frontier.popleft()
        for i, j, _ in game.moves(ts):
            nx = [list(t) for t in ts]
            game.do_pour(nx, i, j)
            if game.solved(nx):
                return d + 1, len(seen)
            k = game.key(nx)
            if k in seen:
                continue
            seen.add(k)
            if len(seen) > max_states:
                return None, len(seen)
            frontier.append((nx, d + 1))
    return None, len(seen)


def random_win_rate(game: "Game", start, games: int = 200, cap: int = 60, seed: int = 1) -> float:
    """Monte-Carlo success rate of a random player: uniformly random legal moves (the game's pruned move set), at most `cap` moves per game."""
    import random
    rng = random.Random(seed)
    wins = 0
    for _ in range(games):
        ts = [list(t) for t in start]
        for _ in range(cap):
            if game.solved(ts):
                break
            ms = game.moves(ts)
            if not ms:
                break
            i, j, _ = rng.choice(ms)
            game.do_pour(ts, i, j)
        wins += game.solved(ts)
    return wins / games
