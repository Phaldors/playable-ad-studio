"""Objective checks for the sounds of an asset pack folder (mp3 files): peak, RMS, clipping, DC offset, edge level, dominant pitch and, for music, the loop seam.
These numbers cannot say whether a sound is pleasant; they catch clipping, clicks, silence, wrong loudness and a loop that jumps. Listen to the files too.
Usage: python scripts/audit_audio.py DIR   (needs numpy and ffmpeg)"""
import subprocess
import sys
from pathlib import Path

import numpy as np

SR = 44100
LIMITS = {"tap": -10, "snap": -9, "error": -9, "pop": -7, "coin": -7, "match": -6, "whoosh": -6, "cta": -5, "lose": -5, "combo": -4, "win": -3, "bomb": -3}


def load(p: Path) -> np.ndarray:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(p), "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype="<f4").astype(float)


def db(x: float) -> float:
    return 20 * np.log10(max(x, 1e-9))


def dominant(x: np.ndarray) -> float:
    seg = x[: min(len(x), SR)] * np.hanning(min(len(x), SR))
    sp = np.abs(np.fft.rfft(seg, SR * 2))
    fr = np.fft.rfftfreq(SR * 2, 1 / SR)
    sp[fr < 80] = 0
    return float(fr[sp.argmax()])


def main(d: Path) -> int:
    bad = 0
    print(f"{'file':14s} {'dur':>6s} {'peak':>7s} {'rms':>7s} {'clip':>5s} {'dc':>7s} {'start':>7s} {'end':>7s} {'pitch':>7s}  verdict")
    for p in sorted(d.glob("*.mp3")):
        x = load(p)
        ev = p.stem.rsplit("_", 1)[0]
        pk, rms = db(np.abs(x).max()), db(np.sqrt((x ** 2).mean()))
        clip = int((np.abs(x) > 0.999).sum())
        dc = abs(x.mean())
        st, en = db(abs(x[:int(SR * 0.002)]).max()), db(abs(x[-int(SR * 0.002):]).max())
        why = []
        if clip:
            why.append("clips")
        if ev == "music":
            seam = abs(x[0] - x[-1])
            if not (-26 <= rms <= -18):
                why.append("rms out of -26..-18")
            if pk > -2:
                why.append("peak > -2")
            if seam > 0.02:
                why.append(f"loop seam {seam:.3f}")
        else:
            lim = LIMITS.get(ev)
            if lim is not None and abs(pk - lim) > 2.5:
                why.append(f"peak {pk:.1f} not within 2.5 dB of {lim}")
            if en > -50 and ev not in ("win", "lose"):
                why.append("ends abruptly")
        if dc > 0.01:
            why.append("dc offset")
        bad += bool(why)
        print(f"{p.name:14s} {len(x) / SR:6.2f} {pk:7.1f} {rms:7.1f} {clip:5d} {dc:7.4f} {st:7.1f} {en:7.1f} {dominant(x):7.0f}  {'ok' if not why else '; '.join(why)}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1])))
