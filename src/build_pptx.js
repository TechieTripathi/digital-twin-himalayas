// Builds an editable PowerPoint version of the presentation.
//   node src/build_pptx.js src/deck site/downloads/presentation.pptx
// Slide text follows src/deck/slides/*.html; speaker notes are read from each slide's <aside>.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const sharp = require("sharp");
const { applyTheme } = require("./apply_theme.js");

const DECK = path.resolve(process.argv[2] || path.join(__dirname, "deck"));
const OUT = path.resolve(process.argv[3] || "presentation.pptx");
const LIVE_URL = process.env.LIVE_URL || "https://techietripathi.github.io/digital-twin-himalayas/3d.html";
const IMG = (f) => path.join(DECK, "img", f);

// Palette of the deck: ink, navy, paper, tint, teal, mint.
const THEME = {
  name: "Digital Twin of the Himalayas",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "14243A", lt1: "FFFFFF", dk2: "1F3A5F", lt2: "F7F5EF",
    accent1: "1D6F7A", accent2: "9FD6DB", accent3: "EAF1F2", accent4: "C9D3DD",
    accent5: "4A5568", accent6: "5F6B78", hlink: "1D6F7A", folHlink: "1F3A5F",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.title = "Digital Twin of the Himalayas: Phase-1 pilot";
pres.subject = "Proposal to the Government of Uttarakhand";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;
const INK = C.text1, NAVY = C.text2, PAPER = C.background2, WHITE = C.background1;
const TEAL = C.accent1, MINT = C.accent2, TINT = C.accent3, RULE = C.accent4, GREY = C.accent5, MUTED = C.accent6;
const SOFT_DARK = "C9D6E2"; // light text on the dark slides
const CARD = "FDFCF9";
const HEAD = "+mj-lt", BODY = "+mn-lt";

const X = 0.89, W = 11.55; // side margins as in the HTML deck (128 px of 1920)
const FOOT_Y = 6.88;

// ---- layouts -------------------------------------------------------------
function layout(name, bg, dark) {
  pres.defineSlideMaster({
    title: name,
    background: { color: bg },
    objects: [
      { placeholder: { options: { name: "eyebrow", type: "body", x: X, y: 0.62, w: W, h: 0.36,
          fontFace: BODY, fontSize: 12, bold: true, charSpacing: 2, color: dark ? MINT : TEAL, align: "left", valign: "top", margin: 0 },
        text: "SECTION" } },
      { placeholder: { options: { name: "title", type: "title", x: X, y: 0.98, w: W, h: 0.9,
          fontFace: HEAD, fontSize: 32, bold: true, color: dark ? PAPER : NAVY, align: "left", valign: "top", margin: 0 },
        text: "Slide title" } },
    ],
    slideNumber: { x: 11.64, y: FOOT_Y, w: 0.8, h: 0.32, fontFace: BODY, fontSize: 12,
      color: dark ? SOFT_DARK : MUTED, align: "right" },
  });
}
layout("Content", PAPER, false);
layout("Content tint", TINT, false);
layout("Content dark", INK, true);
pres.defineSlideMaster({ title: "Cover", background: { color: INK } });

// ---- helpers ---------------------------------------------------------------
const notesFor = (id) => {
  const html = fs.readFileSync(path.join(DECK, "slides", id + ".html"), "utf8");
  const m = html.match(/<aside>([\s\S]*?)<\/aside>/);
  return m ? m[1].replace(/\s+/g, " ").trim() : "";
};
function slide(master, id, eyebrow, title, section) {
  const s = pres.addSlide({ masterName: master, sectionTitle: section });
  s.addText(eyebrow.toUpperCase(), { placeholder: "eyebrow" });
  s.addText(title, { placeholder: "title" });
  s.addNotes(notesFor(id));
  return s;
}
// Rupee sign in the body font: Calibri has it, not every copy of Cambria does.
const rupee = (text, opts = {}) => text.split(/(₹)/).filter(Boolean)
  .map((t) => ({ text: t, options: t === "₹" ? { ...opts, fontFace: BODY } : { ...opts } }));
const tx = (s, text, o) => s.addText(text, { isTextBox: true, margin: 0, valign: "top", fontFace: BODY, ...o });
const foot = (s, text, dark) => tx(s, text, { x: X, y: FOOT_Y, w: 10.4, h: 0.32, fontSize: 10, color: dark ? SOFT_DARK : MUTED });
const card = (s, x, y, w, h, name, fill = CARD, line = RULE) => s.addShape(pres.shapes.ROUNDED_RECTANGLE,
  { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { color: line, width: 1.25 }, objectName: name });

const ICONS = {
  Database: '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19A9 3 0 0 0 21 19V5"/><path d="M3 12A9 3 0 0 0 21 12"/>',
  Search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  Lightbulb: '<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>',
  CheckCircle: '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
  Warning: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
};
async function icon(name) { // Lucide icon (ISC licence) as a 256 px PNG in teal
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 24 24" fill="none" stroke="#${HEX.accent1}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICONS[name]}</svg>`;
  return "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
}

async function build() {
  const S1 = "Why it matters", S2 = "What we propose", S3 = "Plan and cost", S4 = "Decision";
  pres.addSection({ title: S1 });

  // 1 Cover ------------------------------------------------------------------
  {
    const s = pres.addSlide({ masterName: "Cover", sectionTitle: S1 });
    s.addImage({ path: IMG("cover_peaks.jpg"), x: 6.667, y: 0, w: 6.667, h: 7.5,
      sizing: { type: "cover", w: 6.667, h: 7.5 }, altText: "Snow-covered Bhagirathi peaks rising above a dark valley in hazy light", objectName: "Cover photo" });
    tx(s, "PROPOSAL TO THE GOVERNMENT OF UTTARAKHAND", { x: X, y: 0.75, w: 5.4, h: 0.36, fontSize: 12, bold: true, charSpacing: 2, color: MINT });
    tx(s, "Digital Twin of the Himalayas", { x: X, y: 1.2, w: 5.4, h: 1.7, fontFace: HEAD, fontSize: 44, bold: true, color: PAPER, valign: "bottom", objectName: "Title" });
    tx(s, "A Climate Governor", { x: X, y: 3.0, w: 5.4, h: 0.6, fontFace: HEAD, fontSize: 30, italic: true, color: MINT });
    tx(s, "An AI-powered climate intelligence platform for Uttarakhand, starting with a focused Phase-1 pilot.",
      { x: X, y: 3.72, w: 5.2, h: 0.9, fontSize: 16, color: SOFT_DARK });
    s.addShape(pres.shapes.LINE, { x: X, y: 5.0, w: 5.3, h: 0, line: { color: "3A5272", width: 1 }, objectName: "Facts rule" });
    const facts = [["PILOT BASIN", "Gangotri–Bhagirathi", 2.6], ["DURATION", "6 months", 1.15], ["BUDGET", "₹9.8 lakh", 1.3]];
    let fx = X;
    for (const [k, v, w] of facts) {
      tx(s, k, { x: fx, y: 5.18, w, h: 0.3, fontSize: 11, bold: true, charSpacing: 1.5, color: MINT });
      tx(s, rupee(v, { fontFace: HEAD, fontSize: 18, bold: true, color: PAPER }), { x: fx, y: 5.48, w, h: 0.45 });
      fx += w + 0.12;
    }
    tx(s, "Proposed by [Name of proposing organisation] · [Month Year]", { x: X, y: 6.2, w: 5.4, h: 0.32, fontSize: 12, color: SOFT_DARK });
    tx(s, "Bhagirathi peaks. Photo: schwiki, CC BY-SA 4.0", { x: X, y: FOOT_Y, w: 5.4, h: 0.32, fontSize: 10, color: "9FB2C6" });
    s.addNotes(notesFor("cover"));
  }

  // 2 Evidence ----------------------------------------------------------------
  {
    const s = slide("Content", "evidence", "Why it matters", "The Himalaya is changing faster than before", S1);
    const stats = [
      ["65%", "faster glacier loss in 2011–2020 than in the decade before", "Hindu Kush Himalaya (regional) · ICIMOD, 2023"],
      ["+8.1%", "growth in the area of glacier lakes in Uttarakhand, 2013–2023", "Uttarakhand · J. Geol. Soc. India, 2025"],
      ["1.3–1.6 °C", "further warming projected for Uttarakhand by mid-century", "Uttarakhand · World Bank, 2023"],
    ];
    const cw = (W - 2 * 0.45) / 3;
    stats.forEach(([n, label, src], i) => {
      const x = X + i * (cw + 0.45);
      s.addShape(pres.shapes.LINE, { x, y: 1.95, w: cw, h: 0, line: { color: TEAL, width: 2.25 }, objectName: `Stat ${i + 1} rule` });
      tx(s, n, { x, y: 2.08, w: cw, h: 0.75, fontFace: HEAD, fontSize: 44, bold: true, color: NAVY, objectName: `Stat ${i + 1}` });
      tx(s, label, { x, y: 2.9, w: cw, h: 0.62, fontSize: 15, color: INK });
      tx(s, src, { x, y: 3.58, w: cw, h: 0.3, fontSize: 11, bold: true, color: TEAL });
    });
    s.addImage({ path: IMG("gaumukh.jpg"), x: X, y: 4.12, w: W, h: 2.5, sizing: { type: "cover", w: W, h: 2.5 },
      altText: "The ice face of Gaumukh, the snout of Gangotri Glacier, with the Bhagirathi River flowing out over boulders", objectName: "Gaumukh photo" });
    foot(s, "Gaumukh, snout of Gangotri Glacier. Photo: ShekharRawat07, CC BY-SA 4.0, Wikimedia Commons.");
  }

  // 3 Problem -----------------------------------------------------------------
  {
    const s = slide("Content tint", "problem", "The problem", "The information exists, but it is scattered", S1);
    const cards = [
      ["Database", "Connected systems, separate data", "Glaciers, snow, rainfall and rivers affect each other, but their data sit with different agencies, in different formats."],
      ["Search", "No single basin view", "Officials cannot see, in one place, how a glacier, its climate and the river below have changed together."],
      ["Lightbulb", "No way to ask “what if?”", "There are few tools to explore how warming may change the snow and ice melt that feeds the rivers."],
    ];
    const cw = (W - 2 * 0.4) / 3;
    for (const [i, [ic, h, t]] of cards.entries()) {
      const x = X + i * (cw + 0.4);
      card(s, x, 2.15, cw, 3.9, `Card ${i + 1}`);
      s.addImage({ data: await icon(ic), x: x + 0.35, y: 2.45, w: 0.48, h: 0.48, altText: h, objectName: `Icon ${i + 1}` });
      tx(s, h, { x: x + 0.35, y: 3.15, w: cw - 0.7, h: 0.7, fontSize: 18, bold: true, color: NAVY });
      tx(s, t, { x: x + 0.35, y: 3.95, w: cw - 0.7, h: 1.9, fontSize: 15, color: GREY, lineSpacingMultiple: 1.1 });
    }
  }

  // 4 Idea --------------------------------------------------------------------
  pres.addSection({ title: S2 });
  function flow(s, steps, y, h, titleSize, textSize, textTop = 1.2) {
    const gap = 0.42, sw = (W - gap * (steps.length - 1)) / steps.length;
    steps.forEach(([n, t, d, key], i) => {
      const x = X + i * (sw + gap);
      card(s, x, y, sw, h, `Step ${n}`, key ? HEX.accent1 : CARD, key ? HEX.accent1 : RULE);
      tx(s, n, { x: x + 0.25, y: y + 0.28, w: sw - 0.5, h: 0.3, fontSize: 12, bold: true, charSpacing: 1.5, color: key ? PAPER : TEAL });
      tx(s, t, { x: x + 0.25, y: y + 0.6, w: sw - 0.5, h: textTop - 0.65, fontFace: HEAD, fontSize: titleSize, bold: true, color: key ? PAPER : NAVY });
      tx(s, d, { x: x + 0.25, y: y + textTop, w: sw - 0.5, h: h - textTop - 0.2, fontSize: textSize, color: key ? "EEF6F7" : GREY, lineSpacingMultiple: 1.1 });
      if (i < steps.length - 1)
        s.addShape(pres.shapes.LINE, { x: x + sw + 0.07, y: y + h / 2, w: gap - 0.14, h: 0,
          line: { color: TEAL, width: 2, endArrowType: "triangle" }, objectName: `Arrow ${i + 1}` });
    });
  }
  {
    const s = slide("Content", "idea", "What we propose", "One digital model of one river basin", S2);
    flow(s, [
      ["01", "Observe", "Satellite images, climate records, river data and a few field sensors in one place."],
      ["02", "Analyse", "AI and established scientific methods map glaciers, snow and climate trends."],
      ["03", "Simulate", "A validated melt model tests what warming could do to the basin."],
      ["04", "Support decisions", "Maps, indicators and reports for departments, with the accuracy of every result stated.", true],
    ], 2.15, 3.3, 22, 16, 1.5);
    tx(s, "A digital twin is more than a dashboard: it keeps an updated model of the real basin, links observations to science, and can test “what if?”.",
      { x: X, y: 5.75, w: W - 0.9, h: 0.85, fontSize: 16, color: GREY });
  }

  // 5 Twin --------------------------------------------------------------------
  {
    const s = slide("Content", "twin", "A first look", "Gangotri Glacier as a digital model", S2);
    const fx = X, fy = 2.0, fw = 6.94, fh = 4.26; // 1000 x 614 px figure of the HTML deck
    s.addImage({ path: IMG("twin_3d.png"), x: fx, y: fy, w: fw, h: fh, sizing: { type: "contain", w: fw, h: fh },
      altText: "3D view of Gangotri Glacier and the surrounding peaks, made from a Sentinel-2 satellite image draped over Copernicus elevation data", objectName: "3D glacier view" });
    const px = (v) => v / 144;
    const pin = (label, left, top, x1, y1, x2, y2, n) => {
      s.addShape(pres.shapes.LINE, { x: fx + px(x1), y: fy + px(y1), w: px(x2 - x1), h: px(y2 - y1),
        line: { color: TEAL, width: 2, endArrowType: "oval" }, objectName: `Pin ${n} line` });
      tx(s, label, { x: fx + px(left), y: fy + px(top), w: 1.75, h: 0.34, fontSize: 12, bold: true, color: NAVY,
        fill: { color: HEX.lt2 }, line: { color: TEAL, width: 1.5 }, margin: [3, 8, 3, 8], valign: "middle", objectName: `Pin ${n}` });
    };
    pin("Gaumukh (snout)", 500, 8, 500, 33, 437, 76, 1);
    pin("Gangotri Glacier", 80, 200, 332, 220, 377, 248, 2);
    const facts = [
      ["Real satellite image", "Sentinel-2, taken on 21 November 2024, after the monsoon."],
      ["Real terrain", "Copernicus 30 m elevation model, from about 3,300 m to 7,070 m."],
      ["Free, open data", "Built only from free data, the same sources the pilot will use, before any funding."],
    ];
    facts.forEach(([h, t], i) => {
      tx(s, h, { x: 8.3, y: 2.15 + i * 1.32, w: 4.14, h: 0.38, fontSize: 17, bold: true, color: NAVY });
      tx(s, t, { x: 8.3, y: 2.55 + i * 1.32, w: 4.14, h: 0.8, fontSize: 14, color: GREY });
    });
    foot(s, "Contains modified Copernicus Sentinel data (2024) and Copernicus DEM GLO-30 (ESA / EU). Height exaggerated 1.6×.");
  }

  // 6 Live model ----------------------------------------------------------------
  {
    const s = pres.addSlide({ masterName: "Content dark", sectionTitle: S2 });
    s.addText("LIVE MODEL", { placeholder: "eyebrow" });
    s.addText("Turn the glacier yourself", { placeholder: "title" });
    const iw = 8.85, ih = iw * 835 / 1720, ix = (13.333 - iw) / 2;
    s.addImage({ path: IMG("live_model.png"), x: ix, y: 1.95, w: iw, h: ih, hyperlink: { url: LIVE_URL, tooltip: "Open the live 3D model" },
      altText: "The interactive 3D model of Gangotri Glacier in elevation-band view, with its controls: Satellite, Elevation bands, Height, Labels, Rotate, Look up the glacier and Reset view", objectName: "Live model screenshot" });
    const by = 1.95 + ih + 0.25;
    s.addText("Open the live 3D model  →", { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.08, x: ix, y: by, w: 3.1, h: 0.5,
      fill: { color: HEX.accent1 }, line: { color: HEX.accent2, width: 1 }, fontFace: BODY, fontSize: 15, bold: true, color: PAPER,
      align: "center", valign: "middle", margin: 0, hyperlink: { url: LIVE_URL, tooltip: "Opens in a web browser" }, objectName: "Live model button" });
    tx(s, [
      { text: LIVE_URL.replace(/^https:\/\//, ""), options: { hyperlink: { url: LIVE_URL }, color: MINT, breakLine: true } },
      { text: "Opens in a web browser; needs an internet connection.", options: { color: SOFT_DARK } },
    ], { x: ix + 3.35, y: by - 0.02, w: iw - 3.35, h: 0.6, fontSize: 12 });
    s.addNotes("Click the button (or the picture) to open the live model in a browser. " + notesFor("48fcc4e9"));
  }

  // 7 Pilot -------------------------------------------------------------------
  {
    const s = slide("Content", "pilot", "The pilot", "Gangotri–Bhagirathi Basin, Uttarkashi", S2);
    tx(s, "Glacier, snow, river and settlements in one connected system, with existing field research to check our results.",
      { x: X, y: 1.95, w: 6.95, h: 0.8, fontSize: 16, color: GREY });
    const comps = [
      ["1 · Glacier and snow", "Glacier outlines and snow-cover maps from 2000 to 2025."],
      ["2 · Climate", "Temperature and rainfall trends by elevation, 1981–2025."],
      ["3 · River and water", "Available river records plus three to four field sensors."],
      ["4 · Digital twin", "An interactive map dashboard with warming scenarios."],
    ];
    const cw = (6.95 - 0.3) / 2, ch = 1.6;
    comps.forEach(([h, t], i) => {
      const x = X + (i % 2) * (cw + 0.3), y = 2.95 + Math.floor(i / 2) * (ch + 0.3);
      card(s, x, y, cw, ch, `Component ${i + 1}`);
      tx(s, h, { x: x + 0.25, y: y + 0.22, w: cw - 0.5, h: 0.36, fontSize: 16, bold: true, color: NAVY });
      tx(s, t, { x: x + 0.25, y: y + 0.65, w: cw - 0.5, h: 0.85, fontSize: 14, color: GREY });
    });
    s.addImage({ path: IMG("bhojbasa.jpg"), x: 8.28, y: 1.95, w: 4.16, h: 3.6, sizing: { type: "cover", w: 4.16, h: 3.6 },
      altText: "Bhojbasa camp buildings in the upper Bhagirathi valley, with snow peaks and clouds beyond", objectName: "Bhojbasa photo" });
    tx(s, "Bhojbasa, upper Bhagirathi valley. Photo: ShekharRawat07, CC BY-SA 4.0, Wikimedia Commons.",
      { x: 8.28, y: 5.65, w: 4.16, h: 0.5, fontSize: 10, color: MUTED });
  }

  // 8 Scenarios ---------------------------------------------------------------
  {
    const s = slide("Content tint", "scenarios", "Climate scenarios", "Asking “what if the basin warms?”", S2);
    s.addImage({ path: IMG("twin_bands.jpg"), x: X, y: 1.95, w: 4.44, h: 3.68, sizing: { type: "cover", w: 4.44, h: 3.68 },
      altText: "Satellite map of the Gangotri Glacier area with coloured 500-metre elevation bands from 3,500 to 7,000 metres", objectName: "Elevation band map" });
    const bands = ["C6E9B4", "85CFBA", "4AB9C3", "2498C1", "216BAE", "24419A", "13266F"];
    const bw = 4.44 / bands.length;
    bands.forEach((c, i) => s.addShape(pres.shapes.RECTANGLE, { x: X + i * bw, y: 5.72, w: bw, h: 0.14, fill: { color: c }, line: { color: c, width: 0 }, objectName: `Legend ${i + 1}` }));
    tx(s, "3,500 m", { x: X, y: 5.92, w: 1.0, h: 0.28, fontSize: 10, color: MUTED });
    tx(s, "Elevation bands, 500 m each", { x: X + 1.0, y: 5.92, w: 2.44, h: 0.28, fontSize: 10, color: MUTED, align: "center" });
    tx(s, "7,000 m", { x: X + 3.44, y: 5.92, w: 1.0, h: 0.28, fontSize: 10, color: MUTED, align: "right" });
    const blocks = [
      ["Inputs", "Nine scenarios: temperature +1.0, +1.5 or +2.0 °C, combined with rainfall −10%, no change or +10%."],
      ["Model", "A degree-day melt model runs for each elevation band on the map, calibrated on observed snow cover and river records."],
      ["Outputs", "How long snow lasts, and when and how much melt reaches the river, with uncertainty ranges. “What if” answers, not forecasts."],
    ];
    blocks.forEach(([h, t], i) => {
      tx(s, h, { x: 5.78, y: 1.95 + i * 1.38, w: 6.66, h: 0.38, fontSize: 17, bold: true, color: NAVY });
      tx(s, t, { x: 5.78, y: 2.35 + i * 1.38, w: 6.66, h: 0.9, fontSize: 15, color: GREY });
    });
    foot(s, "Map: Copernicus Sentinel-2 image (21 Nov 2024) with elevation bands from Copernicus DEM GLO-30.");
  }

  // 9 How it works ------------------------------------------------------------
  {
    const s = slide("Content", "how", "How it works", "From raw data to decisions, with checks built in", S2);
    flow(s, [
      ["01", "Collect", "Satellite, climate, river and GIS data; field sensors."],
      ["02", "Check", "Quality checks, sources, licences and one common map grid.", true],
      ["03", "Analyse", "AI mapping, climate statistics and the melt model."],
      ["04", "Validate", "Accuracy against field and reference data; expert review.", true],
      ["05", "Share", "Dashboard, reports and secure access for departments."],
    ], 2.15, 3.0, 20, 14);
    tx(s, "Feedback loop: new observations update the data and the models are checked again.",
      { x: X, y: 5.45, w: W, h: 0.5, fontSize: 14, color: NAVY, align: "center", valign: "middle",
        line: { color: TEAL, width: 1.5, dashType: "dash" }, objectName: "Feedback loop" });
    tx(s, "Shaded steps (Check and Validate) make every result traceable and state how accurate it is.",
      { x: X, y: 6.15, w: W, h: 0.45, fontSize: 16, color: GREY });
  }

  // 10 Timeline ---------------------------------------------------------------
  pres.addSection({ title: S3 });
  {
    const s = slide("Content", "timeline", "Plan", "Six months, with a working demonstration by Month 3", S3);
    const months = [
      ["Month 1", "", "Pilot boundary, data plan and data-access requests."],
      ["Month 2", "", "Dataset register complete; core data acquired."],
      ["Month 3", "Demonstration", "First working demo: one glacier’s change, one climate trend, one river layer."],
      ["Month 4", "", "Glacier, snow and climate results, with accuracy checked."],
      ["Month 5", "", "Full prototype with scenarios; field sensor data added."],
      ["Month 6", "Handover", "Validation report, staff training, handover and final report."],
    ];
    const gap = 0.25, mw = (W - gap * 5) / 6;
    months.forEach(([m, tag, what], i) => {
      const x = X + i * (mw + gap);
      s.addShape(pres.shapes.LINE, { x, y: 2.05, w: mw, h: 0, line: { color: tag ? TEAL : RULE, width: 4.5 }, objectName: `${m} rule` });
      tx(s, m, { x, y: 2.2, w: mw, h: 0.42, fontFace: HEAD, fontSize: 20, bold: true, color: NAVY });
      if (tag) tx(s, tag, { x, y: 2.64, w: mw, h: 0.3, fontSize: 12, bold: true, color: TEAL });
      tx(s, what, { x, y: 3.0, w: mw, h: 2.3, fontSize: 16, color: GREY, lineSpacingMultiple: 1.05 });
    });
    tx(s, "Review meetings with the nodal department at Month 3 and Month 6. High-altitude field work is planned for the May–October season.",
      { x: X, y: 5.5, w: W, h: 0.85, fontSize: 16, color: GREY });
  }

  // 11 Budget: native chart ---------------------------------------------------------
  {
    const s = slide("Content tint", "budget", "Cost", "₹9.8 lakh, spent mainly on people and field work", S3);
    const lines = [
      ["Project staff (2, under the PI)", 360000], ["Field instruments", 140000], ["Computing and cloud", 120000],
      ["Field travel and validation", 110000], ["Data and software", 60000], ["Expert review and workshop", 60000],
      ["Contingency", 50000], ["Training and documentation", 40000], ["Institutional overhead", 40000],
    ];
    s.addChart(pres.charts.BAR, [{ name: "Amount (₹)", labels: lines.map((l) => l[0]), values: lines.map((l) => l[1]) }], {
      x: X - 0.1, y: 1.85, w: W + 0.1, h: 4.05, barDir: "bar", catAxisOrientation: "maxMin", barGapWidthPct: 45,
      chartColors: [HEX.accent1], showLegend: false, showTitle: false,
      showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '[>=100000]"₹"##\\,##\\,##0;"₹"##,##0', dataLabelFontSize: 14,
      dataLabelColor: HEX.dk2, dataLabelFontBold: true, dataLabelFontFace: "+mn-lt",
      catAxisLabelColor: HEX.dk1, catAxisLabelFontSize: 14, catAxisLabelFontFace: "+mn-lt", catAxisLineShow: false,
      valAxisHidden: true, valAxisMaxVal: 430000, valAxisMinVal: 0, valGridLine: { style: "none" }, catGridLine: { style: "none" },
      altText: "Bar chart of the budget lines", objectName: "Budget chart",
    });
    s.addShape(pres.shapes.LINE, { x: X, y: 5.98, w: W, h: 0, line: { color: RULE, width: 1 }, objectName: "Total rule" });
    tx(s, "Total", { x: X, y: 6.12, w: 1.2, h: 0.5, fontSize: 16, bold: true, color: INK, valign: "middle" });
    tx(s, "₹9,80,000", { x: 2.1, y: 6.08, w: 2.5, h: 0.58, fontSize: 28, bold: true, color: NAVY, valign: "middle", objectName: "Total amount" });
    tx(s, "Satellite imagery and most climate data are free, so no money is spent on buying data.",
      { x: 4.75, y: 6.12, w: 6.6, h: 0.5, fontSize: 12, color: GREY, valign: "middle" });
  }

  // 12 Scope ------------------------------------------------------------------
  pres.addSection({ title: S4 });
  {
    const s = slide("Content", "scope", "Clear limits", "What the pilot will and will not do", S4);
    const cols = [
      ["CheckCircle", "The pilot will", ["Map glacier and snow change since 2000", "Show climate trends by elevation", "Bring river records into one platform",
        "Test warming scenarios, with uncertainty", "State the accuracy of every result", "Hand over code, data and staff training"]],
      ["Warning", "The pilot will not", ["Issue disaster, flood or landslide warnings", "Replace the work of IMD, CWC or USDMA",
        "Measure glacier mass loss directly", "Cover the whole state in Phase 1"]],
    ];
    const cw = (W - 0.45) / 2;
    for (const [i, [ic, h, items]] of cols.entries()) {
      const x = X + i * (cw + 0.45);
      card(s, x, 1.95, cw, 4.0, `Column ${i + 1}`);
      s.addImage({ data: await icon(ic), x: x + 0.35, y: 2.25, w: 0.45, h: 0.45, altText: h, objectName: `Icon ${h}` });
      tx(s, h, { x: x + 0.95, y: 2.25, w: cw - 1.3, h: 0.45, fontSize: 20, bold: true, color: NAVY, valign: "middle" });
      tx(s, items.map((t, j) => ({ text: t, options: { bullet: { indent: 18 }, breakLine: j < items.length - 1, paraSpaceAfter: 8 } })),
        { x: x + 0.35, y: 2.95, w: cw - 0.7, h: 3.4, fontSize: 16, color: GREY });
    }
  }

  // 13 Ask --------------------------------------------------------------------
  {
    const s = slide("Content dark", "ask", "Our request", "Approve a six-month, ₹9.8 lakh pilot", S4);
    const asks = [
      "Approval in principle for the pilot in the Gangotri–Bhagirathi Basin",
      "Sanction of ₹9,80,000, subject to government procedures",
      "A nodal department and officer for coordination and review",
      "Letters for data access from USAC, CWC, IMD and other agencies",
      "Permission for field visits and small sensors, including in Gangotri National Park",
    ];
    asks.forEach((t, i) => {
      const y = 2.05 + i * 0.74;
      s.addText(String(i + 1), { shape: pres.shapes.OVAL, x: X, y, w: 0.5, h: 0.5, fill: { color: HEX.accent1 }, line: { color: HEX.accent1, width: 0 },
        fontFace: BODY, fontSize: 16, bold: true, color: PAPER, align: "center", valign: "middle", margin: 0, objectName: `Request ${i + 1} number` });
      tx(s, t, { x: X + 0.75, y: y - 0.02, w: 10.6, h: 0.54, fontSize: 19, color: "E2EAF1", valign: "middle" });
    });
    tx(s, "PI: [Name, designation] · Co-PI: [Name, designation] · [Name of proposing organisation]",
      { x: X, y: 6.15, w: 10.4, h: 0.36, fontSize: 13, color: SOFT_DARK });
  }

  fs.mkdirSync(path.dirname(OUT), { recursive: true });
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("Wrote", OUT);
}

build().catch((e) => { console.error(e); process.exit(1); });
