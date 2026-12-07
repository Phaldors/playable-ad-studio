"""Synthesises original sound sets for two flagship packs (no samples, no downloads): `bottlesort` (glass clinks, liquid bubbles, calm celesta) and `mergeup` (warm ukulele plucks, soft pops, cosy loop).
Usage: python scripts/make_game_audio.py GAME --out DIR [--pack PACK_ID]   (needs numpy and ffmpeg). Same events and loudness targets as scripts/make_match3_audio.py."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_match3_audio import import_audio, RNG, SR, at, bell, finish, glide, noise_band, pluck, reverb, t_axis, to_mp3  # noqa: E402

D5, E5, G5, A5, B5, D6, E6, G6, A6, B6 = 587.33, 659.25, 783.99, 880.0, 987.77, 1174.66, 1318.51, 1567.98, 1760.0, 1975.5
C5, F5 = 523.25, 698.46


def pad(y: np.ndarray, sec: float = 0.2) -> np.ndarray:
    return np.pad(y, (0, max(0, int(SR * sec) - len(y))))            # MP3 under ~0.15 s is not recognised by every decoder


def bubble(f: float, dur: float = 0.09) -> np.ndarray:
    t = t_axis(dur)
    fr = f * (1 + 1.4 * t / dur)                                      # a bubble's pitch rises as it closes
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / (dur * 0.35)) * np.minimum(1, t / 0.004)


def make_sfx(game: str) -> dict[str, list[np.ndarray]]:
    out: dict[str, list[np.ndarray]] = {}
    glass = game == "bottlesort"

    def add(ev: str, x: np.ndarray, peak: float, **kw) -> None:
        out.setdefault(ev, []).append(pad(finish(x, peak, **kw)))

    tone = (lambda f, d, v=1.0: bell(f, d, v, 0.8)) if glass else (lambda f, d, v=1.0: pluck(f, d, v))
    for f in (G5, B5) if glass else (D5, A5):                         # tap
        b = np.zeros(int(SR * 0.15))
        at(b, tone(f * (2 if glass else 1), 0.12, 0.8), 0)
        add("tap", b, -10)
    for f in (A5, D6, G5):                                            # snap
        b = np.zeros(int(SR * 0.3))
        at(b, bell(f * 2, 0.2, 0.7, 0.6) if glass else pluck(f, 0.22, 0.9), 0)
        at(b, noise_band(0.012, 2000, 7000) * 0.3, 0)
        add("snap", reverb(b, 0.12, 0.35), -9)
    b = np.zeros(int(SR * 0.5))                                       # error
    at(b, pluck(196, 0.3, 1), 0)
    at(b, pluck(165, 0.34, 0.9), 0.13)
    add("error", reverb(b, 0.1, 0.35), -9)
    for k in range(3):                                                # pour: gurgle of bubbles over a falling water hiss
        b = np.zeros(int(SR * 0.9))
        sw = noise_band(0.7, 1500, 4000, sweep_to=(600, 2000))
        at(b, sw * np.hanning(len(sw)) * 0.35, 0)
        for j in range(14):
            at(b, bubble(RNG.uniform(500, 1500), RNG.uniform(0.05, 0.1)) * RNG.uniform(0.25, 0.6), 0.04 + j * 0.045 + k * 0.004)
        add("pour", reverb(b, 0.14, 0.4), -7)
    for r in (C5, D5, E5):                                            # match: a tube is complete, rising chime
        b = np.zeros(int(SR * 0.9))
        for j, m in enumerate((1, 1.25, 1.5, 2)):
            at(b, bell(r * m * 2, 0.55, 1 - j * 0.1, 0.9) if glass else pluck(r * m * 2, 0.5, 1 - j * 0.1), j * 0.07)
        add("match", reverb(b, 0.24, 0.7), -6)
    for r in (E5, G5, A5):                                            # combo
        b = np.zeros(int(SR * 1.1))
        for m in (1, 1.25, 1.5, 2, 3):
            at(b, bell(r * m, 0.8, 0.65, 0.8), 0)
        sw = noise_band(0.4, 400, 1200, sweep_to=(3000, 8000))
        at(b, sw * np.hanning(len(sw)) * 0.3, 0)
        add("combo", reverb(b, 0.26, 0.8), -4)
    for r in (G5, B5, D6):                                            # pop
        b = np.zeros(int(SR * 0.4))
        at(b, bubble(r * 0.9, 0.12) * 0.9 if glass else pluck(r, 0.3, 1), 0)
        at(b, bell(r * 2, 0.3, 0.4), 0.02)
        add("pop", reverb(b, 0.15, 0.4), -7)
    for a, c in ((B5, D6), (D6, G6)):                                 # coin
        b = np.zeros(int(SR * 0.5))
        at(b, bell(a, 0.15, 0.8), 0)
        at(b, bell(c, 0.32, 1.0), 0.07)
        add("coin", reverb(b, 0.15, 0.4), -7)
    b = np.zeros(int(SR * 0.9))                                       # whoosh
    sw = noise_band(0.5, 300, 900, sweep_to=(2500, 7000))
    at(b, sw * np.hanning(len(sw)) * 0.9, 0)
    add("whoosh", reverb(b, 0.15, 0.5), -6)
    b = np.zeros(int(SR * 1.2))                                       # bomb
    at(b, glide(130, 40, 0.5) * np.exp(-t_axis(0.5) / 0.16), 0)
    at(b, noise_band(0.6, 60, 1400) * np.exp(-t_axis(0.6) / 0.16) * 0.9, 0)
    add("bomb", reverb(b, 0.25, 0.8), -3, fade_out_ms=40)
    b = np.zeros(int(SR * 3.0))                                       # win
    for k, f in enumerate((G5, B5, D6, G6, B6)):
        at(b, bell(f, 0.9, 0.85, 0.7), k * 0.09)
    for m in (1, 1.25, 1.5, 2):
        at(b, bell(G5 * m, 1.7, 0.55, 0.6), 0.5)
    add("win", reverb(b, 0.3, 1.2), -3, fade_out_ms=120)
    b = np.zeros(int(SR * 2.2))                                       # lose
    for k, f in enumerate((D6, B5, G5, E5 * 0.5)):
        at(b, bell(f, 0.8, 0.75, 0.5) if glass else pluck(f, 0.8, 0.9), k * 0.26)
    add("lose", reverb(b, 0.28, 1.0), -5, fade_out_ms=120)
    b = np.zeros(int(SR * 1.5))                                       # cta
    for k, f in enumerate((D6, G6, B6)):
        at(b, bell(f, 0.7, 0.8), k * 0.1)
    add("cta", reverb(b, 0.28, 0.9), -5, fade_out_ms=80)
    return out


def make_music(game: str, bpm: int, bars: int = 12) -> np.ndarray:
    beat = 60 / bpm
    n = int(SR * bars * 4 * beat)
    buf = np.zeros(n + SR * 2)
    glass = game == "bottlesort"
    chords = {"D": (146.83, 220.0, 293.66), "Bm": (123.47, 185.0, 293.66), "G": (196.0, 246.94, 293.66), "A": (110.0, 220.0, 277.18)}
    for bar, name in enumerate(["D", "Bm", "G", "A"] * (bars // 4)):
        t0 = bar * 4 * beat
        notes = chords[name]
        for f in notes:
            tt = t_axis(4 * beat + 0.5)
            env = np.minimum(1, tt / 0.7) * np.minimum(1, (4 * beat + 0.5 - tt) / 0.6)
            at(buf, (np.sin(2 * np.pi * f * tt) + np.sin(2 * np.pi * f * 1.004 * tt)) * 0.5 * env * 0.1, t0)
        at(buf, pluck(notes[0], 1.2 * beat, 0.55), t0)
        at(buf, pluck(notes[0], 0.9 * beat, 0.4), t0 + 2 * beat)
        for k in range(8 if glass else 4):                            # glass: celesta eighths; mergeup: ukulele strum on the beat
            f = notes[(k + bar) % 3] * (4 if glass else 2)
            at(buf, bell(f, 0.9, 0.2, 0.5) if glass else pluck(f, 0.5, 0.26), t0 + k * (beat / 2 if glass else beat))
        if not glass:
            for k in (1, 3):
                at(buf, noise_band(0.05, 3000, 9000) * np.linspace(1, 0, int(SR * 0.05)) * 0.06, t0 + k * beat)
    buf = reverb(buf, 0.22, 1.3)
    head, tail = buf[:n], buf[n:]
    head[:len(tail)] += tail[:n]
    x = head - head.mean()
    x = x / np.sqrt((x ** 2).mean()) * 10 ** (-22 / 20)
    pk = np.abs(x).max()
    if pk > 10 ** (-3 / 20):
        x = x / pk * 10 ** (-3 / 20)
    fi = int(SR * 0.015)
    x[:fi] *= np.linspace(0, 1, fi)
    x[-fi:] *= np.linspace(1, 0, fi)
    return x


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("game", choices=["bottlesort", "mergeup"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--pack")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for ev, variants in make_sfx(a.game).items():
        for i, x in enumerate(variants):
            p = out / f"{ev}_{i + 1}.mp3"
            p.write_bytes(to_mp3(x, 64))
            files.append((ev, p, f"{len(x) / SR:.2f}s"))
    m = make_music(a.game, 100 if a.game == "bottlesort" else 108)
    mp = out / "music_1.mp3"
    mp.write_bytes(to_mp3(m, 56))
    files.append(("music", mp, f"{len(m) / SR:.1f}s"))
    for ev, p, d in files:
        print(f"{ev:8s} {p.name:14s} {p.stat().st_size / 1024:6.1f} KB  {d}")
    if a.pack:
        import_audio(a.pack, files)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
