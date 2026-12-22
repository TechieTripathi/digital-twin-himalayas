# Digital Twin of the Himalayas: A Climate Governor

Phase-1 pilot proposal to the Government of Uttarakhand for a climate digital twin of the
Gangotri–Bhagirathi Basin, with an interactive 3D model of Gangotri Glacier built from real
satellite and elevation data.

The `site/` folder is a finished static website. It needs no server code and no build step to deploy.

| Page | What it is |
|---|---|
| `site/index.html` | The full proposal as a web page, with the interactive 3D model at the top |
| `site/3d.html` | The 3D model alone, filling the window |
| `site/slides/` | The presentation (13 slides). Arrow keys or swipe to move, **N** for speaker notes, **F** for full screen |
| `site/downloads/proposal.pdf` | The proposal as PDF |
| `site/downloads/proposal.docx` | The proposal as a Word file |
| `site/downloads/presentation.pptx` | The presentation as an editable PowerPoint file, with speaker notes |

## Preview locally

The 3D model loads its data with `fetch`, so open the site through a local server, not by double-clicking a file:

```bash
python3 -m http.server -d site 8000
# then open http://localhost:8000
```

## Deploy

### Cloudflare Pages (from GitHub)

1. Push this repository to GitHub.
2. In the Cloudflare dashboard, go to **Workers & Pages → Create → Pages → Connect to Git** and pick the repository.
3. Set **Build command** to empty (none) and **Build output directory** to `site`.
4. Deploy. Every push to the main branch redeploys.

### Cloudflare Workers (static assets, from your machine)

```bash
npx wrangler login
npx wrangler deploy        # uses wrangler.jsonc, serves ./site
```

### GitHub Pages

`.github/workflows/pages.yml` publishes `site/` on every push to `main`. Turn it on in
**Settings → Pages → Source: GitHub Actions**.

### Any other static host

Netlify, Vercel, S3 and nginx all work the same way: serve the `site/` folder as it is.
`site/_headers` holds cache rules for Cloudflare and Netlify; other hosts ignore it.

## Before you make it public

- The proposal still has placeholders, shown in red: proposing organisation, PI, Co-PI, nodal department and date.
  Fill them in at the top of `src/build_proposal.py` (the `P = {...}` block) and in `src/deck/slides/cover.html`
  and `src/deck/slides/ask.html`, then rebuild.
- A public URL can be found by search engines. To keep a draft out of search results, add
  `<meta name="robots" content="noindex">` to the pages, or put the site behind Cloudflare Access.

## Rebuild after changes

```bash
pip install -r src/requirements.txt    # reportlab, pillow
./build.sh                              # needs Python 3 and Node 18+; installs the Node packages on first run
```

`build.sh` regenerates everything in `site/` from `src/`:

| Source | Builds |
|---|---|
| `src/build_proposal.py` | PDF, plus a JSON export of the same content for the Word and web versions |
| `src/build_docx.js` | Word file, from the JSON export |
| `src/build_html.py` | `index.html` and `3d.html`, from the JSON export |
| `src/build_slides.py` | The presentation, from the slide files in `src/deck/` |
| `src/build_pptx.js` | The PowerPoint file (uses `src/apply_theme.js` for the theme colours) |
| `src/model/` | The 3D viewer (`model.js`) and its data, copied as is |

The proposal text lives in one place, `src/build_proposal.py`, so the PDF, Word file and web page always match.

### The presentation

`src/deck/` holds the slides: `deck.json` (title, slide order, fonts), `deck.css` (shared styles) and one
HTML file per slide in `slides/`, with pictures in `img/`. Each slide is drawn on a 1920 × 1080 canvas and
scaled to the window. Edit a slide file and rebuild. The live-model slide loads `3d.html` in a frame.

The PowerPoint file is drawn by `src/build_pptx.js`, which repeats the slide text and reads the speaker notes
from each slide's `<aside>`, so after changing wording in a slide file, change it in `build_pptx.js` too.
PowerPoint cannot run the 3D model, so slide 6 shows a screenshot (`src/deck/img/live_model.png`) with a
button that opens the live model; set `LIVE_URL` when building to point it at your own deployment.

### The 3D model data

`src/model/heights.json` (elevation in metres, one row per line, north first), `texture.jpg` and `bands.jpg`
were made by `src/figures/twin_export.py`, after `src/figures/twin_render.py` had picked the satellite scene.
Both scripts download open data from AWS, need `rasterio`, `numpy` and `matplotlib`, and only need to run again
for a different area or date. `src/figures/label_fig.py` draws the labels on the PDF figure.

## Credits and licences

- **Satellite image:** contains modified Copernicus Sentinel data (2024), scene S2B_44RLV_20241121_0_L2A.
- **Elevation:** Copernicus DEM GLO-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018,
  provided under COPERNICUS by the European Union and ESA.
- **Photos (Wikimedia Commons, CC BY-SA 4.0):** Bhagirathi peaks by schwiki; Gaumukh and Bhojbasa by
  ShekharRawat07. The licence requires the credit lines on the slides; keep them.
- **three.js r128** (`src/vendor/`, `site/vendor/`): MIT licence, see `src/vendor/three-LICENSE.txt`.
- **Tinos font** (`src/fonts/`, used for the PDF): SIL Open Font License 1.1.
- **Icons on the slides:** Lucide, ISC licence.
