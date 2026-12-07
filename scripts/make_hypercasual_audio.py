"""Synthesises an original hyper-casual sound set (no samples, no downloads): round, soft marimba/bubble tones, short tails, a calm 24 s music loop.
It reuses the Match-3 generator's events and mixing, but swaps the glass-bell voice for a mellow one and softens reverb, level and tempo, so the set is easy on the ears.
Usage: python scripts/make_hypercasual_audio.py --out DIR [--pack PACK_ID ...]   (needs numpy and ffmpeg; each --pack gets the same files, replacing its sounds)"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_match3_audio as m   # noqa: E402

SOFT = 10 ** (-2.5 / 20)        # every effect about 2.5 dB lower than the glass set


def soft_bell(f: float, dur: float, vel: float = 1.0, bright: float = 1.0) -> np.ndarray:
    """Mellow marimba/bubble voice: sine plus a faint octave, rounded attack, no inharmonic shimmer."""
    t = m.t_axis(dur)
    y = np.sin(2 * np.pi * f * t) * np.exp(-t / (dur * 0.26)) + 0.16 * bright * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / (dur * 0.09))
    return vel * y * np.minimum(1, t / 0.005)


_reverb = m.reverb
_to_mp3 = m.to_mp3
m.to_mp3 = lambda x, kbps: _to_mp3(np.concatenate([x, np.zeros(2304)]), kbps)   # a very short clip of exactly N*441 samples can encode to an mp3 ffmpeg cannot read; 2 frames of silence avoid it
m.bell = soft_bell
m.reverb = lambda x, wet=0.25, rt=0.9: _reverb(x, wet * 0.55, min(rt, 0.7))


def pour_variants() -> list[np.ndarray]:
    """Liquid pour: a soft water hiss under a few rising bubble blips (Magic Sort)."""
    out = []
    for f0 in (320, 380, 440):
        b = np.zeros(int(m.SR * 0.55))
        hiss = m.noise_band(0.45, 500, 2200)
        m.at(b, hiss * np.hanning(len(hiss)) * 0.22, 0)
        for k in range(4):
            g = m.glide(f0 * (1 + 0.18 * k), f0 * (1 + 0.18 * k) * 1.5, 0.07)
            m.at(b, g * np.hanning(len(g)) * 0.5, 0.05 + k * 0.095)
        out.append(m.finish(b, -8) * SOFT)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--pack", action="append", default=[])
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for ev, variants in m.sfx().items():
        for i, x in enumerate(variants):
            p = out / f"{ev}_{i + 1}.mp3"
            p.write_bytes(m.to_mp3(x * SOFT, 64))
            files.append((ev, p, f"{len(x) / m.SR:.2f}s"))
    for i, x in enumerate(pour_variants()):
        p = out / f"pour_{i + 1}.mp3"
        p.write_bytes(m.to_mp3(x, 64))
        files.append(("pour", p, f"{len(x) / m.SR:.2f}s"))
    mus = m.music(bpm=96, bars=8)
    mp = out / "music_1.mp3"
    mp.write_bytes(m.to_mp3(mus * 0.8, 56))
    files.append(("music", mp, f"{len(mus) / m.SR:.1f}s"))
    import subprocess
    for _, p, _d in files:   # every file must decode
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(p), "-f", "null", "-"], check=True)
    for ev, p, d in files:
        print(f"{ev:8s} {p.name:14s} {p.stat().st_size / 1024:6.1f} KB  {d}")
    for pid in a.pack:
        m.import_audio(pid, files)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
