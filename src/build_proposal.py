"""Build the Digital Twin of the Himalayas proposal PDF (v2) with ReportLab."""
import os, sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table,
                                TableStyle, PageBreak, KeepTogether, ListFlowable, ListItem, Image)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon, Group

OUT = sys.argv[1]

# ---------------------------------------------------------------- fonts
# Tinos is metrically identical to Times New Roman and contains the rupee sign.
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts") + os.sep  # bundled Tinos (SIL OFL 1.1)
pdfmetrics.registerFont(TTFont("Serif", FD + "Tinos-Regular.ttf"))
pdfmetrics.registerFont(TTFont("Serif-B", FD + "Tinos-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Serif-I", FD + "Tinos-Italic.ttf"))
pdfmetrics.registerFont(TTFont("Serif-BI", FD + "Tinos-BoldItalic.ttf"))
pdfmetrics.registerFontFamily("Serif", normal="Serif", bold="Serif-B", italic="Serif-I", boldItalic="Serif-BI")

# ---------------------------------------------------------------- proposer details
P = {
    "org": "Generx Solutions Pvt. Ltd., Dehradun, Uttarakhand",
    "pi": "Pragyananda Sahoo, Co-Founder &amp; Chief Technology Officer, Generx Solutions Pvt. Ltd.",
    "copi1": "Vishnu Tripathi, Founder &amp; Chief Executive Officer, Generx Solutions Pvt. Ltd.",
    "copi2": "Prof. (Dr.) Neel Mani, Professor, Department of Computer Science &amp; Engineering, "
             "Swami Rama Himalayan University (SRHU), Dehradun",
    "experience": "The PI and the first Co-PI hold Master's degrees in Computer Applications (Data Science) and work "
                  "in artificial intelligence, machine learning, explainable AI and predictive modelling at Generx "
                  "Solutions, a Dehradun technology startup. Prof. (Dr.) Neel Mani (PhD, Dublin City University; "
                  "post-doctoral research, University College Dublin) is with the Center for Artificial Intelligence "
                  "Research at SRHU and has 22 years of research experience in machine and deep learning, generative AI, "
                  "adaptive computing and natural language processing. Glaciology and hydrology expertise will be drawn "
                  "from the institutions listed in Section 14.2 for review and validation.",
    "dept": "Uttarakhand State Council for Science and Technology (UCOST)",
    "date": "December 2026",
}

def ph(s):
    """Placeholder text, shown in dark red so it is easy to find and replace."""
    return f'<font color="#A1262B">{s}</font>'

BUDGET_TOTAL = 1280000

def inr(n):
    s = str(int(n))
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts) + "," + tail

# ---------------------------------------------------------------- styles
NAVY = colors.HexColor("#1F3A5F")
TEAL = colors.HexColor("#1D6F7A")
LIGHT = colors.HexColor("#EEF3F8")
GRID = colors.HexColor("#B8C4D2")

body = ParagraphStyle("body", fontName="Serif", fontSize=11, leading=15, alignment=TA_JUSTIFY, spaceAfter=6)
body_l = ParagraphStyle("body_l", parent=body, alignment=TA_LEFT)
h1 = ParagraphStyle("h1", fontName="Serif-B", fontSize=16, leading=20, textColor=NAVY, spaceBefore=12, spaceAfter=8, keepWithNext=1)
h2 = ParagraphStyle("h2", fontName="Serif-B", fontSize=14, leading=18, textColor=TEAL, spaceBefore=8, spaceAfter=5, keepWithNext=1)
cell = ParagraphStyle("cell", fontName="Serif", fontSize=10, leading=12.5)
cell_b = ParagraphStyle("cell_b", parent=cell, fontName="Serif-B")
cell_h = ParagraphStyle("cell_h", parent=cell, fontName="Serif-B", textColor=colors.white)
cell_r = ParagraphStyle("cell_r", parent=cell, alignment=2)
cell_rb = ParagraphStyle("cell_rb", parent=cell_r, fontName="Serif-B")
cell_c = ParagraphStyle("cell_c", parent=cell, alignment=TA_CENTER)
note = ParagraphStyle("note", parent=body, fontName="Serif-I", fontSize=10, leading=13, textColor=colors.HexColor("#3A4A5C"))
caption = ParagraphStyle("caption", parent=note, alignment=TA_CENTER, spaceBefore=4)
bullet_style = ParagraphStyle("bullet", parent=body, spaceAfter=2)

def p(t, s=body):
    return Paragraph(t, s)

def bullets(items, style=bullet_style):
    return ListFlowable([ListItem(Paragraph(i, style), leftIndent=14, value="\u2022") for i in items],
                        bulletType="bullet", start="\u2022", leftIndent=14, bulletFontName="Serif",
                        bulletFontSize=11, spaceAfter=6)

def numbered(items):
    return ListFlowable([ListItem(Paragraph(i, bullet_style), leftIndent=18) for i in items],
                        bulletType="1", bulletFormat="%s.", leftIndent=18, bulletFontName="Serif",
                        bulletFontSize=11, spaceAfter=6)

W = A4[0] - 4 * cm  # usable width

def table(rows, widths, header=True, zebra=False, extra=None):
    data = []
    for r_i, row in enumerate(rows):
        out = []
        for c in row:
            if isinstance(c, str):
                out.append(Paragraph(c, cell_h if (header and r_i == 0) else cell))
            else:
                out.append(c)
        data.append(out)
    t = Table(data, colWidths=[w * W for w in widths], repeatRows=1 if header else 0, hAlign="LEFT")
    st = [("GRID", (0, 0), (-1, -1), 0.5, GRID),
          ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
          ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    if zebra:
        for i in range(1 if header else 0, len(rows)):
            if i % 2 == 0:
                st.append(("BACKGROUND", (0, i), (-1, i), LIGHT))
    if extra:
        st += extra
    t.setStyle(TableStyle(st))
    return t

def labelled(label, text):
    return p(f"<b>{label}</b> {text}")

# ---------------------------------------------------------------- architecture diagram
def arrow_down(g, x, y1, y2, col=NAVY):
    g.add(Line(x, y1, x, y2 + 5, strokeColor=col, strokeWidth=1.4))
    g.add(Polygon([x - 4, y2 + 6, x + 4, y2 + 6, x, y2], fillColor=col, strokeColor=col))

def fit_font(text, font, size, maxw):
    while stringWidth(text, font, size) > maxw and size > 6.5:
        size -= 0.25
    return size

def architecture():
    layers = [
        ("1. DATA SOURCES", "Satellite imagery \u00b7 Climate and weather data \u00b7 River and water records \u00b7 GIS layers \u00b7 Field sensors", "core"),
        ("2. DATA INGESTION AND INTEGRATION", "APIs \u00b7 Scheduled downloads \u00b7 Sensor data feeds \u00b7 Connectors to government portals", "core"),
        ("3. DATA QUALITY AND GOVERNANCE", "Validation \u00b7 Missing-data checks \u00b7 Metadata catalogue \u00b7 Licences and permissions \u00b7 Common coordinates and time", "added"),
        ("4. DATA STORAGE AND MANAGEMENT", "PostGIS database \u00b7 Raster and object storage \u00b7 Time-series store \u00b7 Dataset versions", "core"),
        ("5. PROCESSING AND ANALYTICS", "Satellite pre-processing \u00b7 GIS processing \u00b7 Climate statistics \u00b7 Hydrological analysis", "core"),
        ("6. AI AND SCIENTIFIC MODELS", "Glacier and snow mapping \u00b7 Climate trends and anomalies \u00b7 Water indicators \u00b7 Degree-day melt scenarios", "core"),
        ("7. VALIDATION AND UNCERTAINTY", "Comparison with field and reference data \u00b7 Accuracy metrics \u00b7 Confidence ranges \u00b7 Expert review", "added"),
        ("8. DIGITAL TWIN PLATFORM", "Linked environmental layers \u00b7 Historical change \u00b7 Spatial relationships \u00b7 What-if scenarios", "core"),
        ("9. GOVERNMENT DECISION SUPPORT", "GIS dashboard \u00b7 Indicators \u00b7 Reports \u00b7 Planning support \u00b7 Role-based access and audit logs", "core"),
    ]
    width = W
    box_w = width - 2.6 * cm
    box_h = 1.22 * cm
    gap = 0.42 * cm
    n = len(layers)
    height = n * box_h + (n - 1) * gap + 0.9 * cm
    d = Drawing(width, height)
    g = Group()
    x0 = 0
    top = height - 0.1 * cm
    for i, (title, detail, kind) in enumerate(layers):
        y = top - (i + 1) * box_h - i * gap
        fill = colors.HexColor("#E3EEF7") if kind == "core" else colors.HexColor("#FFF1DC")
        stroke = NAVY if kind == "core" else colors.HexColor("#B8741A")
        g.add(Rect(x0, y, box_w, box_h, rx=5, ry=5, fillColor=fill, strokeColor=stroke, strokeWidth=1.1))
        g.add(String(x0 + box_w / 2, y + box_h - 14, title, fontName="Serif-B", fontSize=10.5,
                     fillColor=NAVY, textAnchor="middle"))
        fs = fit_font(detail, "Serif", 9, box_w - 14)
        g.add(String(x0 + box_w / 2, y + 7, detail, fontName="Serif", fontSize=fs,
                     fillColor=colors.HexColor("#22313F"), textAnchor="middle"))
        if i < n - 1:
            arrow_down(g, x0 + box_w / 2, y, y - gap)
    # feedback loop: from layer 9 (bottom) back up to layer 2
    y_bottom = top - n * box_h - (n - 1) * gap + box_h / 2
    y_layer2 = top - 2 * box_h - gap + box_h / 2
    lx = box_w + 0.9 * cm
    col = TEAL
    g.add(Line(box_w, y_bottom, lx, y_bottom, strokeColor=col, strokeWidth=1.4))
    g.add(Line(lx, y_bottom, lx, y_layer2, strokeColor=col, strokeWidth=1.4))
    g.add(Line(lx, y_layer2, box_w + 6, y_layer2, strokeColor=col, strokeWidth=1.4))
    g.add(Polygon([box_w + 7, y_layer2 + 4, box_w + 7, y_layer2 - 4, box_w, y_layer2], fillColor=col, strokeColor=col))
    lbl = Group(String(0, 0, "Feedback loop: new observations \u2192 data update \u2192 model re-evaluation",
                       fontName="Serif-I", fontSize=9, fillColor=col, textAnchor="middle"))
    lbl.transform = (0, 1, -1, 0, lx + 0.45 * cm, (y_bottom + y_layer2) / 2)
    g.add(lbl)
    # legend
    ly = 0.1 * cm
    g.add(Rect(0, ly, 10, 10, fillColor=colors.HexColor("#E3EEF7"), strokeColor=NAVY))
    g.add(String(14, ly + 2, "Core processing layer", fontName="Serif", fontSize=9))
    g.add(Rect(130, ly, 10, 10, fillColor=colors.HexColor("#FFF1DC"), strokeColor=colors.HexColor("#B8741A")))
    g.add(String(144, ly + 2, "Layer added for reliability and traceability", fontName="Serif", fontSize=9))
    d.add(g)
    return d

# ---------------------------------------------------------------- page templates
def on_page(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(GRID)
    canvas.setLineWidth(0.5)
    canvas.line(2 * cm, 1.6 * cm, A4[0] - 2 * cm, 1.6 * cm)
    canvas.setFont("Serif", 9)
    canvas.setFillColor(colors.HexColor("#5A6B7D"))
    canvas.drawString(2 * cm, 1.1 * cm, "Digital Twin of the Himalayas: A Climate Governor \u2014 Phase-1 Pilot Proposal")
    canvas.drawRightString(A4[0] - 2 * cm, 1.1 * cm, f"Page {doc.page}")
    canvas.restoreState()

def on_cover(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, A4[1] - 1.2 * cm, A4[0], 1.2 * cm, stroke=0, fill=1)
    canvas.setFillColor(TEAL)
    canvas.rect(0, 0, A4[0], 0.6 * cm, stroke=0, fill=1)
    canvas.restoreState()

doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                      bottomMargin=2.2 * cm, title="Digital Twin of the Himalayas: A Climate Governor",
                      author="Generx Solutions Pvt. Ltd.", subject="Phase-1 pilot proposal")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
doc.addPageTemplates([PageTemplate(id="cover", frames=[frame], onPage=on_cover),
                      PageTemplate(id="body", frames=[frame], onPage=on_page)])

S = []

# ---------------------------------------------------------------- cover
from reportlab.platypus.doctemplate import NextPageTemplate
S.append(NextPageTemplate("body"))
S.append(Spacer(1, 3.2 * cm))
S.append(p("DIGITAL TWIN OF THE HIMALAYAS", ParagraphStyle("t", fontName="Serif-B", fontSize=26, leading=32, textColor=NAVY, alignment=TA_CENTER)))
S.append(p("A Climate Governor", ParagraphStyle("t2", fontName="Serif-B", fontSize=18, leading=24, textColor=TEAL, alignment=TA_CENTER, spaceBefore=4)))
S.append(Spacer(1, 6))
S.append(p("An AI-Powered Climate Intelligence and Environmental Monitoring Platform for Uttarakhand",
           ParagraphStyle("t3", fontName="Serif", fontSize=13, leading=17, alignment=TA_CENTER, textColor=colors.HexColor("#33475B"))))
S.append(Spacer(1, 1.4 * cm))
cover_rows = [
    ["PROJECT PROPOSAL", "PHASE-1 PILOT / PROOF OF CONCEPT"],
    ["Submitted to", f"Government of Uttarakhand \u2014 {P['dept']}"],
    ["Proposed by", P["org"]],
    ["Principal Investigator", P["pi"]],
    ["Co-Principal Investigator", P["copi1"]],
    ["Co-Principal Investigator", P["copi2"]],
    ["Pilot region", "Gangotri\u2013Bhagirathi Basin, Uttarkashi District, Uttarakhand"],
    ["Duration", "24 months (2 years)"],
    ["Budget requested", "<b>\u20b912,80,000 (\u20b912.8 lakh)</b>"],
    ["Project type", "Research, development and proof of concept"],
    ["Date", P["date"]],
]
S.append(table(cover_rows, [0.32, 0.68]))
S.append(Spacer(1, 1.2 * cm))
S.append(p("This proposal requests support for a focused two-year pilot. Final scope and implementation are subject to "
           "data access, scientific review and government approval.", ParagraphStyle("cn", parent=note, alignment=TA_CENTER)))
S.append(PageBreak())

# ---------------------------------------------------------------- 1 Executive summary
S.append(p("1. Executive Summary", h1))
S.append(p("Uttarakhand's glaciers, snow, rivers and mountain communities are changing together. Glacier loss across the "
           "Hindu Kush Himalaya has accelerated, glacier lakes in Uttarakhand are growing, and the state is projected to warm "
           "further this century [1][2][3]. Information about these changes is spread across many departments, portals and "
           "research institutions, in different formats and at different scales."))
S.append(p("This proposal requests <b>\u20b912,80,000</b> for a <b>two-year pilot</b> to build <b>Digital Twin of the Himalayas: "
           "A Climate Governor</b> for one basin, the <b>Gangotri\u2013Bhagirathi Basin</b>. The pilot will bring satellite "
           "imagery, climate records, river data and a small number of field sensors into one platform, analyse them with "
           "established scientific methods and AI, and present the results on an interactive map-based dashboard."))
S.append(p("The pilot has four components:"))
S.append(numbered([
    "<b>Glacier and snow-cover monitoring</b> \u2014 maps of glacier boundaries and seasonal snow cover from 2000 to 2025.",
    "<b>Climate intelligence</b> \u2014 temperature and rainfall trends and anomalies by elevation.",
    "<b>River and water-resource intelligence</b> \u2014 available river records and three field sensors in one platform.",
    "<b>Integrated Digital Twin with climate scenarios</b> \u2014 a dashboard that also shows how snow and ice melt may change "
    "if temperature rises by 1.0, 1.5 or 2.0 \u00b0C, using a named and validated melt model (Section 7.2).",
]))
S.append(p("The two-year period covers two high-altitude field seasons (May\u2013October), so the river sensors and the melt model "
           "can be checked against two years of field data rather than one. A working demonstration will be shown at Month 6 and "
           "a mid-term review held at Month 12."))
S.append(p("At the end of two years the Government will receive a working prototype, a validated set of maps and indicators, "
           "a validation report that states accuracy and limitations, training for department staff, all source code and data, "
           "and a costed plan for Phase 2."))
S.append(p("<b>What the pilot will not do:</b> it will not issue disaster warnings, forecast floods or landslides, measure "
           "glacier mass loss directly, or cover the whole state. It supports existing agencies such as IMD, CWC and USDMA and "
           "does not replace them."))

# ---------------------------------------------------------------- 2 Background
S.append(p("2. Background and Motivation", h1))
S.append(p("2.1 What the evidence shows", h2))
S.append(p("The following published findings show why sustained, integrated monitoring is needed. The geographic scope of each "
           "figure is stated explicitly, so that regional figures are not mistaken for Uttarakhand-only measurements."))
ev = [
    ["Finding", "Scope", "Source"],
    ["Glaciers disappeared about <b>65% faster</b> during 2011\u20132020 than during the previous decade.", "Hindu Kush Himalaya (regional)", "ICIMOD, 2023 [1]"],
    ["About <b>two billion people</b> in downstream river basins depend on water and ecosystem services from the region.", "Hindu Kush Himalaya (regional)", "ICIMOD, 2023 [1]"],
    ["Between 2013 and 2023 the <b>number of glacier lakes rose by 1.9%</b> and their <b>total area rose by 8.1%</b>, with area growth above 4,000 m.", "Uttarakhand", "J. Geol. Soc. India, 2025 [2]"],
    ["Regional climate models project warming of <b>1.3\u20131.6 \u00b0C by mid-century</b> and <b>2.3\u20135.9 \u00b0C by the end of the century</b>.", "Uttarakhand", "World Bank, 2023 [3]"],
    ["About <b>51% of the state's area</b> is mapped as having high or very high landslide susceptibility. This is mapped susceptibility, not the area affected by landslides each year.", "Uttarakhand", "World Bank, 2023 [3]"],
]
S.append(table(ev, [0.58, 0.22, 0.20]))
S.append(Spacer(1, 6))
S.append(p("Glacier lakes and warming are addressed directly by this pilot. The landslide figure is included as wider context: "
           "landslide analysis is not part of Phase 1, but the platform is designed so that it can be added in a later phase "
           "(Section 17).", note))
S.append(p("2.2 The problem this project addresses", h2))
S.append(bullets([
    "<b>Connected systems, separate data.</b> Glaciers, snow, temperature, rainfall and river flow affect one another, but "
    "their data are held by different agencies, at different resolutions and in different formats.",
    "<b>No single basin-level view.</b> Officials cannot easily see, in one place, how a glacier, the climate around it and "
    "the river below it have changed over the same period.",
    "<b>Limited ability to ask \u201cwhat if?\u201d.</b> Planners have few tools to explore how warming may change the timing "
    "and amount of snow and ice melt that feeds rivers.",
    "<b>Uncertainty is often hidden.</b> Maps are rarely accompanied by a statement of how accurate they are.",
]))
S.append(p("2.3 Why now", h2))
S.append(p("Free satellite archives now cover more than two decades at 10\u201330 m resolution, reanalysis climate data are "
           "available from 1950 onwards, and cloud processing makes basin-scale analysis affordable. This makes a low-cost, "
           "validated pilot realistic today in a way that was not possible ten years ago."))

# ---------------------------------------------------------------- 3 Vision
S.append(p("3. Project Vision", h1))
S.append(p("The long-term vision is a continuously updated digital representation of Uttarakhand's Himalayan environment, linking "
           "glaciers, climate, water, forests and communities, that government departments can use to plan with evidence. "
           "Phase 1 builds and tests this idea in one basin."))
S.append(p("<b>Meaning of \u201cClimate Governor\u201d.</b> The name describes a system that helps the Government <i>govern</i> "
           "climate-related decisions with better information. It does not mean that the platform controls the climate or "
           "changes environmental conditions."))
S.append(p("<b>Why this is a digital twin and not only a dashboard.</b> A dashboard displays data. A digital twin also (a) keeps "
           "a structured, updateable model of a real system, (b) links observations to a scientific model of how that system "
           "behaves, and (c) can be used to test \u201cwhat if\u201d conditions. Phase 1 meets all three in a limited form: the "
           "basin database is updated as new data arrive, the melt model is calibrated against observations, and the scenario "
           "module tests warming conditions."))

# ---------------------------------------------------------------- 4 Objectives
S.append(p("4. Project Objectives", h1))
obj = [
    ["No.", "Objective", "How success will be measured"],
    ["O1", "Build a documented geospatial data foundation for the pilot basin.", "Dataset register with at least 15 datasets, each recording source, resolution, coverage, licence and quality."],
    ["O2", "Map changes in glacier boundaries and seasonal snow cover.", "Glacier outlines for at least three time points; snow-cover series 2000\u20132025; accuracy reported against reference data."],
    ["O3", "Analyse temperature and rainfall trends and anomalies.", "Trend and anomaly report for 1981\u20132025 by elevation band, with statistical significance stated."],
    ["O4", "Integrate river and water-resource information.", "Available gauge records in the platform; three field sensors installed where access permits."],
    ["O5", "Demonstrate conditional climate scenarios.", "Calibrated melt model; nine scenario combinations with uncertainty ranges."],
    ["O6", "Deliver an interactive Digital Twin prototype.", "Web dashboard with at least 10 data layers, historical comparison, scenario viewer and role-based access."],
    ["O7", "Validate outputs and hand over to Government.", "Expert-reviewed validation report; staff training; code, data and documentation handed to the nodal department."],
]
S.append(table(obj, [0.07, 0.40, 0.53]))

# ---------------------------------------------------------------- 5 Pilot area
S.append(p("5. Proposed Pilot Area: Gangotri\u2013Bhagirathi Basin", h1))
S.append(p("The upper Bhagirathi basin in Uttarkashi District is proposed because it contains Gangotri Glacier, the source of the "
           "Bhagirathi River at Gaumukh and one of the largest glaciers in the Garhwal Himalaya, together with snow-fed tributaries, "
           "glacier lakes and downstream settlements. It therefore allows glacier, climate and river changes to be studied together "
           "in one connected system (Figure 1). Existing scientific work in the basin also provides reference data for validation."))
S.append(p("<b>Candidate monitoring targets (to be confirmed in Month 1):</b>"))
S.append(bullets([
    "Gangotri Glacier and selected tributary glaciers, for example Chaturangi and Raktavarn glaciers.",
    "Dokriani Glacier in the Din Gad catchment, where the Wadia Institute of Himalayan Geology holds long-term field "
    "observations that could be used for validation, subject to collaboration.",
    "The Bhagirathi River and available downstream gauge records.",
    "Glacier lakes in the basin identified in existing inventories.",
]))
S.append(p("The final boundary will be confirmed after checking data availability, field access, permissions (Gangotri National "
           "Park lies within the basin) and scientific advice. The data pipelines will be built so that other basins can be "
           "added later without redesign."))

# ---------------------------------------------------------------- 6 Components
S.append(p("6. Phase-1 Project Components", h1))
def component(title, purpose, method, outputs, limitation):
    out = [p(title, h2), labelled("Purpose:", purpose), p("<b>Method:</b>"), bullets(method),
           p("<b>Outputs:</b>"), bullets(outputs), labelled("Limitation:", limitation)]
    return out
S += component("6.1 Glacier and Snow-Cover Monitoring",
    "Map how glacier boundaries and seasonal snow cover in the basin have changed since 2000.",
    ["Snow cover: daily MODIS snow products (500 m, 2000\u20132025) for the long record and Sentinel-2 imagery (10\u201320 m) for detail.",
     "Glacier outlines: Landsat (30 m) and Sentinel-2 imagery for about 2000, 2010 and 2020\u20132025, using spectral indices "
     "(for example the Normalised Difference Snow Index) and terrain slope from a 30 m elevation model.",
     "AI segmentation: a U-Net deep-learning model will be trained and compared with the index-based method; the more accurate "
     "method on held-out reference data will be used.",
     "Debris-covered ice: the lower Gangotri tongue is covered by rock debris, which optical imagery cannot separate reliably "
     "from surrounding ground. These sections will be checked manually against published outlines."],
    ["Glacier boundary maps and area-change tables for the selected glaciers.",
     "Seasonal snow-cover maps and a 2000\u20132025 snow-cover time series by elevation band.",
     "Accuracy assessment against at least 300 manually interpreted reference points and published outlines."],
    "Change in glacier area is not the same as change in glacier mass or ice volume. Mass loss is not estimated in Phase 1; "
    "published mass-balance values will be cited where available.")
FIG3D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures", "gangotri_3d_labelled.png")
S.append(KeepTogether([
    Spacer(1, 6),
    Image(FIG3D, width=0.9 * W, height=0.9 * W * 1010 / 1646),
    p("Figure 1. Three-dimensional view of Gangotri Glacier and the upper Bhagirathi valley, built from a Sentinel-2 "
      "satellite image (21 November 2024) draped over the Copernicus 30 m elevation model; height exaggerated 1.6 times. "
      "This is the kind of basin model the Digital Twin will maintain and update. Contains modified Copernicus Sentinel "
      "data (2024) and Copernicus DEM GLO-30 (ESA/European Union).", caption),
]))
S += component("6.2 Temperature and Climate Intelligence",
    "Describe how temperature and rainfall in the basin have changed and identify unusual seasons.",
    ["Data: ERA5-Land reanalysis (about 9 km), IMD gridded data and available station records, and NASA GPM IMERG rainfall.",
     "Trends: Mann-Kendall test and Sen's slope for each season and elevation band, 1981\u20132025.",
     "Anomalies: departures from the 1991\u20132020 average, with a machine-learning anomaly detector (for example Isolation "
     "Forest) used to flag unusual multi-variable conditions.",
     "Gridded data will be compared with station observations to measure and report their bias."],
    ["Trend maps and charts by season and elevation band.",
     "Anomaly calendar highlighting unusually warm, cold, wet or dry periods.",
     "A short note on the accuracy of each climate dataset in this basin."],
    "Gridded datasets cannot represent every valley or village. Results describe the basin and elevation bands, not individual villages.")
S += component("6.3 River and Water-Resource Intelligence",
    "Bring available river and water information into the same platform as the glacier and climate data.",
    ["Request river-level and discharge records from the Central Water Commission and India-WRIS.",
     "Map rivers, tributaries, glacier lakes and catchments from existing GIS layers and satellite imagery.",
     "Install three low-cost water-level and temperature loggers at accessible sites, subject to permission and the "
     "field season.",
     "Relate river records to snow cover and temperature over the same period."],
    ["River, lake and catchment GIS layers.",
     "Time-series views of available gauge and sensor data.",
     "A data-gap report stating which water observations are missing and what monitoring is needed."],
    "Analysis depends on access to gauge records. The platform will not provide river or flood forecasts.")
S += component("6.4 Integrated Digital Twin and Climate Scenario Analysis",
    "Combine the outputs of Components 6.1\u20136.3 into one interactive platform and add scenario analysis.",
    ["Build a common geospatial database for the basin with automated, documented data pipelines.",
     "Build a web dashboard showing map layers, historical comparisons and indicator charts.",
     "Add the scenario module described in Section 7.2.",
     "Show every output with its source, date, method, resolution, validation status and known limitations."],
    ["Interactive Digital Twin prototype (web-based, role-based access).",
     "Scenario viewer for warming and rainfall-change conditions.",
     "Downloadable map and indicator reports for authorised users.",
     "Technical and user documentation."],
    "Scenarios are conditional \u201cwhat if\u201d results, not predictions of what will happen.")

# ---------------------------------------------------------------- 7 Architecture
S.append(PageBreak())
S.append(p("7. Methodology and System Architecture", h1))
S.append(p("The platform follows a nine-layer flow from raw data to government decision support. Two layers \u2014 data quality "
           "and governance, and validation and uncertainty \u2014 are included specifically so that every output can be traced "
           "and its reliability is known. A feedback loop updates data and re-evaluates models as new observations arrive."))
S.append(architecture())
S.append(p("Figure 2. End-to-end architecture and flow methodology of the proposed solution.", caption))
S.append(p("7.1 What each layer does in Phase 1", h2))
layers_t = [
    ["Layer", "Purpose", "Phase-1 implementation"],
    ["1. Data sources", "Supply raw observations.", "Open satellite and climate data; government river and GIS data; field sensors (Section 9)."],
    ["2. Ingestion and integration", "Collect data automatically and repeatably.", "Python scripts using provider APIs; scheduled downloads; sensor data upload."],
    ["3. Quality and governance", "Make every dataset traceable and lawful to use.", "Dataset register; missing-data and range checks; common coordinate system and time zone; licence record."],
    ["4. Storage and management", "Store data safely with version history.", "PostgreSQL/PostGIS; cloud-optimised GeoTIFF and NetCDF files in object storage; dataset versions."],
    ["5. Processing and analytics", "Prepare data for models.", "Cloud masking, terrain correction, elevation bands, climate statistics."],
    ["6. AI and scientific models", "Produce indicators and scenarios.", "Snow and glacier segmentation; trend and anomaly analysis; degree-day melt model."],
    ["7. Validation and uncertainty", "State how reliable each result is.", "Accuracy metrics against reference data; uncertainty ranges; review by domain experts."],
    ["8. Digital Twin platform", "Link all layers into one model of the basin.", "Linked spatial database and model outputs; historical comparison; scenario engine."],
    ["9. Decision support", "Give officials usable information.", "Web dashboard, reports, role-based access, audit logs, data export through an API."],
]
S.append(table(layers_t, [0.22, 0.30, 0.48]))
S.append(p("7.2 Climate scenario method", h2))
S.append(p("Scenarios will use a <b>temperature-index (degree-day) snow and ice melt model</b>, a well-established method in "
           "Himalayan glacier hydrology that needs only temperature, precipitation, elevation and snow-cover data."))
S.append(bullets([
    "<b>Set-up:</b> the basin is divided into elevation bands of 100\u2013200 m. Melt in each band is calculated from daily "
    "temperature above a threshold, with separate melt factors for snow and ice.",
    "<b>Calibration:</b> model parameters are adjusted so that modelled snow cover matches MODIS observations and, where "
    "records are available, modelled runoff matches river gauge data and published glacier measurements.",
    "<b>Scenarios:</b> temperature +1.0, +1.5 and +2.0 \u00b0C combined with precipitation \u221210%, no change and +10% "
    "(nine combinations). If time permits, downscaled climate projections (NASA NEX-GDDP-CMIP6) will be added for mid-century.",
    "<b>Outputs:</b> change in snow-cover duration, the timing and volume of seasonal melt, and the share of melt in modelled "
    "runoff, each shown with an uncertainty range from multiple calibrated parameter sets.",
    "<b>Limits:</b> glacier size is held fixed in these short-horizon scenarios, and results are conditional on the stated assumptions.",
]))

# ---------------------------------------------------------------- 8 Complementarity
S.append(p("8. How the Project Complements Existing Systems", h1))
S.append(p("Several institutions already produce valuable data for this region. The pilot will use their products and will not "
           "duplicate their mandates."))
comp = [
    ["Existing institution or system", "What it provides", "How this project relates to it"],
    ["NRSC / ISRO Bhuvan and Bhoonidhi", "National satellite data and cryosphere products such as snow-cover and glacier lake inventories.", "Used as input and reference data; the project adds basin-level integration with climate and river records."],
    ["Uttarakhand Space Application Centre (USAC)", "State GIS and remote-sensing layers.", "Source of base layers; proposed long-term host for the platform."],
    ["Wadia Institute of Himalayan Geology (WIHG)", "Field glaciology and hydro-meteorological research in the basin.", "Proposed scientific reviewer and source of validation data."],
    ["India Meteorological Department (IMD)", "Official weather observations, forecasts and warnings.", "Historical data used for analysis; the project issues no forecasts."],
    ["Central Water Commission (CWC)", "River gauge records and flood forecasting.", "Records used for analysis; the project issues no flood forecasts."],
    ["Uttarakhand State Disaster Management Authority (USDMA)", "Disaster warning and response.", "The prototype issues no alerts; outputs may support planning."],
]
S.append(table(comp, [0.27, 0.35, 0.38]))
S.append(Spacer(1, 6))
S.append(p("<b>What this project adds:</b> one reproducible, basin-scale view that links glaciers, snow, climate and rivers over "
           "the same period; a scenario tool for warming conditions; and a stated accuracy and limitation for every output."))

# ---------------------------------------------------------------- 9 Data
S.append(p("9. Data Sources and Feasibility", h1))
S.append(p("9.1 Phase-1 data sources", h2))
data = [
    ["Dataset", "Resolution and coverage", "Provider", "Use", "Access"],
    ["Sentinel-2 optical imagery", "10\u201320 m; 2017\u2013present", "Copernicus Data Space [4]", "Glacier outlines, snow cover", "Free"],
    ["Landsat 5, 7, 8 and 9", "30 m; 1990s\u2013present", "USGS EarthExplorer [5]", "Historical glacier outlines", "Free"],
    ["MODIS snow cover (MOD10A1)", "500 m; daily; 2000\u2013present", "NASA NSIDC [6]", "Snow-cover time series", "Free, registration"],
    ["Resourcesat imagery and cryosphere products", "Varies by product", "NRSC Bhoonidhi / Bhuvan [7]", "Indian reference data", "Registration; product-specific"],
    ["Randolph Glacier Inventory 7.0", "Glacier outlines", "GLIMS / NSIDC [8]", "Reference outlines", "Free"],
    ["Copernicus DEM GLO-30", "30 m elevation", "Copernicus [4]", "Terrain, elevation bands", "Free"],
    ["ERA5-Land reanalysis", "About 9 km; hourly; 1950\u2013present", "Copernicus Climate Data Store [9]", "Temperature, precipitation", "Free, registration"],
    ["IMD gridded and station data", "Gridded and point records", "IMD Data Service Portal [10]", "Bias check of reanalysis", "Registration; some data chargeable"],
    ["GPM IMERG precipitation", "About 10 km; 2000\u2013present", "NASA [11]", "Rainfall analysis", "Free"],
    ["NEX-GDDP-CMIP6 projections", "About 25 km; to 2100", "NASA [12]", "Optional scenario input", "Free"],
    ["River level and discharge", "Station records", "CWC [13], India-WRIS [14]", "Water-resource analysis", "Subject to permission"],
    ["Glacier field observations", "Point measurements", "WIHG", "Validation", "Subject to collaboration"],
    ["State GIS layers", "Varies", "USAC", "Base maps, boundaries", "Subject to permission"],
]
S.append(table(data, [0.22, 0.20, 0.21, 0.20, 0.17]))
S.append(p("9.2 Feasibility assessment", h2))
feas = [
    ["Capability", "Feasibility in Phase 1", "Main requirement or limitation"],
    ["Snow-cover mapping", "High", "Cloud masking; validation against reference points."],
    ["Glacier boundary change", "High to medium", "Debris-covered ice needs manual checking."],
    ["Climate trends and anomalies", "High", "Gridded data are coarse; station comparison needed."],
    ["Degree-day melt scenarios", "Medium", "Calibration depends on snow-cover and any available runoff data."],
    ["River discharge analysis", "Medium", "Depends on access to continuous gauge records."],
    ["Glacier mass-balance estimation", "Not in Phase 1", "Needs field measurements or specialised geodetic methods."],
    ["Real-time hazard warning", "Not in Phase 1", "Needs dense sensors, validated models and an operational warning agency."],
]
S.append(table(feas, [0.33, 0.22, 0.45]))
S.append(Spacer(1, 6))
S.append(p("A dataset register will be maintained throughout the project. For each dataset it will record the provider, name, "
           "web address, spatial and temporal resolution, period covered, update frequency, licence, access conditions, "
           "percentage of missing data and validation status."))

# ---------------------------------------------------------------- 10 Tech
S.append(p("10. Technology Stack", h1))
tech = [
    ["Layer", "Proposed technologies"],
    ["Data processing", "Python, Pandas, NumPy, Xarray"],
    ["Geospatial processing", "GDAL, Rasterio, GeoPandas; Google Earth Engine for large satellite archives (non-commercial research terms)"],
    ["AI and statistics", "PyTorch (U-Net segmentation), scikit-learn, XGBoost, statsmodels"],
    ["Database and storage", "PostgreSQL with PostGIS; object storage for raster files"],
    ["Model and data versioning", "Git, DVC or MLflow to record model versions, data versions and performance"],
    ["Backend", "Python API (FastAPI) with documented endpoints for other departments"],
    ["Frontend", "React and TypeScript with MapLibre GL for interactive maps and 3D terrain"],
    ["Security", "HTTPS, role-based access control, audit logs, regular backups"],
    ["Hosting", "Approved cloud or State Data Centre, following government security guidelines"],
]
S.append(table(tech, [0.28, 0.72]))
S.append(p("All software is open source, so the Government will not pay licence fees to continue using the platform.", note))

# ---------------------------------------------------------------- 11 Timeline
S.append(p("11. Implementation Timeline", h1))
acts = [
    ("Confirm pilot boundary, data-access requests; recruit project staff", [1]),
    ("Build dataset register and acquire data", [1, 2]),
    ("Database and automated data pipelines", [2, 3]),
    ("Glacier and snow-cover analysis", [2, 3, 4]),
    ("Climate trend and anomaly analysis", [2, 3]),
    ("River data integration and field sensors (two field seasons)", [3, 4, 5, 6]),
    ("Degree-day melt model calibration and scenarios", [4, 5, 6]),
    ("Digital Twin dashboard development", [2, 3, 4, 5, 6, 7]),
    ("Minimum demonstration to the nodal department (Month 6)", [2]),
    ("Mid-term review (Month 12)", [4]),
    ("Validation and expert review", [6, 7, 8]),
    ("Staff training, handover and final report", [8]),
]
g_rows = [["Activity"] + [f"Q{q}" for q in range(1, 9)]]
g_style = []
for r, (name, quarters) in enumerate(acts, start=1):
    g_rows.append([name] + ["" for _ in range(8)])
    for q in quarters:
        col = colors.HexColor("#C0841A") if name.startswith(("Minimum demonstration", "Mid-term review")) else TEAL
        g_style.append(("BACKGROUND", (q, r), (q, r), col))
gt = table(g_rows, [0.52] + [0.06] * 8, zebra=False, extra=g_style + [("ALIGN", (1, 0), (-1, 0), "CENTER")])
S.append(gt)
S.append(Spacer(1, 4))
S.append(p("Each column is a quarter of three months (Q1 = Months 1\u20133). Shaded cells show when each activity takes place; "
           "orange cells mark the demonstration at Month 6 and the mid-term review at Month 12. Field work at high altitude is "
           "usually possible only between about May and October, so the two years include two field seasons; the exact quarters "
           "depend on the start date.", note))
S.append(p("Key milestones", h2))
ms = [
    ["Month", "Milestone"],
    ["3", "Approved pilot boundary and data plan; access requests submitted; project staff in place."],
    ["6", "Dataset register complete; core data acquired. Minimum demonstration: one glacier's change, one climate trend and one river layer shown on the map."],
    ["12", "Glacier, snow and climate analyses complete with accuracy assessment; first field season's sensor data; mid-term review with the nodal department."],
    ["18", "Melt model calibrated; scenario module working; second field season under way."],
    ["21", "Full prototype with scenarios and both seasons' field data."],
    ["24", "Validation report, staff training, handover of code and data, final report with Phase-2 plan."],
]
S.append(table(ms, [0.12, 0.88]))

# ---------------------------------------------------------------- 12 Budget
S.append(p("12. Budget: \u20b912,80,000", h1))
bud = [
    ("Project staff (to be recruited under the PI)", "One full-time Project Assistant / Technical Assistant for 24 months, recruited and supervised by the PI (\u20b930,000 per month).", 720000),
    ("Computing equipment", "GPU workstation (64 GB RAM, 2 TB SSD) for AI model training and geospatial processing.", 100000),
    ("Field instruments and accessories", "Three water-level and temperature loggers (\u20b925,000 each), a barometric reference logger (\u20b920,000), and stilling wells, housings, cables and mounting hardware (\u20b915,000).", 110000),
    ("Consumables: cloud, data and software", "Cloud hosting and data storage (\u20b935,000), chargeable datasets such as IMD station data (\u20b915,000), software tools, domain and security certificate (\u20b910,000), and field consumables such as batteries and spares (\u20b920,000).", 80000),
    ("Field travel and validation surveys", "Six field visits for sensor installation, maintenance and data download over two field seasons, four ground-truth surveys, project monitoring and scientific meetings.", 160000),
    ("Training, workshops and demonstrations", "Two training sessions for department staff, the mid-term review and final stakeholder workshops, and demonstrations at Month 6 and at completion.", 60000),
    ("Contingency", "About 4% of the total: minor unforeseen expenses, printing, report preparation and open-access publication charges.", 50000),
]
assert sum(b[2] for b in bud) == BUDGET_TOTAL, sum(b[2] for b in bud)
b_rows = [["No.", "Budget head", "Basis of estimate", "Amount (\u20b9)", "Share"]]
for i, (head, basis, amt) in enumerate(bud, start=1):
    b_rows.append([str(i), f"<b>{head}</b>", basis, Paragraph(inr(amt), cell_r), Paragraph(f"{amt / BUDGET_TOTAL * 100:.1f}%", cell_r)])
b_rows.append(["", Paragraph("<b>Total</b>", cell_b), "", Paragraph(f"<b>{inr(BUDGET_TOTAL)}</b>", cell_rb), Paragraph("<b>100%</b>", cell_rb)])
S.append(table(b_rows, [0.06, 0.24, 0.44, 0.15, 0.11],
               extra=[("BACKGROUND", (0, len(b_rows) - 1), (-1, len(b_rows) - 1), colors.HexColor("#DCE6F0"))]))
S.append(Spacer(1, 6))
S.append(bullets([
    "These are planning estimates, not supplier quotations. Salary rates should be aligned with the proposing institution's norms.",
    "Amounts are assumed to include applicable taxes. Year I: \u20b97,30,000 (including all equipment); Year II: \u20b95,50,000.",
    "Satellite imagery and most climate datasets are free, so the budget is spent mainly on people, computing and field validation.",
    "This budget is for a one-basin pilot. It is not sufficient for a statewide operational system; Phase 2 will be costed separately.",
]))

# ---------------------------------------------------------------- 13 Deliverables
S.append(p("13. Deliverables and Performance Indicators", h1))
dl = [
    ["No.", "Deliverable", "Indicator", "Month"],
    ["D1", "Dataset register", "At least 15 datasets documented in full", "4"],
    ["D2", "Basin geospatial database and pipelines", "Pipelines re-run end-to-end without manual steps", "6"],
    ["D3", "Minimum demonstration", "Presented to the nodal department", "6"],
    ["D4", "Climate trend and anomaly report", "1981\u20132025, by elevation band, significance stated", "9"],
    ["D5", "Snow-cover maps and 2000\u20132025 time series", "Accuracy reported against at least 300 reference points", "12"],
    ["D6", "Glacier boundary change maps", "At least three time points; compared with published outlines", "12"],
    ["D7", "Mid-term report", "Progress, first field-season data and revised work plan; reviewed with the nodal department", "12"],
    ["D8", "River and water-resource layers; field sensors", "Available gauge data integrated; three sensors over two field seasons where access permits", "18"],
    ["D9", "Scenario module", "Calibrated model; nine scenario combinations with uncertainty ranges", "18"],
    ["D10", "Interactive Digital Twin dashboard", "At least 10 layers, historical comparison, scenario viewer, role-based access", "21"],
    ["D11", "Validation and uncertainty report", "Reviewed by at least two domain experts", "24"],
    ["D12", "Training and handover", "Training sessions; code, data and documentation handed over", "24"],
    ["D13", "Final report and Phase-2 plan", "Includes findings, limitations, costed expansion plan", "24"],
]
S.append(table(dl, [0.07, 0.37, 0.46, 0.10]))
S.append(Spacer(1, 6))
S.append(p("No accuracy figure is promised before models are built and tested. Targets will be agreed with the nodal department "
           "after baseline testing in Month 6, and all results \u2014 including weak ones \u2014 will be reported.", note))

# ---------------------------------------------------------------- 14 Team and collaboration
S.append(p("14. Proposing Team and Institutional Collaboration", h1))
S.append(p("14.1 Proposing team", h2))
team = [
    ["Role", "Name", "Responsibility"],
    ["Principal Investigator (PI)", P["pi"], "Overall responsibility and reporting to Government; AI models and scenario module; field validation."],
    ["Co-Principal Investigator (Co-PI)", P["copi1"], "Data pipelines, Digital Twin platform and dashboard, project administration and handover."],
    ["Co-Principal Investigator (Co-PI)", P["copi2"], "Scientific guidance on AI methods, model validation and review, academic collaboration and training."],
]
S.append(table(team, [0.33, 0.30, 0.37]))
S.append(Spacer(1, 6))
S.append(p(f"<b>Relevant experience:</b> {P['experience']}"))
S.append(p("14.2 Proposed institutional collaboration", h2))
S.append(p("The organisations below may be approached for data, guidance or review. Listing them does not mean that a partnership "
           "or approval has been agreed. Letters of support will be sought before final submission where possible."))
col = [
    ["Organisation", "Proposed role"],
    ["Uttarakhand Space Application Centre (USAC)", "State GIS layers; proposed long-term host"],
    ["Wadia Institute of Himalayan Geology (WIHG)", "Glacier and hydrology expertise; validation data"],
    ["G.B. Pant National Institute of Himalayan Environment", "Ecosystem and watershed expertise; scientific review"],
    ["State Climate Change Centre, Uttarakhand", "Alignment with state climate action priorities"],
    ["Central Water Commission and India-WRIS", "River gauge and discharge records"],
    ["India Meteorological Department", "Historical weather observations"],
    ["Uttarakhand Forest Department", "Permission for field work in Gangotri National Park"],
    ["USDMA", "Guidance on planning use of outputs"],
]
S.append(table(col, [0.48, 0.52]))

# ---------------------------------------------------------------- 15 Risks
S.append(p("15. Risks and Mitigation", h1))
risks = [
    ["Risk", "Likelihood", "Mitigation"],
    ["Delay in access to government datasets", "Medium", "Submit requests in Month 1; build first with open data; report gaps transparently."],
    ["Field access limited by season, weather or permits", "High", "Plan field work for May\u2013October; apply for permits early; use satellite validation if field work is not possible."],
    ["Cloud cover and debris-covered ice reduce mapping accuracy", "Medium", "Use multi-date image composites; manual checks; report accuracy separately for debris-covered areas."],
    ["Coarse climate data do not match local conditions", "High", "Compare with station data; report bias; present results by elevation band, not by village."],
    ["Model results are uncertain or misinterpreted", "Medium", "Show uncertainty ranges and limitations with every output; expert review before release."],
    ["Staff turnover over two years", "Medium", "Version-controlled code and documentation from day one; the PI and Co-PI can cover a handover period."],
    ["Security of restricted data", "Low", "Role-based access, encryption in transit, audit logs, compliance with government data policy."],
]
S.append(table(risks, [0.36, 0.13, 0.51]))

# ---------------------------------------------------------------- 16 Sustainability
S.append(p("16. Sustainability, Data Ownership and Responsible Use", h1))
S.append(bullets([
    "<b>Ownership:</b> all data products, code and documentation created with Government funds will be handed over to the nodal "
    "department. Third-party datasets remain subject to their original licences.",
    "<b>After the pilot:</b> the platform will be deployed on infrastructure agreed with the nodal department (for example USAC "
    "or the State Data Centre). The final report will state the yearly running cost and staff time needed to keep it updated.",
    "<b>No lock-in:</b> the platform uses only open-source software, so it can be maintained by any qualified team.",
    "<b>Capacity:</b> department staff will be trained to use the dashboard and to run the data updates.",
    "<b>Responsible use:</b> every output will show its source, date, method, resolution, validation status and limitations. "
    "The prototype will not replace official forecasts, warnings or emergency response; final decisions remain with authorised departments.",
]))

# ---------------------------------------------------------------- 17 Future
S.append(p("17. Future Expansion", h1))
S.append(p("After a successful Phase-1 evaluation, the platform can be extended in later phases, each with its own data "
           "assessment, validation plan and budget:"))
S.append(bullets([
    "Landslide susceptibility mapping using the NRSC Landslide Atlas and Geological Survey of India data [15].",
    "Forest cover and forest-fire monitoring using Forest Survey of India and NASA FIRMS data.",
    "Springs and local water-resource monitoring with community-based sensors.",
    "Agriculture, livelihood and climate-health vulnerability assessment.",
    "Additional basins, for example Alaknanda, and eventually statewide coverage.",
    "A natural-language assistant that answers questions using only approved datasets and cites its sources.",
]))

# ---------------------------------------------------------------- 18 Support
S.append(p("18. Support Requested from the Government", h1))
S.append(numbered([
    "Approval in principle for a two-year pilot in the Gangotri\u2013Bhagirathi Basin.",
    "Sanction of <b>\u20b912,80,000</b>, subject to applicable government procedures.",
    "Nomination of a nodal department and officer for coordination and review.",
    "Letters facilitating data access from USAC, CWC, IMD and other relevant agencies.",
    "Permission for field visits and small sensor installations, including within Gangotri National Park.",
    "Agreement on where the platform will be hosted after the pilot.",
    "Review meetings at Month 6 (minimum demonstration), Month 12 (mid-term review) and Month 24 (final evaluation).",
]))

# ---------------------------------------------------------------- 19 Conclusion
S.append(p("19. Conclusion", h1))
S.append(p("Glacier loss is accelerating across the Himalaya, glacier lakes in Uttarakhand are growing, and further warming is "
           "projected. The information needed to understand these changes exists, but it is scattered and rarely linked. "
           "<b>Digital Twin of the Himalayas: A Climate Governor</b> proposes a practical first step: a two-year, "
           "<b>\u20b912.8 lakh</b> pilot that links glacier, climate and river information for the Gangotri\u2013Bhagirathi "
           "Basin, tests warming scenarios with a validated model, states the accuracy of every result and hands a working "
           "platform to the Government. Its results will show whether, and how, the approach should be extended across Uttarakhand."))

# ---------------------------------------------------------------- References
S.append(p("References", h1))
ref_style = ParagraphStyle("ref", parent=body_l, fontSize=10, leading=13, leftIndent=22, firstLineIndent=-22, spaceAfter=4)
refs = [
    "ICIMOD (2023). <i>Water, Ice, Society, and Ecosystems in the Hindu Kush Himalaya: An Outlook</i> (HI-WISE). International "
    "Centre for Integrated Mountain Development, Kathmandu. https://www.icimod.org/press-release/landmark-report-on-impacts-of-"
    "disappearing-snow-and-ice-in-the-hindu-kush-himalaya-current-emissions-path-threatens-two-billion-people-and-is-accelerating-species-extinction/",
    "\u201cGlacier lake changes in Uttarakhand, India from 2013 to 2023 using high resolution satellite images.\u201d "
    "<i>Journal of the Geological Society of India</i> (2025). https://doi.org/10.17491/jgsi/2025/174138",
    "World Bank (2023). <i>Uttarakhand Disaster Preparedness and Resilience Project (P179749)</i>, project documents. "
    "https://projects.worldbank.org/en/projects-operations/project-detail/P179749",
    "Copernicus Data Space Ecosystem (Sentinel-2, Copernicus DEM). https://dataspace.copernicus.eu/",
    "United States Geological Survey. EarthExplorer (Landsat archive). https://earthexplorer.usgs.gov/",
    "NASA National Snow and Ice Data Center. MODIS/Terra Snow Cover Daily (MOD10A1). https://nsidc.org/data/mod10a1",
    "National Remote Sensing Centre, ISRO. Bhoonidhi and Bhuvan geoportals. https://bhoonidhi.nrsc.gov.in/ ; https://bhuvan.nrsc.gov.in/",
    "RGI Consortium. Randolph Glacier Inventory, version 7.0. https://www.glims.org/rgi_user_guide/",
    "Copernicus Climate Change Service. ERA5-Land reanalysis, Climate Data Store. https://cds.climate.copernicus.eu/",
    "India Meteorological Department. Data Service Portal. https://dsp.imdpune.gov.in/",
    "NASA Global Precipitation Measurement. IMERG precipitation data. https://gpm.nasa.gov/data/imerg",
    "NASA Center for Climate Simulation. NEX-GDDP-CMIP6 downscaled climate projections. https://www.nccs.nasa.gov/services/data-collections/land-based-products/nex-gddp-cmip6",
    "Central Water Commission. https://cwc.gov.in/",
    "India Water Resources Information System (India-WRIS). https://indiawris.gov.in/wris/",
    "National Remote Sensing Centre. Landslide Atlas of India. https://www.nrsc.gov.in/nrscnew/resources_atlas_landslide.php",
]
for i, r in enumerate(refs, start=1):
    S.append(Paragraph(f"[{i}]&nbsp;&nbsp;{r}", ref_style))

import os
if os.environ.get("EXPORT_JSON"):
    # Export the same content as JSON (plus the diagram as PNG) for the Word version.
    import json, subprocess, html
    from html.parser import HTMLParser
    from reportlab.platypus import Spacer as _Sp, PageBreak as _PB
    from reportlab.graphics import renderPDF

    class _Runs(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.runs, self.b, self.i, self.col = [], 0, 0, []
        def handle_starttag(self, tag, attrs):
            if tag == "b": self.b += 1
            elif tag == "i": self.i += 1
            elif tag == "font": self.col.append(dict(attrs).get("color"))
        def handle_endtag(self, tag):
            if tag == "b": self.b -= 1
            elif tag == "i": self.i -= 1
            elif tag == "font" and self.col: self.col.pop()
        def handle_data(self, d):
            d = d.replace("\u00a0", " ")
            c = next((x for x in reversed(self.col) if x), None)
            self.runs.append({"t": d, "b": self.b > 0, "i": self.i > 0, "c": c.lstrip("#") if c else None})

    def runs(markup):
        r = _Runs(); r.feed(markup); r.close()
        return r.runs

    def hexcol(c):
        return c.hexval()[2:].upper() if c is not None else None

    def para(pp):
        st = pp.style
        return {"type": "para", "style": st.name, "align": st.alignment, "runs": runs(pp.text),
                "bold": "B" in st.fontName, "italic": st.fontName.endswith("-I"),
                "color": hexcol(st.textColor), "size": st.fontSize}

    out, img_n = [], 0
    jdir = os.path.dirname(os.environ["EXPORT_JSON"])
    flat = []
    for f in S:
        flat += f._content if isinstance(f, KeepTogether) else [f]
    for f in flat:
        if isinstance(f, Image):
            out.append({"type": "image", "path": f.filename, "w": f.drawWidth, "h": f.drawHeight})
        elif isinstance(f, Paragraph):
            out.append(para(f))
        elif isinstance(f, ListFlowable):
            out.append({"type": "list", "ordered": f._bulletType == "1",
                        "items": [para(li._flowables[0]) for li in f._flowables]})
        elif isinstance(f, Table):
            nr, nc = len(f._cellvalues), len(f._cellvalues[0])
            fills = [[None] * nc for _ in range(nr)]
            for cmd in f._bkgrndcmds:
                _, (sc, sr), (ec, er), colr = cmd[:4]
                sc, ec = sc % nc, ec % nc
                sr, er = sr % nr, er % nr
                for r in range(sr, er + 1):
                    for c in range(sc, ec + 1):
                        fills[r][c] = hexcol(colr)
            rows = []
            for r, row in enumerate(f._cellvalues):
                rows.append([{"p": para(c) if isinstance(c, Paragraph) else {"type": "para", "style": "cell", "align": 0, "runs": runs(str(c))},
                              "fill": fills[r][ci]} for ci, c in enumerate(row)])
            out.append({"type": "table", "widths": [w / W for w in f._colWidths], "rows": rows,
                        "header": f.repeatRows == 1})
        elif isinstance(f, Drawing):
            img_n += 1
            pdfp = os.path.join(jdir, f"fig{img_n}.pdf")
            renderPDF.drawToFile(f, pdfp)
            subprocess.run(["pdftoppm", "-r", "220", "-png", "-singlefile", pdfp, pdfp[:-4]], check=True)
            out.append({"type": "image", "path": pdfp[:-4] + ".png", "w": f.width, "h": f.height})
        elif isinstance(f, _PB):
            out.append({"type": "pagebreak"})
        elif isinstance(f, _Sp):
            out.append({"type": "spacer", "h": f.height})
    json.dump(out, open(os.environ["EXPORT_JSON"], "w"), ensure_ascii=False, indent=1)
    print("exported", os.environ["EXPORT_JSON"])

doc.build(S)
print("built", OUT)
