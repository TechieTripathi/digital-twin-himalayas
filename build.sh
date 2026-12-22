#!/usr/bin/env bash
# Rebuild everything in site/ from src/. Needs Python 3 (reportlab, pillow) and Node 18+.
set -euo pipefail
cd "$(dirname "$0")"
rm -rf build site
mkdir -p build site/downloads site/vendor site/slides

echo "1/6 Proposal PDF"
python3 src/build_proposal.py site/downloads/proposal.pdf

echo "2/6 Content export (for Word and HTML)"
EXPORT_JSON="$PWD/build/content.json" python3 src/build_proposal.py build/export.pdf

echo "3/6 Word file"
[ -d src/node_modules/pptxgenjs ] || (cd src && npm install --no-audit --no-fund --silent)
node src/build_docx.js build/content.json site/downloads/proposal.docx

echo "4/6 Proposal web page and 3D model"
cp src/model/* site/
cp src/vendor/three.min.js src/vendor/OrbitControls.js site/vendor/
cp src/static/_headers site/
VENDOR=1 DOWNLOADS=1 python3 src/build_html.py build/content.json site

echo "5/6 Presentation"
python3 src/build_slides.py src/deck site/slides

echo "6/6 PowerPoint file"
node src/build_pptx.js src/deck site/downloads/presentation.pptx

echo "Done: open site/index.html through a local server, e.g.  python3 -m http.server -d site 8000"
