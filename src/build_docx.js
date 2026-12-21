// Build the Word version of the proposal from content.json (exported by build_proposal.py).
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType,
  AlignmentType, HeadingLevel, BorderStyle, LevelFormat, ImageRun, Footer, PageNumber,
  PositionalTab, PositionalTabAlignment, PositionalTabRelativeTo, PositionalTabLeader,
  PageBreak, TableLayoutType, VerticalAlign, TabStopType,
} = require("docx");

const [, , jsonPath, outPath] = process.argv;
const content = JSON.parse(fs.readFileSync(jsonPath, "utf8"));

const FONT = "Times New Roman";
const NAVY = "1F3A5F", TEAL = "1D6F7A", GRID = "B8C4D2", NOTE = "3A4A5C";
const PAGE_W = 11906, MARGIN = 1134;            // A4, 2 cm margins
const CONTENT_W = PAGE_W - 2 * MARGIN;          // 9638 DXA

// reportlab alignment codes -> Word
const ALIGN = { 0: AlignmentType.LEFT, 1: AlignmentType.CENTER, 2: AlignmentType.RIGHT, 4: AlignmentType.JUSTIFIED };

// Per-style formatting (sizes in points)
const STYLE = {
  body:    { size: 11, align: AlignmentType.JUSTIFIED, after: 120, line: 288 },
  note:    { size: 10, italics: true, color: NOTE, align: AlignmentType.JUSTIFIED, after: 120 },
  caption: { size: 10, italics: true, color: NOTE, align: AlignmentType.CENTER, before: 80, after: 160 },
  cn:      { size: 10, italics: true, color: NOTE, align: AlignmentType.CENTER, after: 120 },
  t:       { size: 26, bold: true, color: NAVY, align: AlignmentType.CENTER, before: 1800, after: 80 },
  t2:      { size: 18, bold: true, color: TEAL, align: AlignmentType.CENTER, after: 120 },
  t3:      { size: 13, color: "33475B", align: AlignmentType.CENTER, after: 600 },
  ref:     { size: 10, align: AlignmentType.LEFT, after: 80, hanging: 440 },
  cell:    { size: 10 }, cell_b: { size: 10, bold: true }, cell_h: { size: 10, bold: true, color: "FFFFFF" },
  cell_r:  { size: 10, align: AlignmentType.RIGHT }, cell_rb: { size: 10, bold: true, align: AlignmentType.RIGHT },
  cell_c:  { size: 10, align: AlignmentType.CENTER },
  bullet:  { size: 11, align: AlignmentType.JUSTIFIED, after: 40 },
};

function textRuns(p, base) {
  return p.runs.filter(r => r.t.length).map(r => new TextRun({
    text: r.t, font: FONT, size: Math.round((base.size || 11) * 2),
    bold: r.b || base.bold || false, italics: r.i || base.italics || false,
    color: r.c ? r.c.toUpperCase() : base.color,
  }));
}

function paragraph(p, extra = {}) {
  if (p.style === "h1" || p.style === "h2") {
    return new Paragraph({
      heading: p.style === "h1" ? HeadingLevel.HEADING_1 : HeadingLevel.HEADING_2,
      children: p.runs.map(r => new TextRun({ text: r.t })),
    });
  }
  const s = STYLE[p.style] || STYLE.body;
  const opts = {
    alignment: extra.alignment || s.align || ALIGN[p.align] || AlignmentType.LEFT,
    spacing: { before: s.before || 0, after: extra.after ?? (s.after ?? 0), line: s.line },
    children: textRuns(p, s),
    ...extra.para,
  };
  if (s.hanging) opts.indent = { left: s.hanging, hanging: s.hanging };
  return new Paragraph(opts);
}

// ---- lists: each numbered list gets its own numbering reference so it restarts at 1
const numberingConfigs = [{
  reference: "bullets",
  levels: [{ level: 0, format: LevelFormat.BULLET, text: "\u2022", alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 400, hanging: 260 } }, run: { font: FONT } } }],
}];
let numListCount = 0;

function list(node) {
  let ref = "bullets";
  if (node.ordered) {
    ref = `num${++numListCount}`;
    numberingConfigs.push({
      reference: ref,
      levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 440, hanging: 300 } }, run: { font: FONT } } }],
    });
  }
  return node.items.map((it, idx) => new Paragraph({
    numbering: { reference: ref, level: 0 },
    alignment: AlignmentType.JUSTIFIED,
    spacing: { after: idx === node.items.length - 1 ? 120 : 40, line: 276 },
    children: textRuns(it, STYLE.bullet),
  }));
}

// ---- tables
const border = { style: BorderStyle.SINGLE, size: 4, color: GRID };
const borders = { top: border, bottom: border, left: border, right: border, insideHorizontal: border, insideVertical: border };

function table(node) {
  const keep = node.rows.length <= 12;
  let widths = node.widths.map(w => Math.round(w * CONTENT_W));
  widths[widths.length - 1] += CONTENT_W - widths.reduce((a, b) => a + b, 0);
  const rows = node.rows.map((row, ri) => new TableRow({
    tableHeader: node.header && ri === 0,
    cantSplit: true,
    children: row.map((c, ci) => new TableCell({
      width: { size: widths[ci], type: WidthType.DXA },
      shading: c.fill ? { type: ShadingType.CLEAR, color: "auto", fill: c.fill } : undefined,
      margins: { top: 60, bottom: 60, left: 90, right: 90 },
      verticalAlign: VerticalAlign.TOP,
      children: [paragraph(c.p, { after: 0, para: { keepNext: keep && ri < node.rows.length - 1, keepLines: true } })],
    })),
  }));
  return new Table({
    width: { size: CONTENT_W, type: WidthType.DXA },
    columnWidths: widths,
    layout: TableLayoutType.FIXED,
    borders,
    rows,
  });
}

// ---- assemble body
const children = [];
for (const node of content) {
  switch (node.type) {
    case "para": children.push(paragraph(node)); break;
    case "list": children.push(...list(node)); break;
    case "table":
      children.push(table(node));
      children.push(new Paragraph({ spacing: { after: 100 }, children: [] }));
      break;
    case "image": {
      const pxW = Math.round(node.w * 96 / 72), pxH = Math.round(node.h * 96 / 72);
      children.push(new Paragraph({
        alignment: AlignmentType.CENTER, spacing: { before: 120 },
        children: [new ImageRun({ type: "png", data: fs.readFileSync(node.path),
          transformation: { width: pxW, height: pxH },
          altText: { title: "Architecture", description: "Nine-layer architecture and flow methodology", name: "Figure 1" } })],
      }));
      break;
    }
    case "pagebreak": children.push(new Paragraph({ children: [new PageBreak()] })); break;
    case "spacer": children.push(new Paragraph({ spacing: { before: Math.round(node.h * 20) }, children: [] })); break;
  }
}

const footer = new Footer({
  children: [new Paragraph({
    border: { top: { style: BorderStyle.SINGLE, size: 4, color: GRID, space: 4 } },
    tabStops: [{ type: TabStopType.RIGHT, position: CONTENT_W }],
    children: [
      new TextRun({ text: "Digital Twin of the Himalayas: A Climate Governor \u2014 Phase-1 Pilot Proposal", font: FONT, size: 18, color: "5A6B7D" }),
      new TextRun({ children: ["\tPage ", PageNumber.CURRENT], font: FONT, size: 18, color: "5A6B7D" }),
    ],
  })],
});

const doc = new Document({
  title: "Digital Twin of the Himalayas: A Climate Governor",
  description: "Phase-1 pilot proposal",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 32, bold: true, color: NAVY },
        paragraph: { spacing: { before: 280, after: 160 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 28, bold: true, color: TEAL },
        paragraph: { spacing: { before: 180, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: numberingConfigs },
  sections: [{
    properties: {
      titlePage: true,
      page: { size: { width: PAGE_W, height: 16838 },
              margin: { top: MARGIN, bottom: MARGIN + 100, left: MARGIN, right: MARGIN, footer: 567 } },
    },
    footers: { default: footer, first: new Footer({ children: [new Paragraph({ children: [] })] }) },
    children,
  }],
});

Packer.toBuffer(doc).then(buf => { fs.writeFileSync(outPath, buf); console.log("wrote", outPath); });
