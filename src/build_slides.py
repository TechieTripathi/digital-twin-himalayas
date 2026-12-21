"""Build a stand-alone HTML presentation from the deck's source files.

Usage: python3 build_slides.py <deck_dir> <out_dir>

<deck_dir> holds deck.json (title, slide order, fonts), deck.css, slides/<id>.html and img/.
The result, <out_dir>/index.html, needs no server-side code: arrow keys or the buttons move between
slides, N shows the speaker notes, F goes full screen. The live 3D model slide loads ../3d.html.
"""
import html, json, os, re, shutil, sys

DECK, OUT = sys.argv[1], sys.argv[2]
os.makedirs(os.path.join(OUT, "img"), exist_ok=True)

for f in os.listdir(os.path.join(DECK, "img")):
    shutil.copy(os.path.join(DECK, "img", f), os.path.join(OUT, "img", f))
shutil.copy(os.path.join(DECK, "deck.css"), os.path.join(OUT, "deck.css"))

# Lucide icons (ISC licence) used by the deck's <x-icon> elements
ICONS = {
    "Database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19A9 3 0 0 0 21 19V5"/><path d="M3 12A9 3 0 0 0 21 12"/>',
    "Lightbulb": '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>',
    "Search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "CheckCircle": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    "Warning": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    "Link": '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
}


def attrs(tag):
    return dict(re.findall(r'([\w-]+)="([^"]*)"', tag))


def icon(m):
    a = attrs(m.group(1))
    cls = f' class="{a["class"]}"' if "class" in a else ""
    st = f' style="{a["style"]}"' if "style" in a else ""
    return (f'<svg{cls}{st} viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS.get(a.get("name"), "")}</svg>')


def connector(m):
    a = attrs(m.group(1))
    cls = a.get("class", "")
    if "x1" in a:  # pin line between two points of its box, dot at the end
        x1, y1, x2, y2 = (a[k] for k in ("x1", "y1", "x2", "y2"))
        return (f'<svg class="{cls}" style="position:absolute;left:0;top:0;overflow:visible" width="1" height="1" aria-hidden="true">'
                f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="currentColor" stroke-width="3"/>'
                f'<circle cx="{x2}" cy="{y2}" r="7" fill="currentColor"/></svg>')
    # arrow between steps of a flow
    return (f'<svg class="{cls}" viewBox="0 0 64 28" height="28" fill="none" stroke="currentColor" stroke-width="3" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 14H56"/><path d="M46 5l10 9-10 9"/></svg>')


deck = json.load(open(os.path.join(DECK, "deck.json")))
order = deck["order"] + sorted(
    f[:-5] for f in os.listdir(os.path.join(DECK, "slides")) if f.endswith(".html") and f[:-5] not in deck["order"])
slides = []
for sid in order:
    s = open(os.path.join(DECK, "slides", sid + ".html")).read()
    s = re.sub(r"<x-icon([^>]*)></x-icon>", icon, s)
    s = re.sub(r"<x-connector([^>]*)></x-connector>", connector, s)
    slides.append(s.strip())

fonts = "\n".join(f'<link rel="stylesheet" href="{html.escape(f["href"])}">'
                  for f in deck.get("faces", {}).values() if "href" in f)
title = html.escape(deck.get("title", "Presentation"))

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
{fonts}
<link rel="stylesheet" href="deck.css">
<style>
html,body{{margin:0;height:100%;background:#0b1320;overflow:hidden;font-family:'Public Sans',Arial,sans-serif}}
#stage{{position:fixed;left:0;right:0;top:0;bottom:56px;overflow:hidden}}
body.fs #stage{{bottom:0}}
#deck{{position:absolute;left:0;top:0;width:1920px;height:1080px;transform-origin:0 0}}
#deck>section{{position:absolute;left:0;top:0;width:1920px;height:1080px;visibility:hidden;overflow:hidden}}
#deck>section.on{{visibility:visible}}
#deck aside{{display:none}}
#bar{{position:fixed;left:0;right:0;bottom:0;height:56px;display:flex;align-items:center;gap:8px;padding:0 12px;background:#14243a;color:#eef3f7;font-size:15px}}
body.fs #bar{{display:none}}
#bar button,#bar a{{font:600 14px 'Public Sans',Arial,sans-serif;color:#eef3f7;background:#22385a;border:1px solid #3a5778;border-radius:5px;height:40px;padding:0 14px;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center}}
#bar button[aria-pressed=true]{{background:#1d6f7a;border-color:#6cc3cc}}
#bar button:focus-visible,#bar a:focus-visible{{outline:3px solid #9fd6db;outline-offset:2px}}
#count{{min-width:70px;text-align:center}}
#bar .gap{{flex:1}}
#notes{{position:fixed;left:0;right:0;bottom:56px;max-height:32vh;overflow:auto;background:#0e1a2b;color:#e6edf3;border-top:2px solid #1d6f7a;padding:16px 22px;font-size:18px;line-height:1.55}}
#notes[hidden]{{display:none}}
@media(max-width:600px){{#bar .wide{{display:none}}}}
</style>
</head>
<body>
<div id="stage" aria-live="polite"><div id="deck">
{chr(10).join(slides)}
</div></div>
<div id="notes" hidden></div>
<div id="bar">
<button id="prev" aria-label="Previous slide">Previous</button>
<span id="count"></span>
<button id="next" aria-label="Next slide">Next</button>
<span class="gap"></span>
<button id="notesBtn" aria-pressed="false">Notes</button>
<button id="fsBtn" class="wide">Full screen</button>
<a href="../" class="wide">Proposal</a>
</div>
<script>
{{
  const deck = document.getElementById("deck"), stage = document.getElementById("stage");
  const S = [...deck.children], notes = document.getElementById("notes"), count = document.getElementById("count");
  let i = 0;
  const fit = () => {{
    const w = stage.clientWidth, h = stage.clientHeight, k = Math.min(w / 1920, h / 1080);
    deck.style.transform = `translate(${{(w - 1920 * k) / 2}}px, ${{(h - 1080 * k) / 2}}px) scale(${{k}})`;
  }};
  const show = n => {{
    i = Math.max(0, Math.min(S.length - 1, n));
    S.forEach((s, k) => s.classList.toggle("on", k === i));
    const f = S[i].querySelector("iframe[data-src]");
    if (f && !f.src) f.src = f.dataset.src;
    S.forEach((s, k) => s.querySelectorAll("iframe[src]").forEach(fr =>
      fr.contentWindow?.postMessage({{ twin: k === i ? "play" : "pause" }}, "*")));
    count.textContent = (i + 1) + " / " + S.length;
    const a = S[i].querySelector("aside");
    notes.textContent = a ? a.textContent.trim() : "No notes for this slide.";
    history.replaceState(null, "", "#slide-" + (i + 1));
  }};
  const fromHash = () => {{ const m = location.hash.match(/^#slide-(\\d+)$/); return m ? +m[1] - 1 : 0; }};
  document.getElementById("prev").onclick = () => show(i - 1);
  document.getElementById("next").onclick = () => show(i + 1);
  const nb = document.getElementById("notesBtn");
  const toggleNotes = () => {{ notes.hidden = !notes.hidden; nb.setAttribute("aria-pressed", !notes.hidden); }};
  nb.onclick = toggleNotes;
  const fs = () => {{
    if (document.fullscreenElement) document.exitFullscreen();
    else document.documentElement.requestFullscreen?.().catch(() => {{}});
  }};
  document.getElementById("fsBtn").onclick = fs;
  document.addEventListener("fullscreenchange", () => {{ document.body.classList.toggle("fs", !!document.fullscreenElement); fit(); }});
  addEventListener("keydown", e => {{
    if (e.target.closest && e.target.closest("input,textarea,select")) return;
    const k = e.key;
    if (["ArrowRight", "ArrowDown", "PageDown", " "].includes(k)) {{ e.preventDefault(); show(i + 1); }}
    else if (["ArrowLeft", "ArrowUp", "PageUp"].includes(k)) {{ e.preventDefault(); show(i - 1); }}
    else if (k === "Home") show(0);
    else if (k === "End") show(S.length - 1);
    else if (k === "n" || k === "N") toggleNotes();
    else if (k === "f" || k === "F") fs();
  }});
  let x0 = null;
  stage.addEventListener("touchstart", e => {{ x0 = e.touches[0].clientX; }}, {{ passive: true }});
  stage.addEventListener("touchend", e => {{
    if (x0 === null) return;
    const dx = e.changedTouches[0].clientX - x0; x0 = null;
    if (Math.abs(dx) > 50) show(i + (dx < 0 ? 1 : -1));
  }});
  addEventListener("hashchange", () => show(fromHash()));
  const ro = new ResizeObserver(fit); ro.observe(stage);
  fit(); show(fromHash());
}}
</script>
</body>
</html>
"""
open(os.path.join(OUT, "index.html"), "w").write(page)
print("wrote", os.path.join(OUT, "index.html"), len(slides), "slides")
