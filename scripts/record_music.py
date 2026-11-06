"""Record the game engine's generated background music to audio files (headless Chrome, WebAudio tapped into a MediaRecorder).
Usage: python scripts/record_music.py  -> demo/music/<name>.mp3 (24 s each)"""
import base64, copy, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from playwright.sync_api import sync_playwright
from studio.example import EXAMPLES
from studio.config import validate_config
from studio.render import render_html

TAP = """
(() => {
  const orig = AudioNode.prototype.connect;
  AudioNode.prototype.connect = function(dest, ...r) {
    try {
      if (typeof AudioDestinationNode !== 'undefined' && dest instanceof AudioDestinationNode) {
        const ctx = this.context;
        if (!ctx.__rec) { ctx.__rec = ctx.createMediaStreamDestination(); window.__recStream = ctx.__rec.stream; }
        orig.call(this, ctx.__rec);
      }
    } catch (e) {}
    return orig.call(this, dest, ...r);
  };
  window.__startRec = () => new Promise(res => { const mr = new MediaRecorder(window.__recStream); const ch = []; mr.ondataavailable = e => ch.push(e.data); mr.onstop = async () => { const b = new Blob(ch, {type: 'audio/webm'}); const buf = await b.arrayBuffer(); let s = ''; const u = new Uint8Array(buf); for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); res(btoa(s)); }; window.__mr = mr; mr.start(); });
})();
"""
SAMPLES = {
    "01_candy_auto": dict(scene="candy", seed=4, music="auto"),
    "02_space_auto": dict(scene="space", seed=8, music="auto"),
    "03_castle_auto": dict(scene="castle", seed=12, music="auto"),
    "04_forest_auto": dict(scene="forest", seed=21, music="auto"),
    "05_custom_upbeat": dict(scene="candy", seed=5, music={"mood": "upbeat casual", "tempo": 126, "mode": "major", "root": 0, "lead": "bell", "bass": "triangle", "groove": "driving", "melody_density": 0.7, "drums": 0.6, "progression": [0, 4, 5, 3]}),
    "06_custom_calm": dict(scene="ocean", seed=6, music={"mood": "calm", "tempo": 84, "mode": "lydian", "root": 5, "lead": "sine", "bass": "sine", "groove": "sparse", "melody_density": 0.4, "drums": 0.15, "progression": [0, 2, 3, 4]}),
}
SECS = 24
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True, args=["--autoplay-policy=no-user-gesture-required"])
    for name, over in SAMPLES.items():
        raw = copy.deepcopy(EXAMPLES["match3"]); raw.update(over)
        cfg, err = validate_config(raw); assert not err, err
        f = Path(f"/tmp/music_{name}.html"); f.write_text(render_html(cfg))
        ctx = b.new_context(viewport={"width": 390, "height": 844}); ctx.add_init_script(TAP)
        pg = ctx.new_page(); pg.goto(f.as_uri()); pg.wait_for_timeout(600)
        pg.mouse.click(195, 400)                                  # first touch unlocks audio + starts the music
        pg.wait_for_timeout(500)
        has = pg.evaluate("!!window.__recStream")
        pg.evaluate("(() => { window.__recP = window.__startRec(); return 1; })()")
        pg.wait_for_timeout(SECS * 1000)
        b64 = pg.evaluate("(() => { window.__mr.stop(); return window.__recP; })()")
        data = base64.b64decode(b64)
        webm = ROOT / "demo" / "music" / f"{name}.webm"; webm.write_bytes(data)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(webm), "-af", "loudnorm=I=-18", "-codec:a", "libmp3lame", "-q:a", "3", str(webm.with_suffix(".mp3"))], check=True)
        webm.unlink(); print(name, "stream" if has else "NO STREAM", len(data) // 1024, "KB"); ctx.close()
