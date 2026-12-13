"""Generate the sequence-diagram draft (stack-diagram styling), then build + render:

python3 docs/diagrams/src/sequence.py
python3 .agents/skills/stack-diagram/scripts/build.py docs/diagrams/src/sequence.draft.html \
    docs/diagrams/src/icons docs/diagrams/sequence.html --fonts .agents/skills/stack-diagram/assets/fonts
uv run --no-project --with playwright python .agents/skills/stack-diagram/scripts/render_png.py \
    docs/diagrams/sequence.html docs/diagrams/sequence.png --selector .canvas --scale 2
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
src = (ROOT / ".agents/skills/stack-diagram/assets/template.html").read_text()
W, H = 1260, 860

head = src.split("<body>")[0]
head = head.replace("width: 1000px; height: 540px;", f"width: {W}px; height: {H}px;")
head = head.replace("svg.edges { position:absolute; inset:0; width:1000px; height:540px;",
                    f"svg.edges {{ position:absolute; inset:0; width:{W}px; height:{H}px;")
head = head.replace("<title><!-- TITLE --></title>", "<title>Contract Clause RAG - Sequence</title>")
head = head.replace("</style>", """.life { stroke: var(--color-rule-2); stroke-width:1.2; stroke-dasharray:3 5; }
.act { fill: var(--color-accent-tint); stroke: var(--color-accent-soft); stroke-width:1.2; }
.frame { fill: none; stroke: var(--color-ink-2); stroke-width:1.2; }
.frame-div { stroke: var(--color-ink-2); stroke-width:1; stroke-dasharray:5 4; }
.ftag { fill: var(--color-paper); stroke: var(--color-ink-2); stroke-width:1.2; }
.ft { font-family: var(--font-mono); font-size:10.5px; fill: var(--color-ink); font-weight:700; }
.cond { font-family: var(--font-mono); font-size:10.5px; fill: var(--color-muted);
  paint-order: stroke; stroke: var(--color-paper); stroke-width:4px; }
.bracket { stroke: var(--color-g1); stroke-width:1.4; fill:none; }
.bt { font-family: var(--font-mono); font-size:10px; fill: var(--color-g1-ink); }
.el { font-size:11px; }
.el b { font-weight:700; }
</style>""")

P = {"user": 120, "react": 320, "api": 540, "db": 790, "rr": 1000, "groq": 1180}
PARTS = [("user", "user", "Reviewer", "contract reviewer", False),
         ("react", "react", "React UI", "vite · typescript", False),
         ("api", "fastapi", "FastAPI", "/api/ask", False),
         ("db", "sqlite", "SQLite Index", "dense + bm25 · rrf", True),
         ("rr", "huggingface", "Reranker", "minilm cross-encoder", False),
         ("groq", "groq", "Groq LLM", "gpt-oss-120b", False)]

nodes = ""
for k, icon, name, role, big in PARTS:
    style = ' style="width:52px;height:52px"' if big else ""
    nodes += (f'    <div class="node" style="left:{P[k]-66}px;top:24px">\n'
              f'      <div class="tile"><img src="%%ICON_{icon}%%" alt=""{style}></div>\n'
              f'      <div class="name"><span>{name}</span></div><div class="role"><span>{role}</span></div>\n'
              f'    </div>\n')

svg: list[str] = [f'<line class="life" x1="{P[k]}" y1="132" x2="{P[k]}" y2="{H-20}"/>' for k in P]


def msg(n, a, b, label, y, ret=False):
    xa, xb = P[a], P[b]
    d = 1 if xb > xa else -1
    x1 = xa + d * (7 if a == "api" else 2)
    x2 = xb - d * (10 if b == "api" else 5)
    cls, lab = ("n dash", "el") if ret else ("e", "el a")
    text = f"{n}. {label}" if n else label
    return [f'<path class="{cls}" d="M{x1} {y} H{x2}" marker-end="url(#ar)"/>',
            f'<text class="{lab}" x="{(xa + xb) / 2}" y="{y - 9}" text-anchor="middle">{text}</text>']


def selfmsg(n, a, label, y):
    x = P[a] + 7
    return [f'<path class="n" d="M{x} {y} H{x + 34} V{y + 22} H{x + 5}" marker-end="url(#ar)"/>',
            f'<text class="el" x="{x + 44}" y="{y + 15}">{n}. {label}</text>']


step = 48
y = 176
rows: list[str] = []
rows += msg(1, "user", "react", "asks a question", y); y += step
rows += msg(2, "react", "api", "POST /api/ask", y); y_act0 = y; y += step
rows += msg(3, "api", "db", "embed query · vector + BM25", y); y_lk1 = y; y += step
rows += msg(4, "db", "api", "top 20 clauses (RRF fused)", y, ret=True); y += step
rows += msg(5, "api", "rr", "score (question, clause) pairs", y); y += step
rows += msg(6, "rr", "api", "clauses ranked by relevance", y, ret=True); y_lk2 = y; y += 50

f_top = y - 22
rows.append(f'<text class="cond" x="{P["react"] + 14}" y="{f_top + 15}">[ best score below threshold ]</text>')
y += 40
rows += msg(None, "api", "react", "insufficient context", y, ret=True)
rows.append(f'<text class="cond" x="{(P["api"] + P["react"]) / 2}" y="{y + 16}" text-anchor="middle">(no LLM call)</text>')
y += 34
y_div = y
y += 22
rows.append(f'<text class="cond" x="{P["react"] + 14}" y="{y}">[ else ]</text>')
y += 34
rows += msg(7, "api", "groq", "top 6 clauses as [C1]…[C6] + question", y); y_l1 = y; y += step
rows += msg(8, "groq", "api", "answer with [C#] citations", y, ret=True); y_l2 = y; y += 34
rows += selfmsg(9, "api", "drop invalid citations · score confidence", y); y += 46
f_bot = y
y += 40
rows += msg(10, "api", "react", "answer + citations", y, ret=True); y_act1 = y; y += step
rows += msg(11, "react", "user", "cited answer + evidence", y, ret=True)
assert y < H - 30, y

fx1, fx2 = P["react"] - 40, P["groq"] + 60
frame = [f'<rect class="frame" x="{fx1}" y="{f_top}" width="{fx2 - fx1}" height="{f_bot - f_top}"/>',
         f'<path class="ftag" d="M{fx1} {f_top} h42 v14 l-8 8 h-34 z"/>',
         f'<text class="ft" x="{fx1 + 8}" y="{f_top + 15}">alt</text>',
         f'<line class="frame-div" x1="{fx1}" y1="{y_div}" x2="{fx2}" y2="{y_div}"/>']
act = [f'<rect class="act" x="{P["api"] - 6}" y="{y_act0 + 4}" width="12" height="{y_act1 - y_act0}" rx="2"/>']
bx = 28


def bracket(y1, y2, t1, t2):
    return [f'<path class="bracket" d="M{bx + 8} {y1 - 6} H{bx} V{y2 + 6} H{bx + 8}"/>',
            f'<text class="bt" x="{bx + 14}" y="{(y1 + y2) / 2 - 2}">{t1}</text>',
            f'<text class="bt" x="{bx + 14}" y="{(y1 + y2) / 2 + 12}">{t2}</text>']


brk = bracket(y_lk1, y_lk2, "lookup", "20–150 ms") + bracket(y_l1, y_l2, "LLM", "0.4–1 s")
body = "\n      ".join(svg + act + frame + brk + rows)

html = head + f"""<body>
<div class="page">
  <header class="head">
    <div>
      <div class="kicker">UC07.1 · contract clause intelligence</div>
      <h1>Advanced RAG: question-to-answer sequence</h1>
    </div>
    <p class="lede">One request, end to end: hybrid retrieval, reranking, a relevance gate that can refuse before the LLM, then a cited answer.</p>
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
{nodes}
  </div>
  </div>
  <div class="legend">
    <span><span class="sw"></span>request</span>
    <span><span class="sw n dash"></span>response</span>
    <span><span class="sw n"></span>internal step</span>
  </div>
  <div class="foot">
    <span>Answers are built only from retrieved clauses; unsupported answers are withheld</span>
    <span>icons: svgl / devicon / Lucide · styled with <a href="https://github.com/caru-ini/stack-diagram" target="_blank" rel="noopener">stack-diagram</a></span>
  </div>
</div>
</body>
</html>
"""
(ROOT / "docs/diagrams/src/sequence.draft.html").write_text(html)
print("ok, last row y =", y)
