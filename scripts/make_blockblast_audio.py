"""Synthesises an original sound set for a Block Blast asset pack: warm marimba and wooden thocks (different from the glass bells of the Match-3 set), all in G major so combo steps stay in key.
Usage: python scripts/make_blockblast_audio.py --out DIR [--pack PACK_ID]   (needs numpy and ffmpeg)
The game plays: tap, snap (a piece lands), error, match (one line), combo (several lines, pitched up per step), plus win/lose/cta from the shared ending."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_match3_audio import import_audio, SR, at, bell, finish, glide, noise_band, pluck, reverb, t_axis, to_mp3  # noqa: E402

G4, B4, D5, E5, G5, A5, B5, D6, E6, G6, B6 = 392.0, 493.88, 587.33, 659.25, 783.99, 880.0, 987.77, 1174.66, 1318.51, 1567.98, 1975.5


def marimba(f: float, dur: float, vel: float = 1.0) -> np.ndarray:
    t = t_axis(dur)
    y = np.sin(2 * np.pi * f * t) * np.exp(-t / (dur * 0.28)) + 0.4 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.05) + 0.15 * np.sin(2 * np.pi * 10 * f * t) * np.exp(-t / 0.012)
    return vel * y * np.minimum(1, t / 0.0015)


def thock(f0: float, dur: float = 0.18) -> np.ndarray:
    """Wooden thock: a quick pitch drop plus a short filtered click."""
    n = int(SR * dur)
    y = glide(f0, f0 * 0.5, dur) * np.exp(-t_axis(dur) / 0.045)
    c = noise_band(0.02, 1200, 5000) * np.linspace(1, 0, int(SR * 0.02)) * 0.5
    y[:len(c)] += c
    return y[:n]


def sfx() -> dict[str, list[np.ndarray]]:
    out: dict[str, list[np.ndarray]] = {}

    def add(ev: str, x: np.ndarray, peak: float, **kw) -> None:
        y = finish(x, peak, **kw)
        out.setdefault(ev, []).append(np.pad(y, (0, max(0, int(SR * 0.2) - len(y)))))      # an MP3 under ~0.15 s is not recognised by every decoder: pad with silence

    for f in (G5, D6):                                              # tap
        b = np.zeros(int(SR * 0.12))
        at(b, marimba(f, 0.1, 0.8), 0)
        add("tap", b, -10)
    for f, g in ((200, D6), (185, B5), (215, G5)):                  # snap: a block lands with a thock and a small ping
        b = np.zeros(int(SR * 0.3))
        at(b, thock(f), 0)
        at(b, marimba(g, 0.2, 0.35), 0.015)
        add("snap", reverb(b, 0.1, 0.3), -8)
    b = np.zeros(int(SR * 0.5))                                     # error: two low wooden knocks
    at(b, thock(150, 0.2), 0)
    at(b, thock(125, 0.24), 0.14)
    add("error", reverb(b, 0.1, 0.3), -9)
    for r in (G5, A5, B5):                                          # match: quick marimba run up a major triad
        b = np.zeros(int(SR * 0.7))
        for k, m in enumerate((1, 1.25, 1.5, 2)):
            at(b, marimba(r * m, 0.4, 1 - k * 0.08), k * 0.06)
        at(b, noise_band(0.08, 4000, 11000) * np.linspace(1, 0, int(SR * 0.08)) * 0.1, 0.1)
        add("match", reverb(b, 0.18, 0.5), -6)
    for r in (D5, E5, G5):                                          # combo: wide chord with an upward sweep and a high ping
        b = np.zeros(int(SR * 1.1))
        for m in (1, 1.25, 1.5, 2, 3):
            at(b, marimba(r * m, 0.8, 0.7), 0)
        sw = noise_band(0.4, 400, 1200, sweep_to=(3000, 8000))
        at(b, sw * np.hanning(len(sw)) * 0.5, 0)
        at(b, bell(r * 6, 0.6, 0.35), 0.05)
        add("combo", reverb(b, 0.24, 0.7), -4)
    for r in (G5, B5, D6):                                          # pop
        b = np.zeros(int(SR * 0.4))
        at(b, marimba(r, 0.3, 1), 0)
        add("pop", reverb(b, 0.15, 0.4), -7)
    for a, c in ((B5, D6), (D6, G6)):                               # coin
        b = np.zeros(int(SR * 0.5))
        at(b, marimba(a, 0.15, 0.8), 0)
        at(b, marimba(c, 0.32, 1.0), 0.07)
        add("coin", reverb(b, 0.15, 0.4), -7)
    b = np.zeros(int(SR * 0.9))                                     # whoosh
    sw = noise_band(0.5, 300, 900, sweep_to=(2500, 7000))
    at(b, sw * np.hanning(len(sw)) * 0.9, 0)
    add("whoosh", reverb(b, 0.15, 0.5), -6)
    b = np.zeros(int(SR * 1.2))                                     # bomb
    at(b, thock(110, 0.6) * 1.0, 0)
    at(b, noise_band(0.6, 60, 1400) * np.exp(-t_axis(0.6) / 0.16) * 0.9, 0)
    add("bomb", reverb(b, 0.25, 0.8), -3, fade_out_ms=40)
    b = np.zeros(int(SR * 3.0))                                     # win: marimba run and a held chord
    for k, f in enumerate((G5, B5, D6, G6, B6)):
        at(b, marimba(f, 0.8, 0.9), k * 0.09)
    for m in (1, 1.25, 1.5, 2):
        at(b, bell(G5 * m, 1.6, 0.55, 0.6), 0.5)
    add("win", reverb(b, 0.3, 1.2), -3, fade_out_ms=120)
    b = np.zeros(int(SR * 2.2))                                     # lose: gentle falling marimba
    for k, f in enumerate((D6, B5, G5, E5 * 0.5)):
        at(b, marimba(f, 0.8, 0.8), k * 0.26)
    add("lose", reverb(b, 0.28, 1.0), -5, fade_out_ms=120)
    b = np.zeros(int(SR * 1.5))                                     # cta: bright ascent
    for k, f in enumerate((D6, G6, B6)):
        at(b, marimba(f, 0.7, 0.8), k * 0.1)
    at(b, bell(G6 * 2, 0.8, 0.4), 0.3)
    add("cta", reverb(b, 0.28, 0.9), -5, fade_out_ms=80)
    return out


def music(bpm: int = 112, bars: int = 12) -> np.ndarray:
    """24+ s loop: marimba arpeggio, soft pad, round bass, woodblock ticks; G - Em - C - D. The reverb tail is wrapped onto the start."""
    beat = 60 / bpm
    n = int(SR * bars * 4 * beat)
    buf = np.zeros(n + SR * 2)
    chords = {"G": (196.0, 246.94, 293.66), "Em": (164.81, 246.94, 329.63), "C": (261.63, 329.63, 392.0), "D": (146.83, 220.0, 293.66)}
    for bar, name in enumerate(["G", "Em", "C", "D"] * (bars // 4)):
        t0 = bar * 4 * beat
        notes = chords[name]
        for f in notes:
            tt = t_axis(4 * beat + 0.5)
            env = np.minimum(1, tt / 0.5) * np.minimum(1, (4 * beat + 0.5 - tt) / 0.5)
            at(buf, (np.sin(2 * np.pi * f * tt) + np.sin(2 * np.pi * f * 1.003 * tt)) * 0.5 * env * 0.09, t0)
        at(buf, pluck(notes[0] / 2, 1.1 * beat, 0.55), t0)
        at(buf, pluck(notes[0] / 2, 0.8 * beat, 0.4), t0 + 2.5 * beat)
        for k in range(8):
            f = notes[(k * 2 + bar) % 3] * (4 if k % 4 != 3 else 2)
            at(buf, marimba(f, 0.45, 0.24 + 0.05 * (k % 2)), t0 + k * beat / 2)
        for k in (1, 3):
            at(buf, thock(900, 0.05) * 0.07, t0 + k * beat)
    buf = reverb(buf, 0.2, 1.2)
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
    ap.add_argument("--out", required=True)
    ap.add_argument("--pack")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for ev, variants in sfx().items():
        for i, x in enumerate(variants):
            p = out / f"{ev}_{i + 1}.mp3"
            p.write_bytes(to_mp3(x, 64))
            files.append((ev, p, f"{len(x) / SR:.2f}s"))
    m = music()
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
