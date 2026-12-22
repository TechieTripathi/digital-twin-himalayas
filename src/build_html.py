"""Build the HTML version of the proposal from the JSON that build_proposal.py exports.

Usage:
  EXPORT_JSON=<dir>/content.json python3 build_proposal.py <any.pdf>
  python3 build_html.py <dir>/content.json <site_dir>

Environment options:
  VENDOR=1     load three.js from vendor/ inside <site_dir> instead of a CDN (for self-hosting)
  DOWNLOADS=1  link the PDF and Word files in downloads/ from the footer

<site_dir> must also hold model.js, model.json, heights.json, texture.jpg and bands.jpg
(the 3D model files); this script writes index.html and copies the two figures there.
"""
import html, json, os, re, shutil, sys

SRC, SITE = sys.argv[1], sys.argv[2]
D = json.load(open(SRC))
esc = html.escape
text = lambda x: "".join(r["t"] for r in x["runs"])


def runs(p):
    out = []
    for r in p["runs"]:
        t = esc(r["t"])
        if not t:
            continue
        if r.get("c") == "A1262B":
            t = f'<span class="ph">{t}</span>'
        if r.get("i"):
            t = f"<em>{t}</em>"
        if r.get("b"):
            t = f"<strong>{t}</strong>"
        out.append(t)
    return "".join(out).strip()


def slug(t):
    t = re.sub(r"^\d+\.\s*", "", t)
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:40]


def nav_label(t):
    t = re.sub(r"^\d+\.\s*", "", t).split(":")[0]
    short = {"Background and Motivation": "Background", "Proposed Pilot Area": "Pilot area",
             "Phase-1 Project Components": "Components", "Methodology and System Architecture": "Method",
             "How the Project Complements Existing Systems": "Existing systems",
             "Data Sources and Feasibility": "Data", "Technology Stack": "Technology",
             "Implementation Timeline": "Timeline", "Deliverables and Performance Indicators": "Deliverables",
             "Proposing Team and Institutional Collaboration": "Team", "Risks and Mitigation": "Risks",
             "Sustainability, Data Ownership and Responsible Use": "Sustainability",
             "Future Expansion": "Future", "Support Requested from the Government": "Support requested",
             "Executive Summary": "Summary", "Project Vision": "Vision", "Project Objectives": "Objectives"}
    return short.get(t, t)


def table(t):
    rows = t["rows"]
    timeline = len(rows[0]) >= 6
    cls = "scroll" if timeline else ""
    out = [f'<div class="tw {cls}"><table class="{"tl" if timeline else "stack"}">']
    for i, row in enumerate(rows):
        tag = "th" if (i == 0 and t["header"]) else "td"
        cells = []
        for c in row:
            f = c.get("fill")
            st = ""
            if f and i > 0:
                f = f.upper()
                st = ' class="on"' if f in ("1D6F7A",) else (' class="mile"' if f == "C0841A" else ' class="hl"')
            cells.append(f"<{tag}{st}>{runs(c['p'])}</{tag}>")
        row_html = "".join(cells)
        out.append(f"<tr>{row_html}</tr>" if i else f"<thead><tr>{row_html}</tr></thead><tbody>")
    out.append("</tbody></table></div>")
    return "".join(out)


body, nav = [], []
i = 9  # items 0-8 are the cover; their facts are used in the header
open_section = False
for x in D[i:]:
    ty = x["type"]
    if ty == "para":
        st = x["style"]
        if st == "h1":
            t = text(x)
            sid = slug(nav_label(t))
            nav.append((sid, nav_label(t)))
            if open_section:
                body.append("</section>")
            body.append(f'<section id="{sid}"><h2>{runs(x)}</h2>')
            open_section = True
        elif st == "h2":
            body.append(f"<h3>{runs(x)}</h3>")
        elif st == "caption":
            body.append(f'<p class="cap">{runs(x)}</p>')
        elif st == "note":
            body.append(f'<p class="note">{runs(x)}</p>')
        elif st == "ref":
            body.append(f'<p class="ref">{runs(x)}</p>')
        else:
            body.append(f"<p>{runs(x)}</p>")
    elif ty == "list":
        tag = "ol" if x["ordered"] else "ul"
        body.append(f"<{tag}>" + "".join(f"<li>{runs(it)}</li>" for it in x["items"]) + f"</{tag}>")
    elif ty == "table":
        body.append(table(x))
    elif ty == "image":
        if "gangotri_3d" in x["path"]:
            from PIL import Image
            Image.open(x["path"]).convert("RGB").save(os.path.join(SITE, "gangotri_3d.jpg"), quality=82, optimize=True)
            body.append('<p class="figlink">Figure 1 is the interactive model at the '
                        '<a href="#model">top of this page</a>. Drag to turn it; switch on elevation bands to see '
                        'the 500 m zones the melt model works in.</p>')
        else:
            shutil.copy(x["path"], os.path.join(SITE, "architecture.png"))
            body.append('<figure class="arch"><img src="architecture.png" width="1100" height="986" '
                        'alt="Nine-layer architecture: data sources, ingestion, quality and governance, storage, '
                        'processing, AI and scientific models, validation and uncertainty, Digital Twin platform, '
                        'decision support, with a feedback loop."></figure>')
if open_section:
    body.append("</section>")

cover = {text(r[0]["p"]): runs(r[1]["p"]) for r in D[6]["rows"][1:]}
glance = "".join(f"<div><dt>{esc(k)}</dt><dd>{v}</dd></div>" for k, v in cover.items())
ask_i = next(k for k, x in enumerate(D) if x["type"] == "para" and text(x).startswith("18."))
asks = next(x for x in D[ask_i:] if x["type"] == "list")
navhtml = "".join(f'<a href="#{s}">{esc(l)}</a>' for s, l in nav)

if os.environ.get("VENDOR"):
    SCRIPTS = '<script src="vendor/three.min.js"></script>\n<script src="vendor/OrbitControls.js"></script>\n<script src="model.js"></script>'
else:
    SCRIPTS = ('<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>\n'
               '<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>\n'
               '<script src="model.js"></script>')
if os.environ.get("DOWNLOADS"):
    FOOT = ('Download the <a href="downloads/proposal.pdf">PDF</a> or the <a href="downloads/proposal.docx">Word file</a>, '
            'or open the <a href="slides/">presentation</a> '
            '(also as <a href="downloads/presentation.pptx">PowerPoint</a>).')
else:
    FOOT = "Also available as PDF and Word."

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Digital Twin of the Himalayas: A Climate Governor</title>
<meta name="description" content="A Phase-1 pilot proposal for a climate digital twin of the Gangotri–Bhagirathi basin in Uttarakhand, with an interactive 3D model of Gangotri Glacier built from Sentinel-2 imagery and a 30 m elevation model. Readers turn and tilt the glacier model, switch on elevation bands, then read the full proposal: objectives, method, timeline, budget, risks and the support requested. Navy and teal on white, serif headings, like a government project document.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=EB+Garamond:wght@500;600&family=Public+Sans:ital,wght@0,400;0,600;0,700;1,400&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;
--bg:light-dark(#ffffff,#0e1622);--ink:light-dark(#14243a,#e6edf3);--muted:light-dark(#4d5b6b,#a7b4c2);
--navy:light-dark(#1f3a5f,#9cc0e6);--teal:light-dark(#1d6f7a,#6cc3cc);--tint:light-dark(#eaf1f2,#16242f);
--line:light-dark(#d4dde3,#2a3a49);--ph:light-dark(#a1262b,#ff8f8f);--band:#14243a;--on:#1d6f7a;--mile:#c0841a}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16.5px/1.6 "Public Sans",system-ui,sans-serif;overflow-x:clip}}
h1,h2,h3{{font-family:"EB Garamond",Georgia,serif;line-height:1.08;font-weight:600}}
a{{color:var(--teal)}}
.scroll,pre{{overflow-x:auto}}.scroll a{{flex:none}}
html{{scroll-padding-top:72px;scroll-behavior:smooth}}
.ph{{color:var(--ph);font-weight:600}}
[hidden]{{display:none!important}}

/* header band with the model */
header{{background:var(--band);color:#eef3f7}}
.hero{{max-width:1320px;margin:0 auto;padding:28px 20px 22px;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.75fr);grid-template-areas:'intro viz' 'facts viz';grid-template-rows:auto 1fr;gap:0 28px;align-items:start}}
.intro{{grid-area:intro}}.facts{{grid-area:facts}}.viz{{grid-area:viz;background:var(--band);color:#eef3f7}}
.hero h1{{font-size:clamp(34px,4.2vw,50px);margin:6px 0 10px;color:#fff}}
.kick{{margin:0;font-size:14px;color:#9fd6db}}
.lead{{font-size:17px;color:#d5dee6;margin:0 0 18px}}
.figs{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px 18px;margin:0 0 18px;padding:16px 0;border-block:1px solid #2c4560}}
.figs b{{display:block;font:600 30px/1.05 "EB Garamond",Georgia,serif;color:#fff}}
.figs span{{font-size:13.5px;color:#b9c7d3}}
.ask{{font-size:15px;color:#d5dee6;margin:0}}
.ask strong{{color:#fff}}
#model{{position:relative;height:min(600px,64vh);min-height:340px;border-radius:6px;overflow:hidden;
background:radial-gradient(ellipse at 50% 35%,#29425f 0%,#14243a 75%)}}
#model canvas{{display:block;width:100%;height:100%;touch-action:none;cursor:grab}}
#model canvas:active{{cursor:grabbing}}
#load{{position:absolute;inset:0;display:grid;place-content:center;text-align:center;color:#d5dee6;font-size:15px;gap:10px}}
#load .bar{{width:220px;height:4px;background:#2c4560;border-radius:2px;overflow:hidden}}
#load .bar i{{display:block;height:100%;width:0;background:#9fd6db;transition:width .2s}}
.lab{{position:absolute;left:0;top:0;pointer-events:none;transform:translate(-50%,-100%);text-align:center;white-space:nowrap}}
.lab b{{display:block;font:600 17px/1.1 "EB Garamond",Georgia,serif;color:#fff;text-shadow:0 1px 3px #000,0 0 8px #000}}
.lab span{{display:block;font-size:12.5px;color:#dbe6ee;text-shadow:0 1px 3px #000}}
.lab em{{display:block;width:2px;height:26px;margin:3px auto 0;background:#fff;box-shadow:0 0 3px #000}}
.lab i{{display:block;width:12px;height:12px;margin:0 auto;border-radius:50%;background:#1d6f7a;border:2px solid #fff}}
.hide-labels .lab{{display:none}}
@media(max-width:600px){{.lab span{{display:none}}.lab b{{font-size:15px}}}}
.ctl{{display:flex;flex-wrap:wrap;gap:8px 10px;align-items:center;margin-top:12px}}
.ctl button,.ctl label{{font:600 14px "Public Sans",sans-serif;color:#eef3f7;background:#22385a;border:1px solid #3a5778;border-radius:5px;min-height:44px;padding:0 14px;cursor:pointer;display:inline-flex;align-items:center;gap:8px}}
.ctl button[aria-pressed=true]{{background:#1d6f7a;border-color:#6cc3cc}}
.ctl button:focus-visible,.ctl input:focus-visible{{outline:3px solid #9fd6db;outline-offset:2px}}
.ctl input[type=range]{{width:110px;accent-color:#6cc3cc}}
.seg{{display:inline-flex}}.seg button:first-child{{border-radius:5px 0 0 5px}}.seg button:last-child{{border-radius:0 5px 5px 0;margin-left:-1px}}
.legend{{display:none;flex-wrap:wrap;gap:4px 12px;margin-top:10px;font-size:13px;color:#d5dee6}}
.legend.show{{display:flex}}
.legend i{{display:inline-block;width:14px;height:14px;border-radius:2px;margin-right:5px;vertical-align:-2px;border:1px solid #0008}}
.credit{{font-size:13px;color:#9fb0c0;margin:10px 0 0}}
@media(max-width:900px){{.hero{{grid-template-columns:minmax(0,1fr);grid-template-areas:'intro' 'viz' 'facts';gap:0}}#model{{height:44vh}}.viz{{margin-bottom:22px}}}}

/* section links */
nav{{border-bottom:1px solid var(--line);background:var(--bg)}}
nav .scroll{{display:flex;gap:4px;max-width:1320px;margin:0 auto;padding:6px 14px}}
nav a{{text-decoration:none;color:var(--navy);font-size:14px;font-weight:600;padding:10px 10px;border-radius:4px;white-space:nowrap}}
nav a:hover,nav a:focus-visible{{background:var(--tint)}}
@media(min-width:901px){{nav{{position:sticky;top:0;z-index:5}}}}

/* document */
main{{max-width:1000px;margin:0 auto;padding:12px 20px 64px}}
.glance{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));gap:0 32px;margin:28px 0 8px;padding:0}}
.glance div{{border-bottom:1px solid var(--line);padding:10px 0}}
.glance dt{{font-size:13.5px;color:var(--muted)}}
.glance dd{{margin:2px 0 0;font-weight:600}}
.disc{{font-size:14px;color:var(--muted);font-style:italic}}
section{{padding-top:20px}}
h2{{font-size:clamp(28px,3.4vw,38px);color:var(--navy);margin:30px 0 12px;padding-top:18px;border-top:2px solid var(--navy)}}
h3{{font-size:23px;color:var(--teal);margin:26px 0 8px}}
p,li{{max-width:70ch}}
ul,ol{{padding-left:1.3em}}li{{margin:4px 0}}
.note{{font-size:14.5px;color:var(--muted);font-style:italic}}
.cap{{font-size:14px;color:var(--muted);font-style:italic;text-align:center;max-width:none;margin:6px auto 22px}}
.ref{{font-size:14.5px;padding-left:2.2em;text-indent:-2.2em;overflow-wrap:anywhere}}
.figlink{{background:var(--tint);border-left:4px solid var(--teal);padding:12px 16px;max-width:none}}
figure.arch{{margin:18px 0 0;background:#fff;border:1px solid var(--line);border-radius:6px;padding:12px}}
figure.arch img{{display:block;width:100%;height:auto;max-width:760px;margin:0 auto}}
.tw{{margin:14px 0 18px}}
table{{border-collapse:collapse;width:100%;font-size:14.5px;line-height:1.45}}
th{{background:#1f3a5f;color:#fff;text-align:left;font-weight:600;padding:8px 10px;vertical-align:bottom}}
td{{border-bottom:1px solid var(--line);padding:8px 10px;vertical-align:top}}
td.hl{{background:var(--tint);font-weight:600}}
table.tl{{min-width:620px}}
table.tl td.on{{background:var(--on)}}
table.tl td.mile{{background:var(--mile)}}
table.tl th:not(:first-child),table.tl td:not(:first-child){{width:8%;text-align:center;border-left:2px solid var(--bg)}}
footer{{border-top:1px solid var(--line);padding:22px 20px 40px;text-align:center;font-size:13.5px;color:var(--muted)}}
@media(max-width:600px){{table{{font-size:13.5px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px;border-bottom:1px solid var(--line)}}
.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start}}
.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal;color:var(--muted);font-size:12.5px}}
.stack td:empty{{display:none}}}}
@media(prefers-reduced-motion:reduce){{html{{scroll-behavior:auto}}#load .bar i{{transition:none}}}}
</style>
<script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script>
</head>
<body>
<header>
 <div class="hero">
  <div class="intro">
   <p class="kick">Phase-1 pilot proposal to the Government of Uttarakhand</p>
   <h1>Digital Twin of the Himalayas: A Climate Governor</h1>
  </div>
  <div class="facts">
   <p class="lead">A six-month pilot that links glacier, climate and river data for the Gangotri–Bhagirathi Basin into one working digital model, tests warming scenarios with a validated melt model and hands the platform to the Government.</p>
   <div class="figs">
    <div><b>₹9.8 lakh</b><span>requested (₹9,80,000)</span></div>
    <div><b>6 months</b><span>working demonstration in Month 3</span></div>
    <div><b>1 basin</b><span>Gangotri–Bhagirathi, Uttarkashi</span></div>
    <div><b>9 scenarios</b><span>warming of +1, +1.5 and +2 °C with three rainfall changes</span></div>
   </div>
   <p class="ask"><strong>Decision sought:</strong> approval in principle and sanction of ₹9,80,000, a nodal officer, and letters for data access. <a href="#support-requested" style="color:#9fd6db">All seven requests</a>.</p>
  </div>
  <div class="viz" id="twin3d">
   <div id="model" role="img" aria-label="Interactive 3D model of Gangotri Glacier and the upper Bhagirathi valley. Drag to rotate, scroll or pinch to zoom.">
    <div id="load"><span id="loadmsg">Loading the 3D model…</span><div class="bar"><i id="loadbar"></i></div></div>
   </div>
   <div class="ctl" id="ctl" hidden>
    <span class="seg"><button id="vSat" aria-pressed="true">Satellite</button><button id="vBand" aria-pressed="false">Elevation bands</button></span>
    <label for="ex">Height ×<output id="exv">1.6</output><input id="ex" type="range" min="1" max="3" step="0.1" value="1.6"></label>
    <button id="vLab" aria-pressed="true">Labels</button>
    <button id="vRot" aria-pressed="false">Rotate</button>
    <button id="vGlac">Look up the glacier</button>
    <button id="vReset">Reset view</button>
   </div>
   <div class="legend" id="legend"></div>
   <p class="credit">Gangotri Glacier from Gaumukh to the upper basin, about 29 × 26 km. Sentinel-2 image of 21 November 2024 on the Copernicus 30 m elevation model. Contains modified Copernicus Sentinel data (2024). Copernicus DEM GLO-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA. <a href="3d.html" style="color:#9fd6db">Open the model full screen</a>.</p>
  </div>
 </div>
</header>
<nav aria-label="Sections"><div class="scroll"><a href="#glance">At a glance</a>{navhtml}</div></nav>
<main>
<section id="glance">
<dl class="glance">{glance}</dl>
<p class="disc">This proposal requests support for a focused six-month pilot. Final scope and implementation are subject to data access, scientific review and government approval. Items in red are still to be filled in.</p>
</section>
{''.join(body)}
</main>
<footer>Digital Twin of the Himalayas: A Climate Governor. Phase-1 pilot proposal. {FOOT}</footer>
{SCRIPTS}
</body>
</html>
"""
open(os.path.join(SITE, "index.html"), "w").write(page)

# 3d.html: the model alone, filling the window (used full screen and inside the presentation)
css = page[page.index("<style>") + 7:page.index("</style>")]
viz = page[page.index('  <div class="viz" id="twin3d">'):page.index("</header>")]
viz = viz[:viz.rindex("</div>")]  # drop the closing tag of .hero
viz = viz.replace(' <a href="3d.html" style="color:#9fd6db">Open the model full screen</a>.', ' <a href="index.html" target="_top" style="color:#9fd6db">Read the proposal</a>.')
model_page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Gangotri Glacier: interactive 3D model</title>
<meta name="description" content="An interactive 3D model of Gangotri Glacier and the upper Bhagirathi valley in Uttarakhand, built from a Sentinel-2 satellite image and the Copernicus 30 m elevation model. Drag to turn and tilt it, zoom in, switch on 500 m elevation bands, change the height exaggeration or fly up the glacier from Gaumukh. Dark navy full-window terrain viewer.">
<link href="https://fonts.googleapis.com/css2?family=EB+Garamond:wght@500;600&family=Public+Sans:wght@400;600&display=swap" rel="stylesheet">
<style>{css}
html,body{{height:100%}}
body{{background:#14243a;color:#eef3f7}}
.viz{{height:100%;display:flex;flex-direction:column;padding:14px 18px 10px}}
#model{{flex:1;height:auto;min-height:260px}}
.credit{{margin-top:8px}}
</style>
</head>
<body>
{viz}
{SCRIPTS}
</body>
</html>
"""
open(os.path.join(SITE, "3d.html"), "w").write(model_page)
print("wrote", os.path.join(SITE, "index.html"), len(page), "chars;", len(nav), "sections")
