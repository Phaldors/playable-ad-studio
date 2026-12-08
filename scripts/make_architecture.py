"""Generate docs/architecture.svg (light) and docs/architecture-dark.svg (dark).

Run: python scripts/make_architecture.py
"""
from pathlib import Path

THEMES = {
    "light": dict(bg="#ffffff", edge="#d5d9e0", b_f="#f3f6fb", b_s="#9aa7bd", k_f="#eaf6ee", k_s="#6fae85",
                  h_f="#fff4e0", h_s="#d9a441", v_f="#efeafc", v_s="#8f7ad1", t="#1c2433", s="#4a5568", l="#5b6475"),
    "dark": dict(bg="#0d1117", edge="#30363d", b_f="#161b22", b_s="#4b5668", k_f="#12261a", k_s="#3f8a5a",
                 h_f="#2a2110", h_s="#b8872b", v_f="#1d1832", v_s="#8f7ad1", t="#e6edf3", s="#9aa7b8", l="#8b95a5"),
}

W, H = 960, 640


def box(cls, x, y, w, h, title, lines):
    cx = x + w / 2
    out = [f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="10"/>']
    ty = y + 24
    out.append(f'<text x="{cx}" y="{ty}" text-anchor="middle" class="t">{title}</text>')
    for i, line in enumerate(lines):
        out.append(f'<text x="{cx}" y="{ty + 19 + i * 16}" text-anchor="middle" class="s">{line}</text>')
    return "\n  ".join(out)


def arrow(d):
    return f'  <path class="e" d="{d}"/>'


def label(x, y, text, anchor="middle"):
    return f'  <text x="{x}" y="{y}" text-anchor="{anchor}" class="l">{text}</text>'


def header(c):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="-apple-system,Helvetica,Arial,sans-serif" role="img" aria-label="Playable Ad Studio architecture">
  <rect width="{W}" height="{H}" rx="14" fill="{c['bg']}" stroke="{c['edge']}"/>
  <defs>
    <marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{c['l']}"/></marker>
    <style>
      .b{{fill:{c['b_f']};stroke:{c['b_s']};stroke-width:1.4}}
      .k{{fill:{c['k_f']};stroke:{c['k_s']};stroke-width:1.4}}
      .h{{fill:{c['h_f']};stroke:{c['h_s']};stroke-width:1.4}}
      .v{{fill:{c['v_f']};stroke:{c['v_s']};stroke-width:1.4}}
      .t{{font-size:14px;fill:{c['t']};font-weight:600}}
      .s{{font-size:11.5px;fill:{c['s']}}}
      .l{{font-size:11px;fill:{c['l']};font-style:italic}}
      .e{{stroke:{c['l']};stroke-width:1.6;fill:none;marker-end:url(#a)}}
    </style>
  </defs>
  <text x="24" y="34" class="t" style="font-size:17px">Playable Ad Studio: three ways in, one checked way out</text>'''


def build(name):
    p = [header(THEMES[name])]

    # three ways to a config
    p.append("  " + box("b", 24, 56, 292, 80, "1. Pick a template", ["no model: choose what varies", "hook · CTA · colours · difficulty", "up to 30 variants"]))
    p.append("  " + box("b", 24, 150, 292, 80, "2. Write a brief", ["local LLM (LangGraph) fills a config", "invalid? errors go back, ≤ 2 repairs", "+ brand kit, language"]))
    p.append("  " + box("b", 24, 244, 292, 96, "3. Type one theme sentence", ["local LLM plans pictures and texts", "FLUX.2 + style LoRA draws 16 pictures", "vision model rejects wrong sprites", "(Cannon Smash template)"]))

    p.append("  " + box("b", 358, 150, 176, 80, "Validated config", ["+ asset pack", "never game code"]))
    p.append(arrow("M316 96H446V148"))
    p.append(arrow("M316 190H356"))
    p.append(arrow("M316 292H446V232"))
    p.append("  " + box("b", 566, 150, 176, 80, "16 game templates", ["hand-written,", "browser-tested"]))
    p.append(arrow("M534 190H564"))
    p.append("  " + box("b", 774, 150, 162, 80, "Single-file HTML", ["one per variant", "≤ 5 MB, offline"]))
    p.append(arrow("M742 190H772"))

    # checks, repair, review
    p.append("  " + box("k", 496, 372, 440, 80, "Gates in headless Chrome (portrait + landscape)",
                        ["17 blocking gates + playability + 3 informational", "contrast · CTA · MRAID stub · sound · load · drag"]))
    p.append(arrow("M855 230V370"))
    p.append("  " + box("b", 566, 264, 244, 70, "Repair agent (theme path)", ["small config patch, never a rewrite"]))
    p.append(arrow("M640 372V336"))
    p.append(label(632, 358, "failed", "end"))
    p.append(arrow("M736 334V370"))
    p.append(label(744, 358, "checked again", "start"))

    p.append("  " + box("h", 24, 372, 440, 80, "Human review", ["vision judge only warns · accept, revise, reject", "revise ≤ 3 rounds · hash-chained decision log"]))
    p.append(arrow("M494 412H466"))
    p.append("  " + box("v", 24, 484, 440, 76, "Export approved", ["six ad networks (stub-tested) + report", "9:16, 1:1, 16:9 video"]))
    p.append(arrow("M244 452V482"))
    p.append("  " + box("v", 496, 484, 440, 76, "Tools on the same configs", ["live editor · A/B package · asset repair", "n8n workflow · evaluation command"]))

    p.append('''  <text x="24" y="590" class="s">MRAID and network packages are tested against local stubs, not live networks. Difficulty was not tested with human players.</text>
  <text x="24" y="608" class="s">Model parts are measured with python -m studio.evals; the weak results are listed in the README.</text>
  <text x="24" y="628" class="l">Legend: green = deterministic gate · amber = human, with advisory warnings · purple = output and tools</text>
</svg>''')
    return "\n".join(p) + "\n"


if __name__ == "__main__":
    docs = Path(__file__).resolve().parent.parent / "docs"
    (docs / "architecture.svg").write_text(build("light"), encoding="utf-8")
    (docs / "architecture-dark.svg").write_text(build("dark"), encoding="utf-8")
    print("wrote", docs / "architecture.svg", docs / "architecture-dark.svg")
