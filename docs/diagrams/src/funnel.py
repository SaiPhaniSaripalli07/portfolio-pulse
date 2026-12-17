"""Retrieval-funnel diagram (stack-diagram styling). Regenerate:

python3 docs/diagrams/src/funnel.py
python3 .agents/skills/stack-diagram/scripts/build.py docs/diagrams/src/funnel.draft.html \
    docs/diagrams/src/icons docs/diagrams/funnel.html --fonts .agents/skills/stack-diagram/assets/fonts
uv run --no-project --with playwright python .agents/skills/stack-diagram/scripts/render_png.py \
    docs/diagrams/funnel.html docs/diagrams/funnel.png --selector .canvas --scale 2
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
src = (ROOT / ".agents/skills/stack-diagram/assets/template.html").read_text()
W, H = 1240, 700

head = src.split("<body>")[0]
head = head.replace("width: 1000px; height: 540px;", f"width: {W}px; height: {H}px;")
head = head.replace("svg.edges { position:absolute; inset:0; width:1000px; height:540px;",
                    f"svg.edges {{ position:absolute; inset:0; width:{W}px; height:{H}px;")
head = head.replace("<title><!-- TITLE --></title>", "<title>Contract Clause RAG - Retrieval Funnel</title>")
head = head.replace("</style>", """
.band { stroke-width:1.5; }
.b1 { fill: oklch(96% 0.025 256); stroke: oklch(80% 0.07 256); }
.b2 { fill: oklch(92% 0.05 256);  stroke: oklch(72% 0.11 256); }
.b3 { fill: oklch(86% 0.08 256);  stroke: oklch(64% 0.15 256); }
.b4 { fill: oklch(58% 0.20 256);  stroke: oklch(50% 0.20 256); }
[data-theme="dark"] .b1 { fill: oklch(28% 0.04 256); stroke: oklch(45% 0.08 256); }
[data-theme="dark"] .b2 { fill: oklch(34% 0.07 256); stroke: oklch(52% 0.11 256); }
[data-theme="dark"] .b3 { fill: oklch(42% 0.11 256); stroke: oklch(60% 0.15 256); }
[data-theme="dark"] .b4 { fill: oklch(60% 0.18 256); stroke: oklch(70% 0.16 256); }
.cnt { font-family: var(--font-display); font-weight:700; font-size:26px; fill: var(--color-ink); }
.cnt.w { fill:#fff; }
.cntl { font-family: var(--font-mono); font-size:11px; fill: var(--color-ink-2); letter-spacing:.04em; }
.cntl.w { fill:#fff; }
.stage { font-family: var(--font-display); font-weight:700; font-size:15px; fill: var(--color-ink); }
.det { font-family: var(--font-mono); font-size:11px; fill: var(--color-neutral); letter-spacing:.03em; }
.tm { font-family: var(--font-mono); font-size:11px; font-weight:700; fill: var(--color-accent); letter-spacing:.03em; }
.lead { stroke: var(--color-rule-2); stroke-width:1.2; stroke-dasharray:3 4; }
.axis { stroke: var(--color-g1); stroke-width:1.6; fill:none; }
.axt { font-family: var(--font-mono); font-size:11px; fill: var(--color-g1-ink); letter-spacing:.04em; }
.gate { fill: var(--color-paper); stroke: var(--color-ink-2); stroke-width:1.4; }
.gt { font-family: var(--font-mono); font-size:10.5px; fill: var(--color-ink); font-weight:700; }
.refuse { fill: var(--color-paper); stroke: oklch(60% 0.17 25); stroke-width:1.4; stroke-dasharray:4 4; }
.rt { font-family: var(--font-mono); font-size:11px; fill: oklch(52% 0.17 25); }
.rtb { font-family: var(--font-display); font-size:13px; font-weight:700; fill: oklch(52% 0.17 25); }
.rline { stroke: oklch(60% 0.17 25); stroke-width:1.4; fill:none; }
.ans { fill: var(--color-accent); }
</style>""")

# Funnel geometry: centered at cx, bands top->bottom, each narrower.
cx = 330
bands = [  # (top, bottom, half-width top, half-width bottom, class, count, count label, white text?)
    (40, 150, 280, 225, "b1", "103", "clauses · all contracts", False),
    (164, 274, 222, 160, "b2", "20", "candidates", False),
    (288, 398, 157, 100, "b3", "6", "clauses as [C1]…[C6]", False),
    (466, 566, 72, 40, "b4", "1", "cited answer", True),
]
stages = [  # (stage title, detail line 1, detail 2, time)
    ("Corpus", "6 contract PDFs split into clauses", "each clause = 1 chunk with § + page", "indexed once"),
    ("Hybrid search · dense + BM25", "cheap & broad: catch everything (recall)", "two lists merged by rank (RRF)", "≈ 5–20 ms"),
    ("Cross-encoder rerank", "precise, slower: reads question + clause together", "keeps best 6 (max 2 per contract)", "≈ 20–40 ms"),
    ("Groq LLM + citation check", "expensive: writes answer only from the 6 clauses", "invented citations removed", "≈ 0.4–1 s"),
]

svg: list[str] = []
for (t, b, wt, wb, cls, n, lab, white), (title, d1, d2, tm) in zip(bands, stages):
    svg.append(f'<path class="band {cls}" d="M{cx - wt} {t} L{cx + wt} {t} L{cx + wb} {b} L{cx - wb} {b} Z"/>')
    mid = (t + b) / 2
    w = " w" if white else ""
    svg.append(f'<text class="cnt{w}" x="{cx}" y="{mid + 2}" text-anchor="middle">{n}</text>')
    svg.append(f'<text class="cntl{w}" x="{cx}" y="{mid + 22}" text-anchor="middle">{lab}</text>')
    # leader line to the stage description on the right
    x0 = cx + (wt + wb) / 2 + 8
    svg.append(f'<line class="lead" x1="{x0}" y1="{mid}" x2="690" y2="{mid}"/>')
    svg.append(f'<text class="stage" x="700" y="{mid - 18}">{title}</text>')
    svg.append(f'<text class="det" x="700" y="{mid + 2}">{d1}</text>')
    svg.append(f'<text class="det" x="700" y="{mid + 19}">{d2}</text>')
    svg.append(f'<text class="tm" x="700" y="{mid + 38}">{tm}</text>')

# Relevance gate between band 3 and band 4
gy = 425
svg.append(f'<path class="rline" d="M{cx} 398 V{gy - 13}"/>')
svg.append(f'<rect class="gate" x="{cx - 118}" y="{gy - 13}" width="236" height="26" rx="13"/>')
svg.append(f'<text class="gt" x="{cx}" y="{gy + 4}" text-anchor="middle">GATE: best score ≥ threshold?</text>')
svg.append(f'<path class="n" d="M{cx} {gy + 13} V460" marker-end="url(#ar)"/>')
svg.append(f'<text class="el" x="{cx + 10}" y="{gy + 32}">yes</text>')
# refusal branch to the left
rx, ry = 40, 480
svg.append(f'<path class="rline" d="M{cx - 118} {gy} H{rx + 110} V{ry - 4}" marker-end="url(#ar)"/>')
svg.append(f'<text class="rt" x="{cx - 128}" y="{gy - 8}" text-anchor="end">no</text>')
svg.append(f'<rect class="refuse" x="{rx}" y="{ry}" width="220" height="74" rx="10"/>')
svg.append(f'<text class="rtb" x="{rx + 110}" y="{ry + 24}" text-anchor="middle">"insufficient context"</text>')
svg.append(f'<text class="rt" x="{rx + 110}" y="{ry + 44}" text-anchor="middle">no LLM call · ≈ 30 ms</text>')
svg.append(f'<text class="rt" x="{rx + 110}" y="{ry + 61}" text-anchor="middle">fail closed, fail early</text>')

# Axis on the far right: cost & precision grow downward
ax = 1180
svg.append(f'<path class="axis" d="M{ax} 50 V560" marker-end="url(#ar)"/>')
svg.append(f'<text class="axt" x="{ax - 10}" y="60" text-anchor="end">cheap · broad</text>')
svg.append(f'<text class="axt" x="{ax - 10}" y="76" text-anchor="end">high recall</text>')
svg.append(f'<text class="axt" x="{ax - 10}" y="538" text-anchor="end">expensive · precise</text>')
svg.append(f'<text class="axt" x="{ax - 10}" y="554" text-anchor="end">highest cost per item</text>')

# Bottom principle line
svg.append(f'<text class="stage" x="{W / 2}" y="630" text-anchor="middle">Retrieval decides, generation only phrases.</text>')
svg.append(f'<text class="det" x="{W / 2}" y="652" text-anchor="middle">Catch everything cheaply → filter precisely → refuse before the expensive step when there is no evidence.</text>')

body = "\n      ".join(svg)
html = head + f"""<body>
<div class="page">
  <header class="head">
    <div>
      <div class="kicker">UC07.1 · contract clause intelligence</div>
      <h1>The retrieval funnel: 103 clauses → 1 cited answer</h1>
    </div>
    <p class="lede">Each stage is more expensive per item but sees fewer items. Early stages must not miss the right clause; later stages throw the wrong ones away.</p>
  </header>
  <div class="scroller">
  <div class="canvas">
    <svg class="edges" viewBox="0 0 {W} {H}" aria-hidden="true">
      <defs>
        <marker id="ar" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
          <path d="M0 0 L10 5 L0 10 z" fill="context-stroke"/>
        </marker>
      </defs>
      {body}
    </svg>
  </div>
  </div>
  <div class="foot">
    <span>Measured on the 6 sample contracts: lookup 20–150 ms · answer &lt; 1 s · refusal ≈ 30 ms</span>
    <span>styled with <a href="https://github.com/caru-ini/stack-diagram" target="_blank" rel="noopener">stack-diagram</a></span>
  </div>
</div>
</body>
</html>
"""
(ROOT / "docs/diagrams/src/funnel.draft.html").write_text(html)
print("ok")
