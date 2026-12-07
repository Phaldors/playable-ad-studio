"""Synthesises an original sound set for a Match-3 asset pack (no samples, no downloads): glass-bell effects with variants per event, and a 24 s music loop.
Everything is in C major so the game can pitch an effect up in whole tones as a combo grows (the engine applies playbackRate to pack sounds).
Usage: python scripts/make_match3_audio.py --out DIR [--pack PACK_ID]   (needs numpy and ffmpeg; with --pack the files are imported into that asset pack)
Loudness targets (peak dBFS): tap -10, snap -9, error -9, pop -7, coin -7, match -6, whoosh -6, cta -5, lose -5, combo -4, win -3, bomb -3; music about -22 dBFS RMS."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np

SR = 44100
RNG = np.random.default_rng(20261207)          # fixed seed: the same files on every run


def t_axis(dur: float) -> np.ndarray:
    return np.arange(int(SR * dur)) / SR


def bell(f: float, dur: float, vel: float = 1.0, bright: float = 1.0) -> np.ndarray:
    """FM glass bell: carrier f, modulator 3.5 f with a fast-decaying index, plus an inharmonic partial."""
    t = t_axis(dur)
    idx = 3.2 * bright * np.exp(-t / 0.09)
    y = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * 3.5 * f * t)) * np.exp(-t / (dur * 0.33))
    y += 0.25 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / (dur * 0.12))
    a = np.minimum(1, t / 0.002)
    return vel * y * a


def pluck(f: float, dur: float, vel: float = 1.0) -> np.ndarray:
    """Soft marimba-like pluck: fundamental, a quick 4th partial, short click."""
    t = t_axis(dur)
    y = np.sin(2 * np.pi * f * t) * np.exp(-t / (dur * 0.3)) + 0.35 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.03)
    return vel * y * np.minimum(1, t / 0.002)


def noise_band(dur: float, f0: float, f1: float, sweep_to: tuple | None = None) -> np.ndarray:
    """Band-limited noise via FFT; with sweep_to=(g0, g1) the band moves from (f0,f1) to (g0,g1) over the duration (block-wise)."""
    n = int(SR * dur)
    if not sweep_to:
        spec = np.fft.rfft(RNG.standard_normal(n))
        fr = np.fft.rfftfreq(n, 1 / SR)
        spec *= ((fr > f0) & (fr < f1)) * 1.0
        return np.fft.irfft(spec, n)
    out = np.zeros(n)
    blocks = 24
    bs = n // blocks
    for i in range(blocks):
        k = i / (blocks - 1)
        lo, hi = f0 + (sweep_to[0] - f0) * k, f1 + (sweep_to[1] - f1) * k
        seg = noise_band(bs / SR, lo, hi)
        w = np.hanning(len(seg) + 2)[1:-1] if len(seg) > 2 else np.ones(len(seg))
        s0 = i * bs
        out[s0:s0 + len(seg)] += seg * w
    return out


def glide(f0: float, f1: float, dur: float) -> np.ndarray:
    t = t_axis(dur)
    f = f0 * (f1 / f0) ** (t / dur)
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def at(buf: np.ndarray, x: np.ndarray, start: float) -> None:
    i = int(start * SR)
    j = min(len(buf), i + len(x))
    if i < len(buf):
        buf[i:j] += x[:j - i]


def reverb(x: np.ndarray, wet: float = 0.25, rt: float = 0.9) -> np.ndarray:
    n = int(SR * rt)
    t = np.arange(n) / SR
    ir = RNG.standard_normal(n) * np.exp(-t * 5.2)
    ir[0] = 0
    ir /= np.abs(ir).sum() ** 0.5 * 4
    m = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)
    out = np.zeros(m)
    out[:len(x)] += x * (1 - wet * 0.5)
    out += y * wet * 3.2
    return out


def finish(x: np.ndarray, peak_db: float, fade_in_ms: float = 1.0, fade_out_ms: float = 12.0, trim_db: float = -60) -> np.ndarray:
    """Trims the silent tail, fades the edges (no clicks), normalises the peak."""
    env = np.abs(x)
    thr = env.max() * 10 ** (trim_db / 20)
    last = np.nonzero(env > thr)[0]
    x = x[:last[-1] + 1] if len(last) else x
    fi, fo = int(SR * fade_in_ms / 1000), int(SR * fade_out_ms / 1000)
    x = x.copy()
    x[:fi] *= np.linspace(0, 1, fi)
    x[-fo:] *= np.linspace(1, 0, fo)
    return x / np.abs(x).max() * 10 ** (peak_db / 20)


C5, D5, E5, G5, A5, C6, D6, E6, G6, C7 = 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.66, 1318.51, 1567.98, 2093.0


def sfx() -> dict[str, list[np.ndarray]]:
    out: dict[str, list[np.ndarray]] = {}

    def add(ev: str, x: np.ndarray, peak: float, **kw) -> None:
        out.setdefault(ev, []).append(finish(x, peak, **kw))

    for f in (A5, G5):                                              # tap: a soft wooden tick
        b = np.zeros(int(SR * 0.12))
        at(b, pluck(f, 0.1, 1), 0)
        at(b, noise_band(0.012, 2500, 7000) * 0.35, 0)
        add("tap", b, -10)
    for f0, f1 in ((430, 860), (400, 800)):                         # snap: the gem slides, a glassy ping lands
        b = np.zeros(int(SR * 0.22))
        at(b, glide(f0, f1, 0.09) * np.hanning(int(SR * 0.09) * 2)[:int(SR * 0.09)] * 0.5, 0)
        at(b, bell(f1 * 1.5, 0.16, 0.5), 0.07)
        add("snap", b, -9)
    b = np.zeros(int(SR * 0.5))                                     # error: two soft low notes, never harsh
    at(b, pluck(196, 0.3, 1), 0)
    at(b, pluck(165, 0.34, 0.9), 0.13)
    add("error", reverb(b, 0.12, 0.4), -9)
    for f in (G5, A5, C6):                                          # pop: one glass ping and a breath of sparkle
        b = np.zeros(int(SR * 0.5))
        at(b, bell(f, 0.42, 1.0), 0)
        at(b, noise_band(0.06, 4000, 10000) * np.linspace(1, 0, int(SR * 0.06)) * 0.18, 0)
        add("pop", reverb(b, 0.2, 0.5), -7)
    for r in (C5, D5, E5):                                          # match: rising triad of bells
        b = np.zeros(int(SR * 0.8))
        for k, m in enumerate((1, 1.25, 1.5)):
            at(b, bell(r * m, 0.5, 1 - k * 0.1), k * 0.055)
        add("match", reverb(b, 0.22, 0.6), -6)
    for r in (E5, G5, A5):                                          # combo: full chord, octave ping and a shimmer
        b = np.zeros(int(SR * 1.0))
        for m in (1, 1.25, 1.5, 2):
            at(b, bell(r * m, 0.7, 0.8), 0)
        at(b, bell(r * 4, 0.5, 0.5), 0.05)
        at(b, noise_band(0.5, 3000, 9000, sweep_to=(6000, 14000)) * np.hanning(int(SR * 0.5)) * 0.1, 0)
        add("combo", reverb(b, 0.28, 0.8), -4)
    b = np.zeros(int(SR * 0.9))                                     # whoosh: rocket sweep and a sparkle trail
    sw = noise_band(0.55, 300, 900, sweep_to=(2500, 7000))
    at(b, sw * np.hanning(len(sw)) * 0.9, 0)
    for k in range(7):
        at(b, bell(RNG.choice([C6, E6, G6, C7]), 0.25, 0.25), 0.05 + k * 0.06)
    add("whoosh", reverb(b, 0.2, 0.6), -6)
    b = np.zeros(int(SR * 1.4))                                     # bomb: thump, crack, rumble
    th = glide(150, 38, 0.5) * np.exp(-t_axis(0.5) / 0.16)
    at(b, th * 1.0, 0)
    at(b, noise_band(0.7, 60, 1400) * np.exp(-t_axis(0.7) / 0.18) * 0.9, 0)
    at(b, noise_band(0.05, 2000, 9000) * np.linspace(1, 0, int(SR * 0.05)) * 0.6, 0)
    add("bomb", reverb(b, 0.3, 1.0), -3, fade_out_ms=40)
    b = np.zeros(int(SR * 3.0))                                     # win: harp run and a held chord
    for k, f in enumerate((C5, E5, G5, C6, E6)):
        at(b, bell(f, 0.9, 0.9, 0.7), k * 0.09)
    for m in (1, 1.25, 1.5, 2):
        at(b, bell(C5 * m, 1.8, 0.7, 0.6), 0.5)
    at(b, bell(G6, 1.4, 0.4), 0.6)
    add("win", reverb(b, 0.32, 1.2), -3, fade_out_ms=120)
    b = np.zeros(int(SR * 2.4))                                     # lose: gentle falling bells
    for k, f in enumerate((G5 * 0.5, E5 * 0.5, C5 * 0.5, A5 * 0.25)):
        at(b, bell(f, 0.9, 0.8, 0.5), k * 0.24)
    add("lose", reverb(b, 0.3, 1.0), -5, fade_out_ms=120)
    b = np.zeros(int(SR * 1.6))                                     # cta: sparkling ascent
    for k, f in enumerate((E6, G6, C7)):
        at(b, bell(f, 0.9, 0.7), k * 0.1)
    at(b, noise_band(0.7, 5000, 12000) * np.hanning(int(SR * 0.7)) * 0.08, 0.05)
    add("cta", reverb(b, 0.3, 0.9), -5, fade_out_ms=80)
    for a, c in ((988, 1319), (1175, 1568)):                        # coin: two pings
        b = np.zeros(int(SR * 0.6))
        at(b, bell(a, 0.2, 0.8), 0)
        at(b, bell(c, 0.42, 1.0), 0.07)
        add("coin", reverb(b, 0.18, 0.5), -7)
    return out


def music(bpm: int = 120, bars: int = 12) -> np.ndarray:
    """A 24 s loop: soft pad, pentatonic celesta arpeggio, round bass, light shaker; C - Am - F - G. The reverb tail is wrapped onto the start so the loop is seamless."""
    beat = 60 / bpm
    total = bars * 4 * beat
    n = int(SR * total)
    buf = np.zeros(n + SR * 2)
    chords = {"C": (261.63, 329.63, 392.0), "Am": (220.0, 261.63, 329.63), "F": (174.61, 261.63, 349.23), "G": (196.0, 246.94, 392.0)}
    prog = ["C", "Am", "F", "G"] * (bars // 4)
    penta = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
    for bar, name in enumerate(prog):
        t0 = bar * 4 * beat
        notes = chords[name]
        for f in notes:                                             # pad: two detuned sines, slow swell
            tt = t_axis(4 * beat + 0.5)
            env = np.minimum(1, tt / 0.6) * np.minimum(1, (4 * beat + 0.5 - tt) / 0.5)
            y = (np.sin(2 * np.pi * f * tt) + np.sin(2 * np.pi * f * 1.004 * tt)) * 0.5 * env * 0.11
            at(buf, y, t0)
        at(buf, pluck(notes[0] / 2, 1.2 * beat, 0.5), t0)           # bass on beats 1 and 3
        at(buf, pluck(notes[0] / 2, 1.0 * beat, 0.38), t0 + 2 * beat)
        for k in range(8):                                          # arpeggio: eighth notes through the chord tones, one octave up, then up the pentatonic
            f = notes[k % 3] * (4 if k % 2 == 0 else 2)
            if bar % 2 == 1 and k in (3, 7):
                f = penta[(bar + k) % len(penta)]
            at(buf, bell(f, 0.9, 0.2 + 0.05 * (k % 3), 0.5), t0 + k * beat / 2)
        for k in range(8):                                          # shaker on the off-beats
            if k % 2 == 1:
                at(buf, noise_band(0.04, 6000, 12000) * np.linspace(1, 0, int(SR * 0.04)) * 0.05, t0 + k * beat / 2)
    buf = reverb(buf, 0.22, 1.4)
    head, tail = buf[:n], buf[n:]
    head[:len(tail)] += tail[:n]                                    # wrap the tail onto the start
    x = head
    x = x - x.mean()
    rms = np.sqrt((x ** 2).mean())
    x = x / rms * 10 ** (-22 / 20)
    pk = np.abs(x).max()
    if pk > 10 ** (-3 / 20):
        x = x / pk * 10 ** (-3 / 20)
    fi = int(SR * 0.015)
    x[:fi] *= np.linspace(0, 1, fi)
    x[-fi:] *= np.linspace(1, 0, fi)
    return x


def to_mp3(x: np.ndarray, kbps: int) -> bytes:
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-", "-codec:a", "libmp3lame", "-b:a", f"{kbps}k", "-f", "mp3", "-"],
                       input=pcm, capture_output=True, check=True)
    return r.stdout


def import_audio(pack: str, files: list) -> None:
    """Replaces every sound of the pack with these files (ev, path, ...), so a re-run never leaves duplicates."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from studio import assets
    for a in [x for x in assets.get_pack(pack)["assets"] if x.get("kind") == "audio"]:
        assets.delete_asset(pack, a["id"])
    for f in files:
        assets.add_audio(pack, f[1].read_bytes(), f[0], label=f"{f[1].stem} (synth)")
    print("imported", len(files), "sounds into", pack)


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
