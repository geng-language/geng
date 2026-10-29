"""docs/m4-visiterm-postmortem.html from docs/m4-visiterm-postmortem.md: the
markdown rendered (Python-Markdown), headline figures, and two charts of the
timeline drawn as inline SVG from the data below, which is the postmortem's
table of changes. One self-contained file: no scripts, no external assets.

python3 -I scripts/postmortem-html/build.py docs/m4-visiterm-postmortem.md \
    docs/m4-visiterm-postmortem.html scripts/postmortem-html/style.css"""
import markdown, re, html, sys
src, out = sys.argv[1], sys.argv[2]
md = open(src).read()

# data: (section, short label, scr (lo,hi) or None, bot (lo,hi) or None, stretch)
D = [
 ("VA14","the probe on builders",(264,266),(206,211),1),
 ("VA15","writes are stores (D976)",(220,223),(172,178),1),
 ("VA16","ring holds scrollback (D978)",(143,145),(160,163),1),
 ("VA17","records in place (D984)",(109,110),(114,117),1),
 ("VA18","musttail (D989)",(100,102),(105,106),1),
 ("VA20","F1, F2, rotate",(90,91),(90,92),2),
 ("VA22","D993, D994",(79,81),(85,89),2),
 ("VA24","paging by slot",(68,70),(84,87),2),
 ("VA26","checks around calls",(61,64),(76,79),2),
 ("VA28","the probe's own logic",(51,53),(47,49),3),
 ("VA30","first byte read once",(50,52),(46,47),3),
 ("VA33","rotate skips modBy",None,(43,45),4),
 ("VA35","handle layout (D1014)",(46,49),(43,44),4),
 ("VA37","rotate in a register",(46,49),(42,43),4),
 ("VA41","H2: decide once",(42,44),(36,38),5),
 ("VA42","H1: region's own turn",(42,45),(30,32),5),
 ("VA44","H4: one builder of cells",(39,42),(28,29),5),
]
STRETCH = {1:"Stop copying",2:"The scroll's work",3:"The program's logic",4:"The hardware",5:"Step back"}

def chart(rows, ymin, ymax, ticks, title, desc, cid, budgets_separate):
    W, H = 820, 360
    L, R, T, B = 52, 120, 64, 40
    pw, ph = W-L-R, H-T-B
    n = len(rows)
    xs = lambda i: L + (i + 0.5) * pw / n
    ys = lambda v: T + ph - (v - ymin) / (ymax - ymin) * ph
    o = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-labelledby="{cid}-t {cid}-d">',
         f'<title id="{cid}-t">{html.escape(title)}</title><desc id="{cid}-d">{html.escape(desc)}</desc>']
    # stretch bands
    i = 0
    while i < n:
        s = rows[i][4]; j = i
        while j + 1 < n and rows[j+1][4] == s: j += 1
        x0 = L + i * pw / n; x1 = L + (j + 1) * pw / n
        cls = "band" if s % 2 else "band alt"
        o.append(f'<rect class="{cls}" x="{x0:.1f}" y="{T}" width="{x1-x0-2:.1f}" height="{ph}" rx="4"/>')
        ly = T - 34 if s % 2 else T - 16
        o.append(f'<text class="band-label" x="{(x0+x1)/2:.1f}" y="{ly}" text-anchor="middle">{s}. {html.escape(STRETCH[s])}</text>')
        i = j + 1
    for t in ticks:
        y = ys(t)
        o.append(f'<line class="grid" x1="{L}" x2="{L+pw}" y1="{y:.1f}" y2="{y:.1f}"/>')
        o.append(f'<text class="tick" x="{L-8}" y="{y+4:.1f}" text-anchor="end">{t}</text>')
    o.append(f'<text class="axis-title" x="{L-40}" y="{T+ph/2:.1f}" transform="rotate(-90 {L-40} {T+ph/2:.1f})" text-anchor="middle">ms (lower is better)</text>')
    # budgets
    if budgets_separate:
        for v, lab, k in ((42, "vte-scrolling's budget, 42 ms", 1), (37, "bottom_region's budget, 37 ms", 2)):
            y = ys(v)
            o.append(f'<line class="budget s{k}" x1="{L}" x2="{L+pw}" y1="{y:.1f}" y2="{y:.1f}"/>')
            o.append(f'<text class="ref-label" x="{L+8}" y="{y + (-6 if k==1 else 15):.1f}">{lab}</text>')
    else:
        y = ys(42)
        o.append(f'<line class="budget s0" x1="{L}" x2="{L+pw}" y1="{y:.1f}" y2="{y:.1f}"/>')
        o.append(f'<text class="ref-label" x="{L+8}" y="{y-6:.1f}">budgets 37–42 ms</text>')
    # x labels
    for i, r in enumerate(rows):
        x = xs(i)
        o.append(f'<text class="xlab" x="{x:.1f}" y="{T+ph+16}" text-anchor="middle">§{r[0]}</text>')
    # series
    for k, idx, name in ((1, 2, "vte-scrolling"), (2, 3, "bottom_region")):
        pts = [(xs(i), ys((r[idx][0]+r[idx][1])/2), r) for i, r in enumerate(rows) if r[idx]]
        o.append(f'<polyline class="line s{k}" points="{" ".join(f"{x:.1f},{y:.1f}" for x,y,_ in pts)}"/>')
        for x, y, r in pts:
            lo, hi = r[idx]
            tip = f"§{r[0]} · {r[1]}\n{name}: {lo}–{hi} ms"
            o.append(f'<g class="pt"><circle class="hit" cx="{x:.1f}" cy="{y:.1f}" r="11"/><circle class="dot s{k}" cx="{x:.1f}" cy="{y:.1f}" r="4.5"/><title>{html.escape(tip)}</title></g>')
        # direct label at end
        x, y, r = pts[-1]
        lo, hi = r[idx]
        dy = -8 if k == 1 else 14
        o.append(f'<text class="end-label" x="{x+10:.1f}" y="{y+dy:.1f}">{name} {lo}–{hi}</text>')
    o.append('</svg>')
    return "\n".join(o)

full = chart(D, 0, 280, [0,50,100,150,200,250], "Both scrolls, every change",
             "vte-scrolling falls from 264 to 39-42 ms and bottom_region from 206 to 28-29 ms over seventeen changes in five stretches.", "c1", False)
tail = [r for r in D if r[0] in ("VA26","VA28","VA30","VA33","VA35","VA37","VA41","VA42","VA44")]
zoom = chart(tail, 20, 80, [20,30,40,50,60,70,80], "The last stretches, against the budgets",
             "From VA26 on, vte-scrolling crosses its 42 ms budget only at H4; bottom_region crosses 37 ms at H2 and H1.", "c2", True)

legend = '<div class="legend"><span><i class="sw s1"></i>vte-scrolling (budget 42 ms)</span><span><i class="sw s2"></i>bottom_region (budget 37 ms)</span><span><i class="sw ref"></i>budget</span></div>'

body = markdown.markdown(md, extensions=["tables", "sane_lists"], tab_length=2)
# title and lede
m = re.search(r"<h1>(.*?)</h1>\s*<p><em>(.*?)</em></p>", body, re.S)
title_html, lede = m.group(1), m.group(2)
body = body[m.end():]

hero = '''<div class="hero">
  <div class="stat"><div class="k">vte-scrolling</div><div class="v">264 <span>→</span> 39–42<small>ms</small></div><div class="n">6.5× faster · budget 42</div></div>
  <div class="stat"><div class="k">instructions a line</div><div class="v">2,085 <span>→</span> 459</div><div class="n">4.5× fewer · Alacritty 431</div></div>
  <div class="stat"><div class="k">bottom_region</div><div class="v">206 <span>→</span> 28–29<small>ms</small></div><div class="n">7× faster · budget 37</div></div>
  <div class="stat"><div class="k">inputs under budget</div><div class="v">1 <span>→</span> 13</div><div class="n">of D902's thirteen</div></div>
</div>'''

fig1 = f'<figure>{legend}{full}<figcaption>Each point is the middle of the measured range (five runs); hover a point for its section and range. Shaded bands are the five stretches the work fell into.</figcaption></figure>'
fig2 = f'<figure>{legend}{zoom}<figcaption>The same measurements from §VA26 on, with the budgets drawn. Lower is better; a point under its budget line meets D902.</figcaption></figure>'

body = re.sub(r"(§(?:VA|PF|OW)\d+(?:\.\d+)?(?:–§VA\d+)?)", r'<span class="ref">\1</span>', body)
# insert fig1 after the first table (story), fig2 before "### 5. Step back"
i = body.index("</table>") + len("</table>")
body = body[:i] + fig1 + body[i:]
j = body.index('<h3>5. Step back')
body = body[:j] + fig2 + body[j:]
# wrap tables for scrolling
body = body.replace("<table>", '<div class="tablewrap"><table>').replace("</table>", "</table></div>")
# number the lessons list: add class
body = body.replace("<h2>What the measuring taught</h2>\n<ol>", '<h2>What the measuring taught</h2>\n<ol class="lessons">')

css = open(sys.argv[3]).read()
page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>visiterm's core: a postmortem</title>
<style>
{css}
</style>
</head>
<body>
<header class="masthead">
  <div class="eyebrow">Geng · visiterm · performance postmortem</div>
  <h1>{title_html.replace("Postmortem: ", "")}</h1>
  <p class="lede">{lede}</p>
</header>
<main>
{hero}
{body}
</main>
<footer>Generated from <code>docs/m4-visiterm-postmortem.md</code> in geng-lang by <code>scripts/postmortem-html/build.py</code>; the sections it cites are in <code>docs/m4-visiterm.md</code>.</footer>
</body>
</html>
'''
open(out, "w").write(page)
print("ok", len(page))
