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
    for i, ln in enumerate(lines):
        out.append(f'<text x="{cx}" y="{ty + 19 + i * 16}" text-anchor="middle" class="s">{ln}</text>')
    return "\n  ".join(out)


def build(name):
    c = THEMES[name]
    p = []
    p.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="-apple-system,Helvetica,Arial,sans-serif" role="img" aria-label="Playable Ad Studio architecture">')
    p.append(f'''  <rect width="{W}" height="{H}" rx="14" fill="{c['bg']}" stroke="{c['edge']}"/>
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
  <text x="24" y="34" class="t" style="font-size:17px">Playable Ad Studio: from brief to a reviewed, tested playable</text>''')

    # row 1: build
    xs = [24 + i * 190.5 for i in range(5)]
    row1 = [
        ("b", "Brief", ["+ brand kit, language"]),
        ("b", "Orchestrator", ["LangGraph + local LLM"]),
        ("b", "Config (validated)", ["schema + repair ≤ 2"]),
        ("b", "15 game templates", ["hand-written, tested"]),
        ("b", "Single-file HTML", ["one per variant, ≤ 5 MB"]),
    ]
    for x, (cls, t, ls) in zip(xs, row1):
        p.append("  " + box(cls, x, 56, 150, 62, t, ls))
    for x in xs[:-1]:
        p.append(f'  <path class="e" d="M{x + 150} 87H{x + 190.5 - 2}"/>')
    p.append(f'  <path class="e" d="M{xs[2] + 75} 118V140H{xs[1] + 75}V120" stroke-dasharray="5 4"/>')
    p.append(f'  <text x="{(xs[1] + xs[2]) / 2 + 75}" y="134" text-anchor="middle" class="l">errors fed back to the LLM</text>')

    # row 2: checks
    p.append("  " + box("k", 496, 168, 440, 92, "Gates in headless Chrome (portrait + landscape)",
                        ["17 blocking gates + playability + 3 informational checks", "contrast · CTA · MRAID stub · sound · load · drag · config",
                         "plain-language failure reasons"]))
    p.append(f'  <path class="e" d="M{xs[4] + 75} 118V166"/>')
    p.append("  " + box("h", 24, 168, 432, 92, "VLM judge (a flagger)",
                        ["\"does the hook match the game?\"", "never decides, only warns"]))
    p.append('  <path class="e" d="M494 214H458"/>')

    # row 3: human
    p.append("  " + box("h", 24, 296, 432, 78, "Human review UI",
                        ["accept · revise (plain words) · reject", "decision logged with the warnings shown"]))
    p.append('  <path class="e" d="M240 260V294"/>')
    p.append("  " + box("b", 496, 296, 440, 78, "Revision loop (≤ 3 rounds)",
                        ["LLM may change only the config;", "the new variant must pass the gates again"]))
    p.append('  <path class="e" d="M458 335H494"/><text x="476" y="326" text-anchor="middle" class="l">revise</text>')
    p.append('  <path class="e" d="M716 296V262"/><text x="768" y="283" class="l">re-checked</text>')

    # row 4: studio v2
    p.append(f'  <text x="24" y="418" class="t">Studio v2: tools on top of the same validated configs</text>')
    cards = [
        ("Project Studio", ["live Tweaker (0 LLM calls)", "A/B compare, Approve / Reject", "RL Auto-Balance sliders"]),
        ("Local AI &amp; QA (Ollama)", ["Gate QA · 36 sub-checks", "VLM Visual QA (advisory)", "Auto-Fix · 4 UA hooks"]),
        ("Export &amp; video", ["6 network packages", "(stub-tested only)", "9:16 MP4 generator"]),
        ("Automation &amp; Insights", ["n8n 10-node flow, Docker", "Bayesian UA A/B (synthetic)", "SQL + RAG creative memory"]),
    ]
    for i, (t, ls) in enumerate(cards):
        p.append("  " + box("v", 24 + i * 234, 432, 210, 92, t, ls))
    p.append(f'  <path d="M{W / 2} 374V430" class="e" stroke-dasharray="5 4"/>')

    # notes
    p.append(f'''  <text x="24" y="560" class="s">The LLM never writes game code: it only fills a validated config.</text>
  <text x="24" y="578" class="s">MRAID and network packages are tested against local stubs, not live networks.</text>
  <text x="24" y="596" class="s">Difficulty is simulated by an RL agent, not human-tested. VLM QA accuracy is unmeasured (experiment 012 is designed, not run).</text>
  <text x="24" y="618" class="l">Legend: green = deterministic gate · amber = advisory or human · purple = Studio v2 tool</text>
</svg>''')
    return "\n".join(p) + "\n"


if __name__ == "__main__":
    d = Path(__file__).resolve().parent.parent / "docs"
    (d / "architecture.svg").write_text(build("light"), encoding="utf-8")
    (d / "architecture-dark.svg").write_text(build("dark"), encoding="utf-8")
    print("wrote", d / "architecture.svg", d / "architecture-dark.svg")
