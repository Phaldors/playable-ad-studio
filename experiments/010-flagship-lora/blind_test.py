"""Blind test for 010: 16 pairs (8 new subjects x 2 seeds), each pair is the same prompt and seed with and without the flagship LoRA.
Which side is which is random (seed 7) and kept only in blind_test/key.json. The picker sees a reference sheet of the training sprites and is asked
which picture is closer to it.

python experiments/010-flagship-lora/blind_test.py make      # writes blind_test/index.html and the pictures
python experiments/010-flagship-lora/blind_test.py score answers.json
"""
import json
import random
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = HERE / "blind_test"
PICS = Path.home() / "pa_lora" / "cmp_flag"
SUBJECTS = 8
SEEDS = (1, 2)


def make():
    OUT.mkdir(exist_ok=True)
    rng = random.Random(7)
    key, pairs = {}, []
    for s in range(SUBJECTS):
        for sd in SEEDS:
            sides = ["base", "lora"]
            rng.shuffle(sides)
            pid = f"p{len(pairs) + 1:02d}"
            for tag, kind in zip("ab", sides):
                Image.open(PICS / f"{s}_{sd}_{kind}.png").convert("RGB").resize((384, 384)).save(OUT / f"{pid}_{tag}.jpg", quality=90)
            key[pid] = {"a": sides[0], "b": sides[1], "subject": s, "seed": sd}
            pairs.append(pid)
    order = pairs[:]
    rng.shuffle(order)                                   # the order of the pairs is shuffled as well
    refs = sorted((HERE / "data").glob("*.png"))[:12]
    for i, r in enumerate(refs):
        Image.open(r).convert("RGB").resize((160, 160)).save(OUT / f"ref{i:02d}.jpg", quality=90)
    (OUT / "key.json").write_text(json.dumps({"key": key, "order": order}, indent=1))
    html = """<!doctype html><meta charset=utf-8><title>Blind test</title>
<style>body{font:16px system-ui;max-width:900px;margin:24px auto;background:#151515;color:#eee}img{border-radius:8px}.refs img{width:110px;margin:3px}
.pair{display:flex;gap:16px;justify-content:center;margin:12px 0}.pair div{text-align:center}.pair img{width:320px;cursor:pointer;border:4px solid transparent}.pair img.on{border-color:#e8703f}
button{background:#e8703f;border:0;border-radius:8px;padding:8px 14px;font-weight:700;cursor:pointer;margin:4px}.same{background:#333;color:#eee}#out{width:100%;height:120px}</style>
<h2>Which picture is closer to the reference?</h2>
<p>These are our own sprites (the reference). For each pair, click the picture that looks more like the reference <b>in treatment</b> (outline, shading, colour), not the one you like more. If you really cannot tell, press "Can't tell".</p>
<div class=refs>""" + "".join(f'<img src="ref{i:02d}.jpg">' for i in range(len(refs))) + """</div><div id=pairs></div>
<h3>Done?</h3><button onclick="finish()">Show my answers</button><p>Copy this and paste it to Claude:</p><textarea id=out></textarea>
<script>
const ORDER = """ + json.dumps(order) + """; const ans = {};
const box = document.getElementById('pairs');
ORDER.forEach((id, n) => { const d = document.createElement('div'); d.innerHTML = `<h4>${n + 1} / ${ORDER.length}</h4><div class=pair>` +
  ['a', 'b'].map(t => `<div><img src="${id}_${t}.jpg" onclick="pick('${id}','${t}',this)"></div>`).join('') + `</div><div style="text-align:center"><button class=same onclick="pick('${id}','same',this)">Can't tell</button></div>`; box.appendChild(d); });
function pick(id, v, el) { ans[id] = v; const row = el.closest('div').parentElement; row.querySelectorAll('img').forEach(i => i.classList.remove('on')); if (v !== 'same') el.classList.add('on'); }
function finish() { document.getElementById('out').value = JSON.stringify(ans); }
</script>"""
    (OUT / "index.html").write_text(html)
    print("wrote", OUT / "index.html", len(order), "pairs")


def score(path):
    from math import comb
    k = json.loads((OUT / "key.json").read_text())["key"]
    ans = json.loads(Path(path).read_text())
    lora = base = same = 0
    for pid, v in ans.items():
        if v == "same":
            same += 1
        elif k[pid][v] == "lora":
            lora += 1
        else:
            base += 1
    n = lora + base
    p = sum(comb(n, i) for i in range(lora, n + 1)) / 2 ** n if n else 1.0         # one-sided: LoRA chosen more often than chance
    print(f"picked LoRA {lora}, picked base {base}, could not tell {same}, answered {len(ans)} of {len(k)}; one-sided binomial p = {p:.3f}")


if __name__ == "__main__":
    make() if sys.argv[1] == "make" else score(sys.argv[2])
