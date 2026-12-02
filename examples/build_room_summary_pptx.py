#!/usr/bin/env python3
"""Build Fieldglass Observatory Room Completion PowerPoint Deck (12 slides, 16:9).

Generates:
  Fieldglass_Room_Summary.pptx

Uses only verified on-disk assets and JSON metrics from docs/.
"""
from __future__ import annotations

import json
import math
import pathlib
import tempfile
from typing import Optional, Sequence, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageOps
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

# ---------------------------------------------------------------------------
# Paths & Palette (Archival Botanical-Observatory Theme)
# ---------------------------------------------------------------------------
REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS_ROOT = REPO_ROOT / "docs"
OUT_PPTX = REPO_ROOT / "Fieldglass_Room_Summary.pptx"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

# Colors
C_PARCHMENT = RGBColor(0xF7, 0xF4, 0xEC)   # Warm rag paper background
C_CARD      = RGBColor(0xFF, 0xFE, 0xFB)   # Bright paper card
C_CARD_TINT = RGBColor(0xEF, 0xEA, 0xDF)   # Soft warm stone card
C_BORDER    = RGBColor(0xD8, 0xCF, 0xBF)   # Hairline archival border
C_SLATE_BG  = RGBColor(0x11, 0x18, 0x22)   # Deep observatory midnight
C_SLATE_CRD = RGBColor(0x1A, 0x24, 0x33)   # Dark card surface
C_SLATE_BDR = RGBColor(0x2D, 0x3C, 0x52)   # Dark card hairline

C_INK       = RGBColor(0x1B, 0x23, 0x2E)   # Primary dark ink
C_MUTED     = RGBColor(0x55, 0x62, 0x72)   # Secondary muted ink
C_LIGHT_INK = RGBColor(0xF3, 0xEF, 0xE6)   # Primary text on dark slides
C_LIGHT_MUT = RGBColor(0xA6, 0xB4, 0xC6)   # Secondary text on dark slides

C_INDIGO    = RGBColor(0x1E, 0x41, 0x7A)   # Prussian indigo (pen SVGs)
C_COPPER    = RGBColor(0xB8, 0x7A, 0x28)   # Archival copper / brass
C_GOLD      = RGBColor(0xDC, 0xA8, 0x54)   # Bright brass gold (dark slides)
C_RUBY      = RGBColor(0xB9, 0x34, 0x44)   # Telemetry ruby (A_0.020 comb)
C_SAGE      = RGBColor(0x2B, 0x6E, 0x5D)   # Botanical observatory sage
C_TEAL      = RGBColor(0x3E, 0x92, 0x8A)   # Bright teal for dark slides

FONT_SERIF = "Liberation Serif"
FONT_SANS  = "Liberation Sans"
FONT_MONO  = "DejaVu Sans Mono"

TOTAL_SLIDES = 12


# ---------------------------------------------------------------------------
# Data Loading
# ---------------------------------------------------------------------------
def load_specimen_metrics():
    specs = [
        (1,  "Flowers for Zoe",            "Arc I",  DOCS_ROOT / "chiasm/flowers_for_zoe_chiasm_report.json"),
        (2,  "Birds on a Wire & Fig. 57",  "Arc I",  DOCS_ROOT / "specimen2/chiasm/specimen2_chiasm_report.json"),
        (3,  "Linda Hall Science Stacks",  "Arc I",  DOCS_ROOT / "specimen3/chiasm/specimen3_linda_hall_chiasm_report.json"),
        (4,  "Darwin & Azores (1870)",     "Arc II", DOCS_ROOT / "specimen4/chiasm/specimen4_fluid_to_botany_chiasm_report.json"),
        (5,  "BaTiO₃ Spatial Overlay",     "Arc II", DOCS_ROOT / "specimen5/chiasm/specimen5_materials_batio3_chiasm_report.json"),
        (6,  "U.S. Constitution (Clean)",  "Arc II", DOCS_ROOT / "specimen6/chiasm/specimen6_constitution_chiasm_report.json"),
        (7,  "Merzkirch Flow / Fig 2.48",  "Arc II", DOCS_ROOT / "specimen7/chiasm/specimen7_flow_visualization_chiasm_report.json"),
        (8,  "Festschrift Zoller (1993)",  "Arc II", DOCS_ROOT / "specimen8/chiasm/specimen8_festschrift_zoller_chiasm_report.json"),
        (9,  "Let There Be Light (Flag)",  "Arc III",DOCS_ROOT / "specimen9/chiasm/specimen9_let_there_be_light_chiasm_report.json"),
        (10, "Live Studio Screencast",     "Arc III",DOCS_ROOT / "specimen10/chiasm/specimen10_studio_screencast_chiasm_report.json"),
        (11, "ASCE Lifelines & SCADA",     "Arc IV", DOCS_ROOT / "specimen11/chiasm/specimen11_asce_lifelines_chiasm_report.json"),
        (12, "Dr. Helen Biology (Flag)",   "Arc III",DOCS_ROOT / "specimen12/chiasm/specimen12_dr_helen_biology_chiasm_report.json"),
        (13, "Ernst Haeckel Radiolaria",   "Arc IV", DOCS_ROOT / "specimen13/chiasm/specimen13_haeckel_kunstformen_chiasm_report.json"),
        (14, "December Poetry Manuscript", "Arc IV", DOCS_ROOT / "specimen14/chiasm/specimen14_december_poetry_chiasm_report.json"),
        (15, "Star-Spangled Banner Study", "Arc IV", DOCS_ROOT / "specimen15/chiasm/specimen15_star_spangled_banner_chiasm_report.json"),
    ]
    rows = []
    for num, label, arc, path in specs:
        d = json.loads(path.read_text())
        ch = (
            d.get("chiasm_nexus")
            or d.get("chiasm_fig40_nexus")
            or d.get("chiasm_fig57_nexus")
            or d.get("chiasm_corridor_nexus")
            or {}
        )
        rows.append({
            "num": num,
            "label": label,
            "arc": arc,
            "episodes": int(d.get("episode_count", 0)),
            "duration_sec": float(d.get("duration_sec") or 25.0),
            "past_a010": ch.get("past_accessible_volume", 0),
            "future_a010": ch.get("future_accessible_volume", 0),
            "ei_bits": float(ch.get("effective_information_bits", 0.0)),
            "glyph": ch.get("presence_glyph", "^_^"),
            "a_004_mean": d.get("a_004_mean"),
        })
    return rows


# ---------------------------------------------------------------------------
# High-DPI Telemetry Chart Generator (Slide 2)
# ---------------------------------------------------------------------------
def build_telemetry_chart(rows, cache_dir: pathlib.Path) -> pathlib.Path:
    out_png = cache_dir / "telemetry_15_specimens_chart.png"

    arc_colors = {
        "Arc I":   "#2B6E5D",  # Sage
        "Arc II":  "#1E417A",  # Prussian Indigo
        "Arc III": "#B93444",  # Telemetry Ruby (Flagships & Studio)
        "Arc IV":  "#B87A28",  # Archival Copper
    }

    nums = [f"#{r['num']:02d}" for r in rows]
    short_names = [
        "#01 Orchids", "#02 Birds/Fig57", "#03 Linda Hall", "#04 Azores 1870",
        "#05 BaTiO₃", "#06 Constitution", "#07 Merzkirch", "#08 Zoller '93",
        "#09 Light ★", "#10 Studio IDE", "#11 SCADA/ASCE", "#12 Dr. Helen ★",
        "#13 Haeckel", "#14 Poetry", "#15 Anthem",
    ]
    eps = [r["episodes"] for r in rows]
    eis = [r["ei_bits"] for r in rows]
    a4s = [r["a_004_mean"] if r["a_004_mean"] is not None else np.nan for r in rows]
    colors = [arc_colors[r["arc"]] for r in rows]

    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(12.2, 4.15), dpi=300,
        gridspec_kw={"width_ratios": [1.22, 1.0], "wspace": 0.28},
    )
    fig.patch.set_facecolor("#FFFEFB")

    x = np.arange(len(rows))

    # --- Left Panel: Sealed Episodes per Specimen ---
    ax1.set_facecolor("#FFFEFB")
    bars = ax1.bar(x, eps, color=colors, width=0.68, edgecolor="#FFFFFF", linewidth=0.6, zorder=3)
    ax1.grid(axis="y", linestyle="--", linewidth=0.6, color="#DDD5C7", zorder=0)
    ax1.set_axisbelow(True)
    for spine in ["top", "right"]:
        ax1.spines[spine].set_visible(False)
    for spine in ["left", "bottom"]:
        ax1.spines[spine].set_color("#B8AF9F")
        ax1.spines[spine].set_linewidth(0.8)

    for b, val in zip(bars, eps):
        ax1.text(
            b.get_x() + b.get_width() / 2.0, val + 5, f"{val}",
            ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#1B232E",
        )

    ax1.set_xticks(x)
    ax1.set_xticklabels(short_names, rotation=38, ha="right", fontsize=7.8, color="#2B3645")
    ax1.set_ylabel("SHA-256 Sealed Episodes", fontsize=8.8, fontweight="bold", color="#1B232E")
    ax1.set_ylim(0, 318)
    ax1.set_title("Sealed Causal Episodes Across All 15 Specimens (Total = 1,840)", fontsize=10.2, fontweight="bold", color="#1B232E", pad=10, loc="left")

    # Legend patches for Arcs
    from matplotlib.patches import Patch
    legend_handles = [
        Patch(facecolor="#2B6E5D", label="Arc I · Foundations (#1–#3)"),
        Patch(facecolor="#1E417A", label="Arc II · Science & Civic (#4–#8)"),
        Patch(facecolor="#B93444", label="Arc III · Flagships & Studio (#9, #10, #12)"),
        Patch(facecolor="#B87A28", label="Arc IV · Infrastructure, Poetry & Anthem (#11, #13–#15)"),
    ]
    ax1.legend(
        handles=legend_handles, loc="upper left", frameon=True,
        facecolor="#F7F4EC", edgecolor="#D8CFBF", fontsize=6.6, ncol=2,
    )

    # --- Right Panel: Effective Information (bits) + Mean A_0.04 ---
    ax2.set_facecolor("#FFFEFB")
    ax2.grid(axis="y", linestyle="--", linewidth=0.6, color="#DDD5C7", zorder=0)
    for spine in ["top"]:
        ax2.spines[spine].set_visible(False)
    ax2.spines["left"].set_color("#1E417A")
    ax2.spines["bottom"].set_color("#B8AF9F")

    ax2.bar(x, eis, color="#1E417A", alpha=0.82, width=0.58, label="Effective Info EI (bits)", zorder=3)
    ax2.set_ylabel("Effective Information (bits)", fontsize=8.6, fontweight="bold", color="#1E417A")
    ax2.set_ylim(0, 0.31)
    ax2.set_xticks(x)
    ax2.set_xticklabels(nums, fontsize=7.8, color="#2B3645")
    ax2.set_title("Causal Information (EI) & Mean Tonal Complexity A₀.₀₄", fontsize=10.2, fontweight="bold", color="#1B232E", pad=10, loc="left")

    # Annotate top EI peak (clean whitespace below legend)
    ax2.annotate(
        "#02 Peak EI\n0.228 bits", xy=(1, 0.228), xytext=(2.6, 0.214),
        fontsize=7.2, fontweight="bold", color="#1E417A",
        arrowprops=dict(arrowstyle="->", color="#1E417A", lw=0.9),
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#F7F4EC", edgecolor="#1E417A", lw=0.6),
    )

    # Secondary axis: A_0.04 mean (#4-#15)
    ax2b = ax2.twinx()
    ax2b.spines["top"].set_visible(False)
    ax2b.spines["right"].set_color("#B93444")
    valid_x = [i for i, v in enumerate(a4s) if not np.isnan(v)]
    valid_a4 = [a4s[i] for i in valid_x]
    ax2b.plot(
        valid_x, valid_a4, color="#B93444", marker="o", markersize=4.6,
        linewidth=1.8, label="Mean A₀.₀₄ (#4–#15)", zorder=5,
    )
    ax2b.set_ylabel("Mean Kloster A₀.₀₄(p)", fontsize=8.6, fontweight="bold", color="#B93444")
    ax2b.set_ylim(0, 152)
    ax2b.tick_params(axis="y", colors="#B93444", labelsize=8)
    ax2.tick_params(axis="y", colors="#1E417A", labelsize=8)

    # Callouts on A_0.04 line (clean separation from legend & bars)
    ax2b.annotate(
        "#12 Dr. Helen\nA₀.₀₄ = 110.9", xy=(11, 110.85), xytext=(6.2, 114.0),
        fontsize=7.1, fontweight="bold", color="#B93444",
        arrowprops=dict(arrowstyle="->", color="#B93444", lw=0.9),
        bbox=dict(boxstyle="round,pad=0.2", facecolor="#FFF6F7", edgecolor="#B93444", lw=0.6),
    )
    ax2b.annotate(
        "#10 Dark IDE\nA₀.₀₄ = 19.1", xy=(9, 19.11), xytext=(4.8, 12.0),
        fontsize=7.0, fontweight="bold", color="#556272",
        arrowprops=dict(arrowstyle="->", color="#556272", lw=0.8),
        bbox=dict(boxstyle="round,pad=0.2", facecolor="#F7F4EC", edgecolor="#8A94A3", lw=0.6),
    )

    # Combined legend cleanly placed across top of right panel
    h1, l1 = ax2.get_legend_handles_labels()
    h2, l2 = ax2b.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1 + l2, loc="upper center", frameon=True, facecolor="#F7F4EC", edgecolor="#D8CFBF", fontsize=6.9, ncol=2)

    fig.subplots_adjust(left=0.055, right=0.94, top=0.88, bottom=0.23)
    fig.savefig(out_png, dpi=300, facecolor=fig.get_facecolor())
    plt.close(fig)
    return out_png


# ---------------------------------------------------------------------------
# Slide Helper Primitives
# ---------------------------------------------------------------------------
def set_slide_bg(slide, color: RGBColor):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(
    slide, x: float, y: float, w: float, h: float,
    fill: Optional[RGBColor] = None,
    line: Optional[RGBColor] = None,
    line_pt: float = 0.75,
    rounded: bool = False,
    radius: float = 0.04,
):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.shadow.inherit = False
    if rounded and hasattr(shp, "adjustments") and len(shp.adjustments) > 0:
        shp.adjustments[0] = radius
    if fill is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    else:
        shp.fill.background()
    if line is not None:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_pt)
    else:
        shp.line.fill.background()
    return shp


def add_textbox(
    slide, x: float, y: float, w: float, h: float,
    text: str = "",
    font_name: str = FONT_SANS,
    font_size: float = 11.0,
    bold: bool = False,
    italic: bool = False,
    color: RGBColor = C_INK,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
    line_spacing: float = 1.15,
    margin: Tuple[float, float, float, float] = (0.04, 0.04, 0.04, 0.04),
    hyperlink: Optional[str] = None,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin[0])
    tf.margin_right = Inches(margin[1])
    tf.margin_top = Inches(margin[2])
    tf.margin_bottom = Inches(margin[3])

    lines = text.split("\n")
    for idx, line_str in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        run = p.add_run()
        run.text = line_str
        run.font.name = font_name
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = color
    if hyperlink:
        tb.click_action.hyperlink.address = hyperlink
    return tb


def add_bullets(
    slide, x: float, y: float, w: float, h: float,
    items: Sequence[Tuple[str, str]],
    font_size: float = 10.2,
    lead_color: RGBColor = C_INDIGO,
    body_color: RGBColor = C_INK,
    bullet_char: str = "▪  ",
    space_after_pt: float = 4.5,
    line_spacing: float = 1.16,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.03)
    tf.margin_right = Inches(0.03)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after_pt)

        r0 = p.add_run()
        r0.text = bullet_char
        r0.font.name = FONT_SANS
        r0.font.size = Pt(font_size)
        r0.font.bold = True
        r0.font.color.rgb = lead_color

        if lead:
            r1 = p.add_run()
            r1.text = lead + " "
            r1.font.name = FONT_SANS
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = lead_color

        r2 = p.add_run()
        r2.text = body
        r2.font.name = FONT_SANS
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = body_color
    return tb


def add_picture_contain(
    slide, img_path: pathlib.Path,
    x: float, y: float, w: float, h: float,
    frame_fill: Optional[RGBColor] = None,
    frame_line: Optional[RGBColor] = None,
    pad: float = 0.05,
    rounded: bool = True,
):
    """Place an image centered inside (x, y, w, h) preserving exact aspect ratio."""
    if frame_fill is not None or frame_line is not None:
        add_rect(slide, x, y, w, h, fill=frame_fill, line=frame_line, line_pt=0.75, rounded=rounded, radius=0.03)
    with Image.open(img_path) as im:
        iw, ih = im.size
    box_w = max(0.1, w - 2 * pad)
    box_h = max(0.1, h - 2 * pad)
    scale = min(box_w / iw, box_h / ih)
    pw = iw * scale
    ph = ih * scale
    px = x + (w - pw) / 2.0
    py = y + (h - ph) / 2.0
    return slide.shapes.add_picture(str(img_path), Inches(px), Inches(py), width=Inches(pw), height=Inches(ph))


def add_picture_cover(
    slide, img_path: pathlib.Path,
    x: float, y: float, w: float, h: float,
    border_color: Optional[RGBColor] = None,
    anchor: Tuple[float, float] = (0.5, 0.5),
    cache_dir: Optional[pathlib.Path] = None,
):
    """Center-crop image cleanly to exact target aspect ratio so it fills (x,y,w,h) with zero distortion."""
    target_px_w = max(600, int(w * 220))
    target_px_h = max(400, int(h * 220))
    cache_key = f"cover_{img_path.stem}_{target_px_w}x{target_px_h}_{int(anchor[0]*100)}_{int(anchor[1]*100)}.jpg"
    if cache_dir is not None:
        out = cache_dir / cache_key
        if not out.exists():
            with Image.open(img_path) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                fitted = ImageOps.fit(im, (target_px_w, target_px_h), method=Image.Resampling.LANCZOS, centering=anchor)
                fitted.save(out, quality=93)
        pic = slide.shapes.add_picture(str(out), Inches(x), Inches(y), width=Inches(w), height=Inches(h))
    else:
        with tempfile.TemporaryDirectory() as tmp_str:
            out = pathlib.Path(tmp_str) / cache_key
            with Image.open(img_path) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                fitted = ImageOps.fit(im, (target_px_w, target_px_h), method=Image.Resampling.LANCZOS, centering=anchor)
                fitted.save(out, quality=93)
            pic = slide.shapes.add_picture(str(out), Inches(x), Inches(y), width=Inches(w), height=Inches(h))
    if border_color is not None:
        add_rect(slide, x, y, w, h, fill=None, line=border_color, line_pt=0.9, rounded=False)
    return pic


def add_header_footer(
    slide, slide_num: int, eyebrow: str, title: str, subtitle: str = "",
    dark: bool = False, accent: RGBColor = C_INDIGO,
):
    ink = C_LIGHT_INK if dark else C_INK
    mut = C_LIGHT_MUT if dark else C_MUTED
    rule = C_SLATE_BDR if dark else C_BORDER

    # Top thin accent bar across slide edge
    add_rect(slide, 0, 0, 13.333, 0.06, fill=accent, line=None)

    # Eyebrow
    add_textbox(
        slide, 0.55, 0.22, 9.5, 0.24,
        text=eyebrow.upper(),
        font_name=FONT_MONO, font_size=8.2, bold=True, color=accent,
        margin=(0, 0, 0, 0),
    )
    # Main Title
    add_textbox(
        slide, 0.55, 0.44, 12.2, 0.48,
        text=title,
        font_name=FONT_SERIF, font_size=23.5, bold=True, color=ink,
        margin=(0, 0, 0, 0),
    )
    if subtitle:
        add_textbox(
            slide, 0.55, 0.91, 12.2, 0.30,
            text=subtitle,
            font_name=FONT_SANS, font_size=10.8, color=mut,
            margin=(0, 0, 0, 0),
        )
        rule_y = 1.24
    else:
        rule_y = 0.96

    # Header hairline
    add_rect(slide, 0.55, rule_y, 12.23, 0.015, fill=rule, line=None)

    # Footer hairline & metadata
    add_rect(slide, 0.55, 7.08, 12.23, 0.012, fill=rule, line=None)
    add_textbox(
        slide, 0.55, 7.13, 9.2, 0.25,
        text="Fieldglass Observatory  ·  Nicholas-Michael-Kloster/fieldglass  ·  Nov 26, 2026",
        font_name=FONT_MONO, font_size=7.8, color=mut, margin=(0, 0, 0, 0),
    )
    add_textbox(
        slide, 11.4, 7.13, 1.38, 0.25,
        text=f"{slide_num:02d} / {TOTAL_SLIDES:02d}",
        font_name=FONT_MONO, font_size=8.2, bold=True, color=accent,
        align=PP_ALIGN.RIGHT, margin=(0, 0, 0, 0),
    )


def add_badge(slide, x: float, y: float, w: float, h: float, text: str, bg: RGBColor, fg: RGBColor = C_LIGHT_INK, font_size: float = 8.0):
    add_rect(slide, x, y, w, h, fill=bg, line=None, rounded=True, radius=0.35)
    add_textbox(
        slide, x, y, w, h, text=text,
        font_name=FONT_MONO, font_size=font_size, bold=True, color=fg,
        align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin=(0.04, 0.04, 0.0, 0.0),
    )


# ---------------------------------------------------------------------------
# Individual Slides (1–12)
# ---------------------------------------------------------------------------
def build_slide_01_cover(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_SLATE_BG)

    # Subtle framing accents
    add_rect(slide, 0, 0, 13.333, 0.09, fill=C_GOLD, line=None)
    add_rect(slide, 0.42, 0.36, 12.49, 6.78, fill=None, line=C_SLATE_BDR, line_pt=1.0)
    add_rect(slide, 0.55, 0.55, 0.07, 5.45, fill=C_GOLD, line=None)

    # Eyebrow badge
    add_badge(slide, 0.85, 0.72, 3.65, 0.32, "ROOM COMPLETION DOSSIER  ·  NOV 26, 2026", C_SLATE_CRD, C_GOLD, 8.2)
    add_rect(slide, 0.85, 0.72, 3.65, 0.32, fill=None, line=C_GOLD, line_pt=0.75, rounded=True, radius=0.35)

    # Main Title
    add_textbox(
        slide, 0.85, 1.24, 6.65, 1.55,
        text="Fieldglass\nObservatory",
        font_name=FONT_SERIF, font_size=46, bold=True, color=C_LIGHT_INK,
        line_spacing=1.02, margin=(0, 0, 0, 0),
    )

    # Subtitle
    add_textbox(
        slide, 0.85, 2.90, 6.45, 0.95,
        text="From First Botanical Orchid Plate to 15 Live Public Specimens:\nKloster A_τ(p) Telemetry, Vector Engravings, Tactile Braille,\nand SHA-256 Sealed GEM Causal Chiasms.",
        font_name=FONT_SANS, font_size=13.5, color=C_LIGHT_MUT, line_spacing=1.32, margin=(0, 0, 0, 0),
    )

    # Divider rule
    add_rect(slide, 0.85, 4.02, 5.8, 0.02, fill=C_GOLD, line=None)

    # 4 compact highlight counters on cover
    cover_stats = [
        ("15", "Live Specimens"),
        ("150.7m", "4K Field Footage"),
        ("1,840", "Sealed Episodes"),
        ("27 / 28", "SVGs & Braille"),
    ]
    for i, (val, lbl) in enumerate(cover_stats):
        cx = 0.85 + i * 1.56
        add_rect(slide, cx, 4.24, 1.44, 0.98, fill=C_SLATE_CRD, line=C_SLATE_BDR, line_pt=0.75, rounded=True, radius=0.08)
        add_textbox(slide, cx, 4.33, 1.44, 0.44, val, FONT_SERIF, 21, True, color=C_GOLD, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))
        add_textbox(slide, cx, 4.82, 1.44, 0.32, lbl, FONT_SANS, 8.8, False, color=C_LIGHT_MUT, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    # URL & attribution block
    add_textbox(
        slide, 0.85, 5.52, 6.45, 0.42,
        text="https://nicholas-michael-kloster.github.io/fieldglass/",
        font_name=FONT_MONO, font_size=10.5, bold=True, color=C_TEAL, margin=(0, 0, 0, 0),
        hyperlink="https://nicholas-michael-kloster.github.io/fieldglass/",
    )
    add_textbox(
        slide, 0.85, 5.90, 6.45, 0.65,
        text="Nicholas Michael Kloster  ·  With Dr. Helen Ruth Horkan\nGitHub: Nicholas-Michael-Kloster/fieldglass  &  Nicholas-Michael-Kloster/Zoe\nContract: executed=False  ·  sentience_claimed=False  ·  HTTP 200 Verified",
        font_name=FONT_MONO, font_size=8.4, color=C_LIGHT_MUT, line_spacing=1.35, margin=(0, 0, 0, 0),
    )

    # Right Hero Triptych (3 signature museum engravings built in this room!)
    # Card 1 (top-left of triptych): Specimen #15 Great Seal Obverse
    add_picture_contain(
        slide, DOCS_ROOT / "specimen15/assets/great_seal_e_pluribus_unum_svg_preview.png",
        7.55, 0.68, 2.52, 3.05, frame_fill=C_CARD, frame_line=C_GOLD, pad=0.07,
    )
    add_textbox(slide, 7.55, 3.76, 2.52, 0.26, "#15 Great Seal Obverse (1782)", FONT_MONO, 7.8, True, color=C_GOLD, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    # Card 2 (top-right): Specimen #14 The Yellow House Prussian Indigo
    add_picture_contain(
        slide, DOCS_ROOT / "specimen14/assets/yellow_house_pen_drawing_indigo_svg_preview.png",
        10.22, 0.68, 2.42, 3.05, frame_fill=C_CARD, frame_line=C_SLATE_BDR, pad=0.07,
    )
    add_textbox(slide, 10.22, 3.76, 2.42, 0.26, "#14 The Yellow House (Indigo)", FONT_MONO, 7.8, True, color=C_LIGHT_MUT, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    # Card 3 (bottom-left): Specimen #12 Dr. Helen Chalkboard Jellyfish
    add_picture_contain(
        slide, DOCS_ROOT / "specimen12/assets/helen_chalkboard_jellyfish_svg_preview.png",
        7.55, 4.14, 2.52, 2.50, frame_fill=C_CARD, frame_line=C_SLATE_BDR, pad=0.07,
    )
    add_textbox(slide, 7.55, 6.67, 2.52, 0.26, "#12 HELEN :) Chalkboard Jellyfish", FONT_MONO, 7.6, True, color=C_LIGHT_MUT, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    # Card 4 (bottom-right): Specimen #13 Haeckel Phaeodaria
    add_picture_contain(
        slide, DOCS_ROOT / "specimen13/assets/haeckel_phaeodaria_radiolaria_svg_preview.png",
        10.22, 4.14, 2.42, 2.50, frame_fill=C_CARD, frame_line=C_SLATE_BDR, pad=0.07,
    )
    add_textbox(slide, 10.22, 6.67, 2.42, 0.26, "#13 Haeckel Tafel 1 Phaeodaria", FONT_MONO, 7.6, True, color=C_LIGHT_MUT, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))


def build_slide_02_metrics(prs: Presentation, rows, chart_png: pathlib.Path):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_PARCHMENT)
    add_header_footer(
        slide, 2,
        "01 · Quantitative Summary",
        "By the Numbers: The Complete Fieldglass Archive",
        "Every artifact built from raw Pixel 7 4K recordings & desktop telemetry, verified locally and live on GitHub Pages.",
        dark=False, accent=C_INDIGO,
    )

    # 6 KPI cards across the top
    kpis = [
        ("15", "Live Specimens", "10 commits · 100% HTTP 200", C_INDIGO),
        ("150.7 min", "Raw 4K Footage", "Distilled into 15 HUD films", C_COPPER),
        ("1,840", "Sealed Episodes", "SHA-256 GEM Causal Chiasms", C_RUBY),
        ("83", "Curated 4K Plates", "Peak-sharpness upright frames", C_SAGE),
        ("27 / 28", "SVGs & Braille", "42 total SVGs incl. Chiasms", C_INDIGO),
        ("360.1 MB", "Total Archive Size", "350 files · 0 > 50 MB · 295 links", C_SAGE),
    ]
    cw = 1.93
    gap = 0.13
    for i, (val, lbl, sub, acc) in enumerate(kpis):
        x = 0.55 + i * (cw + gap)
        add_rect(slide, x, 1.38, cw, 1.18, fill=C_CARD, line=C_BORDER, line_pt=0.75, rounded=True, radius=0.06)
        add_rect(slide, x, 1.38, cw, 0.06, fill=acc, line=None)
        add_textbox(slide, x + 0.08, 1.50, cw - 0.16, 0.42, val, FONT_SERIF, 21.5, True, color=acc, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))
        add_textbox(slide, x + 0.08, 1.94, cw - 0.16, 0.24, lbl, FONT_SANS, 9.6, True, color=C_INK, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))
        add_textbox(slide, x + 0.06, 2.20, cw - 0.12, 0.30, sub, FONT_SANS, 7.6, False, color=C_MUTED, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    # Chart card
    add_picture_contain(
        slide, chart_png,
        0.55, 2.70, 12.23, 4.24,
        frame_fill=C_CARD, frame_line=C_BORDER, pad=0.06, rounded=True,
    )


def build_slide_03_architecture(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_PARCHMENT)
    add_header_footer(
        slide, 3,
        "02 · Observatory Architecture",
        "The End-to-End Fieldglass Pipeline & Scientific Contract",
        "Every raw field video passes through a deterministic 5-stage pipeline before touching public GitHub Pages.",
        dark=False, accent=C_SAGE,
    )

    stages = [
        ("01", "Pixel 7 & Studio Capture", C_SAGE,
         "4K 30–120fps videos pulled via adb from research.zoetic.zoe trip_share + live Linux desktop screencasts."),
        ("02", "Privacy & Rotation Audit", C_RUBY,
         "Mandatory frame & audio screening (zero secrets/PII), auto-180° flip correction & upright EXIF calibration."),
        ("03", "Kloster A_τ(p) Telemetry", C_INDIGO,
         "16:9 HUD films with real-time tonal complexity A_τ(p_t), ruby A_0.020 impulse comb & full voice or timelapse."),
        ("04", "Vector SVG & 2×4 Braille", C_COPPER,
         "Domain-tuned contour extraction (copperplate, red-channel indigo, inverted chalk) + 72-col tactile Braille."),
        ("05", "GEM Chiasm & Live Sync", C_SAGE,
         "SHA-256 sealed causal nexus diagrams, pytest + 295-link checks, GitHub Pages, Zoe README & Pixel 7 mirror."),
    ]
    sw = 2.25
    gap = 0.245
    y0 = 1.48
    sh = 2.68
    for i, (num, title, acc, desc) in enumerate(stages):
        x = 0.55 + i * (sw + gap)
        add_rect(slide, x, y0, sw, sh, fill=C_CARD, line=C_BORDER, line_pt=0.8, rounded=True, radius=0.06)
        add_rect(slide, x, y0, sw, 0.08, fill=acc, line=None)
        add_badge(slide, x + 0.14, y0 + 0.20, 0.52, 0.28, num, acc, C_LIGHT_INK, 9.0)
        add_textbox(slide, x + 0.14, y0 + 0.58, sw - 0.28, 0.56, title, FONT_SERIF, 13.5, True, color=C_INK, line_spacing=1.1, margin=(0, 0, 0, 0))
        add_textbox(slide, x + 0.14, y0 + 1.18, sw - 0.28, 1.38, desc, FONT_SANS, 9.6, False, color=C_MUTED, line_spacing=1.28, margin=(0, 0, 0, 0))
        if i < len(stages) - 1:
            ax = x + sw + 0.04
            add_textbox(slide, ax, y0 + 1.10, 0.18, 0.42, "→", FONT_SANS, 16, True, color=C_COPPER, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    # Bottom 2 cards: Mathematical Telemetry Core & Grounded Epistemic Contract
    # Left Card
    add_rect(slide, 0.55, 4.40, 6.25, 2.48, fill=C_SLATE_BG, line=C_GOLD, line_pt=0.9, rounded=True, radius=0.05)
    add_textbox(slide, 0.78, 4.54, 5.8, 0.30, "KLOSTER ACCESSIBLE VOLUME & GEM CAUSAL CHIASM", FONT_MONO, 8.6, True, color=C_GOLD, margin=(0, 0, 0, 0))
    add_textbox(
        slide, 0.78, 4.92, 5.82, 0.36,
        "A_τ(p) = #{ i : p_i ≥ τ }   ·   EI = D_KL( P_future || P_unif )",
        FONT_MONO, 9.8, True, color=C_LIGHT_INK, margin=(0, 0, 0, 0),
    )
    add_bullets(
        slide, 0.78, 5.38, 5.8, 1.40,
        [
            ("Tonal Complexity:", "Counts accessible histogram states above threshold τ (0.004 fine ink, 0.020 impulse comb, 0.10 macro-repertoire)."),
            ("Causal Chiasm:", "Compares past vs. future state repertoires around each specimen's semantic nexus, producing an invariant & presence glyph (^_^)."),
        ],
        font_size=9.5, lead_color=C_GOLD, body_color=C_LIGHT_MUT, space_after_pt=5.0,
    )

    # Right Card
    add_rect(slide, 7.02, 4.40, 5.76, 2.48, fill=C_CARD, line=C_BORDER, line_pt=0.85, rounded=True, radius=0.05)
    add_rect(slide, 7.02, 4.40, 5.76, 0.07, fill=C_INDIGO, line=None)
    add_textbox(slide, 7.24, 4.58, 5.3, 0.30, "GROUNDED SCIENTIFIC & PRIVACY CONTRACT", FONT_MONO, 8.6, True, color=C_INDIGO, margin=(0, 0, 0, 0))
    add_bullets(
        slide, 7.24, 4.94, 5.32, 1.82,
        [
            ("Zero Overclaims:", "Every JSON telemetry bundle enforces executed=False, sentience_claimed=False, and tokens_used=0."),
            ("Cryptographic Sealing:", "All 15 Chiasm reports carry SHA-256 scene hashes and reproducible build scripts in examples/."),
            ("Strict Web Budget:", "Every asset under docs/ stays under 50 MB (25.75 MB max), with 295/295 verified relative links & 5/5 pytest passing."),
        ],
        font_size=9.6, lead_color=C_INDIGO, body_color=C_INK, space_after_pt=5.5,
    )


def build_slide_04_catalog(prs: Presentation, rows):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_PARCHMENT)
    add_header_footer(
        slide, 4,
        "03 · Complete Specimen Index",
        "All 15 Live Fieldglass Specimens Across Four Thematic Arcs",
        "Every specimen ships with curated 4K plates, telemetry video, vector SVG engravings, 2×4 Braille, and a sealed Chiasm.",
        dark=False, accent=C_COPPER,
    )

    # 4 vertical Arc columns
    arcs = [
        ("ARC I · FOUNDATIONS", "Specimens #1 – #3", C_SAGE, [
            ("#01", "Flowers for Zoe", "26 ep · 5→6 · EI 0.044",
             "Orchids of Guatemala & Belize; Fig. 30 Spiranthes elata (G. W. Dillon) botanical ink engraving."),
            ("#02", "Birds on a Wire & Fig. 57", "197 ep · 13m 06s · Peak EI 0.228",
             "Blue-pen field notebook sketch + Blanche Ames Fig. 57 Stelis leucopogon botanical plate."),
            ("#03", "Linda Hall Science Stacks", "20 ep · Kansas City, MO",
             "4K stacks corridor Braille + Fig. 1 MK-521 affinity chromatography elution vector plate."),
        ]),
        ("ARC II · SCIENCE & CIVIC", "Specimens #4 – #8", C_INDIGO, [
            ("#04", "Darwin & Azores (1870)", "121 ep · 9m 40s · A 94.0",
             "Laminar-turbulent transition to Godman/Watson 1870 Azores map & Pico altitude zonation."),
            ("#05", "BaTiO₃ Spatial Overlay", "50 ep · 4m 07s · A 99.0",
             "Perovskite crystal lattice & shear piezo accelerometer wave-dispersion engineering plates."),
            ("#06", "U.S. Constitution (Clean)", "32 ep · 2m 06s · Scrubbed",
             "Privacy-scrubbed Constitution embossed cover & Declaration of Independence vector plate."),
            ("#07", "Merzkirch Flow (1987)", "49 ep · 4m 04s · A 95.0",
             "Linda Hall Ex Libris crest + Fig. 2.48 cross-hatched supersonic ablation cone."),
            ("#08", "Festschrift Zoller (1993)", "141 ep · 11m 15s · EI 0.103",
             "Blank-journal baseline, Kull sociocultural hex wheel & post-glacial Alpine map."),
        ]),
        ("ARC III · FLAGSHIPS & STUDIO", "Specimens #9, #10 & #12", C_RUBY, [
            ("#09", "Let There Be Light ★", "181 ep · 15m 04s · Flagship",
             "Nick & Dr. Helen Ruth Horkan: Ogham Doctor script, Thomas Moore Irish Harp & studio light."),
            ("#10", "Live Studio Screencast", "152 ep · 13m 28s · A 19.1",
             "Fieldglass building itself: parallel NVMe pipelines, autofs fix & studio wave portrait."),
            ("#12", "Dr. Helen Biology ★", "237 ep · 19m 44s · Peak A 110.9",
             "Full real-time voice masterclass on stem cells & chromatin + HELEN :) Chalkboard Jellyfish."),
        ]),
        ("ARC IV · LIFE, INK & ANTHEM", "Specimens #11, #13 – #15", C_COPPER, [
            ("#11", "ASCE Lifelines & SCADA", "158 ep · 21m 44s (3 Parts)",
             "Earthquake civil infrastructure, SCADA control rooms, Fig. 16.1 Fuel Lifeline & Fig. 11.69 Trusses."),
            ("#13", "Ernst Haeckel Radiolaria", "174 ep · 17m 54s + Full MP3",
             "Kunstformen der Natur copperplates: Tafel 1 Phaeodaria starburst & Hexagonal Honeycomb."),
            ("#14", "December Poetry Manuscript", "168 ep · 16m 47s · Indigo",
             "Blue ballpoint pen poetry: \"The Yellow House\" sketch, \"Hands\" & \"Scribbling Immortality\"."),
            ("#15", "Star-Spangled Banner", "134 ep · 71.2s 1.0× · A 103.2",
             "Brass-band impulse study across 50+ icons + matched Obverse & Reverse 1782 Great Seals."),
        ]),
    ]

    col_w = 2.94
    col_gap = 0.156
    for ci, (hdr, sub, acc, entries) in enumerate(arcs):
        cx = 0.55 + ci * (col_w + col_gap)
        add_rect(slide, cx, 1.38, col_w, 5.56, fill=C_CARD, line=C_BORDER, line_pt=0.75, rounded=True, radius=0.04)
        add_rect(slide, cx, 1.38, col_w, 0.52, fill=acc, line=None)
        add_textbox(slide, cx + 0.12, 1.43, col_w - 0.24, 0.24, hdr, FONT_MONO, 8.4, True, color=C_LIGHT_INK, margin=(0, 0, 0, 0))
        add_textbox(slide, cx + 0.12, 1.66, col_w - 0.24, 0.20, sub, FONT_SANS, 8.2, False, color=C_LIGHT_INK, margin=(0, 0, 0, 0))

        # Place entries evenly in column
        avail_h = 4.92
        n = len(entries)
        step = avail_h / n
        for ei, (num, title, stat, desc) in enumerate(entries):
            ey = 1.98 + ei * step
            if ei > 0:
                add_rect(slide, cx + 0.12, ey - 0.04, col_w - 0.24, 0.01, fill=C_BORDER, line=None)
            # Badge + title
            add_badge(slide, cx + 0.12, ey + 0.03, 0.42, 0.22, num, acc, C_LIGHT_INK, 7.6)
            add_textbox(slide, cx + 0.60, ey + 0.01, col_w - 0.70, 0.26, title, FONT_SANS, 9.6 if n <= 4 else 8.9, True, color=C_INK, margin=(0, 0, 0, 0))
            add_textbox(slide, cx + 0.12, ey + 0.27, col_w - 0.24, 0.19, stat, FONT_MONO, 7.2, True, color=acc, margin=(0, 0, 0, 0))
            add_textbox(
                slide, cx + 0.12, ey + 0.46, col_w - 0.24, step - 0.52,
                desc, FONT_SANS, 8.2 if n <= 4 else 7.6, False, color=C_MUTED, line_spacing=1.15, margin=(0, 0, 0, 0),
            )


def build_slide_05_gallery_1_8(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_PARCHMENT)
    add_header_footer(
        slide, 5,
        "04 · Arcs I & II Visual Gallery",
        "Botanical Plates, Linda Hall Science Stacks, Physics & Civic Artifacts (#1 – #8)",
        "Eight vector SVG engravings distilled directly from 4K handheld library & field captures - each paired with 2×4 Braille.",
        dark=False, accent=C_INDIGO,
    )

    items = [
        ("#01", "Spiranthes elata (G. W. Dillon)", "Orchids of Guatemala & Belize",
         DOCS_ROOT / "assets/fig30_spiranthes_elata_svg_preview.png", C_SAGE),
        ("#02", "Birds on a Wire (Indigo Pen)", "Field Notebook · Peak EI 0.228",
         DOCS_ROOT / "specimen2/assets/nick_birds_on_a_wire_svg_preview.png", C_INDIGO),
        ("#03", "Fig. 1 Affinity Chromatography", "Linda Hall Science Stacks, KC",
         DOCS_ROOT / "specimen3/assets/linda_hall_fig1_chromatography_svg_preview.png", C_SAGE),
        ("#04", "Azores Map (Godman, 1870)", "Darwin, Hooker & Watson",
         DOCS_ROOT / "specimen4/assets/godman_azores_map_1870_svg_preview.png", C_COPPER),
        ("#05", "BaTiO₃ Perovskite Crystal", "Wave Dispersion & Piezo Array",
         DOCS_ROOT / "specimen5/assets/batio3_perovskite_crystal_svg_preview.png", C_INDIGO),
        ("#06", "\"We the People\" Preamble", "Privacy-Scrubbed U.S. Constitution",
         DOCS_ROOT / "specimen6/assets/declaration_of_independence_plate_svg_preview.png", C_RUBY),
        ("#07", "Fig. 2.48 Ablation Cone", "Merzkirch Flow Visualization '87",
         DOCS_ROOT / "specimen7/assets/fig248_crosshatched_ablation_cone_svg_preview.png", C_COPPER),
        ("#08", "Kull Sociocultural Hex Wheel", "Festschrift Zoller (1993)",
         DOCS_ROOT / "specimen8/assets/kull_sociocultural_hex_wheel_svg_preview.png", C_SAGE),
    ]

    cols, rows_n = 4, 2
    cw = 2.92
    ch = 2.68
    gx = 0.18
    gy = 0.18
    for idx, (num, title, sub, img_p, acc) in enumerate(items):
        r, c = divmod(idx, cols)
        x = 0.55 + c * (cw + gx)
        y = 1.40 + r * (ch + gy)
        add_rect(slide, x, y, cw, ch, fill=C_CARD, line=C_BORDER, line_pt=0.75, rounded=True, radius=0.05)
        add_picture_contain(slide, img_p, x + 0.08, y + 0.08, cw - 0.16, 1.98, frame_fill=C_CARD_TINT, frame_line=None, pad=0.04, rounded=False)
        add_badge(slide, x + 0.10, y + 2.13, 0.42, 0.22, num, acc, C_LIGHT_INK, 7.6)
        add_textbox(slide, x + 0.58, y + 2.11, cw - 0.66, 0.26, title, FONT_SANS, 9.0, True, color=C_INK, margin=(0, 0, 0, 0))
        add_textbox(slide, x + 0.10, y + 2.38, cw - 0.20, 0.24, sub, FONT_SANS, 8.0, False, color=C_MUTED, margin=(0, 0, 0, 0))


def build_slide_06_flagships_helen(prs: Presentation, cache_dir: pathlib.Path):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_SLATE_BG)
    add_header_footer(
        slide, 6,
        "05 · Flagship Collaborations",
        "Dr. Helen Ruth Horkan - Let There Be Light (#9) & Stem Cell Lecture (#12)",
        "Two flagship specimens blending live scientific lecture voice, Haeckel-inspired chalkboard art, Ogham script & causal telemetry.",
        dark=True, accent=C_GOLD,
    )

    # Left top: Specimen #12 HUD Poster (16:9)
    add_rect(slide, 0.55, 1.42, 6.25, 3.68, fill=C_SLATE_CRD, line=C_GOLD, line_pt=0.9, rounded=True, radius=0.04)
    add_picture_contain(slide, DOCS_ROOT / "specimen12/video/specimen12_poster.png", 0.65, 1.50, 6.05, 3.22, pad=0.02, rounded=False)
    add_textbox(
        slide, 0.68, 4.78, 6.02, 0.24,
        "Specimen #12 HUD · 19m 44s Real-Time Voice (25.75 MB) · 237 Ep · Peak A₀.₀₄ = 110.85",
        FONT_MONO, 7.3, True, color=C_GOLD, margin=(0, 0, 0, 0),
    )

    # Left bottom: Key Highlights Box
    add_rect(slide, 0.55, 5.22, 6.25, 1.72, fill=C_SLATE_CRD, line=C_SLATE_BDR, line_pt=0.75, rounded=True, radius=0.04)
    add_bullets(
        slide, 0.72, 5.32, 5.92, 1.55,
        [
            ("Highest Complexity in Archive:", "Specimen #12 spans 237 sealed episodes with mean A₀.₀₄ = 110.85 and EI = 0.0876 bits across stem cells, gastrulation & chromatin."),
            ("Inverted-Chalk Vector Extraction:", "Extracted unobstructed \"HELEN :)\" Chalkboard Jellyfish from frame 16:39 via slate autocontrast inversion."),
            ("Specimen #9 Companion Flagship:", "15m 04s collaboration (181 ep) featuring Ogham Doctor script & Thomas Moore's Irish Harp cover."),
        ],
        font_size=9.1, lead_color=C_GOLD, body_color=C_LIGHT_MUT, space_after_pt=4.0, line_spacing=1.14,
    )

    # Right column: 3 rich visual plates
    # Top-Right-1: Chalkboard Jellyfish SVG
    add_picture_contain(
        slide, DOCS_ROOT / "specimen12/assets/helen_chalkboard_jellyfish_svg_preview.png",
        7.02, 1.42, 3.00, 2.74, frame_fill=C_CARD, frame_line=C_GOLD, pad=0.06,
    )
    add_textbox(slide, 7.02, 4.20, 3.00, 0.26, "#12 HELEN :) Chalkboard Jellyfish SVG", FONT_MONO, 7.7, True, color=C_GOLD, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    # Top-Right-2: Specimen #9 Nick & Helen Let There Be Light Photo
    add_rect(slide, 10.18, 1.42, 2.60, 2.74, fill=C_SLATE_CRD, line=C_SLATE_BDR, line_pt=0.8, rounded=True, radius=0.04)
    add_picture_cover(slide, DOCS_ROOT / "specimen9/plates/06_nick_and_helen_let_there_be_light.jpg", 10.26, 1.50, 2.44, 2.58, border_color=C_SLATE_BDR, anchor=(0.5, 0.62), cache_dir=cache_dir)
    add_textbox(slide, 10.18, 4.20, 2.60, 0.26, "#09 Let There Be Light", FONT_MONO, 7.7, True, color=C_LIGHT_MUT, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    # Bottom-Right: Specimen #12 GEM Causal Chiasm (seamlessly framed in dark slate)
    add_picture_contain(
        slide, DOCS_ROOT / "specimen12/chiasm/specimen12_dr_helen_biology_chiasm.png",
        7.02, 4.52, 5.76, 2.42, frame_fill=C_SLATE_CRD, frame_line=C_SLATE_BDR, pad=0.05,
    )


def build_slide_07_lifelines_haeckel(prs: Presentation, cache_dir: pathlib.Path):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_PARCHMENT)
    add_header_footer(
        slide, 7,
        "06 · Critical Infrastructure & Natural History",
        "ASCE Lifelines & SCADA (#11)  ·  Ernst Haeckel Kunstformen der Natur (#13)",
        "Pairing civil lifelines that sustain everyday society with 19th-century copperplate marine geometry.",
        dark=False, accent=C_COPPER,
    )

    # --- Left Panel: Specimen #11 ASCE Lifelines & SCADA ---
    add_rect(slide, 0.55, 1.40, 5.98, 5.54, fill=C_CARD, line=C_BORDER, line_pt=0.85, rounded=True, radius=0.05)
    add_rect(slide, 0.55, 1.40, 5.98, 0.08, fill=C_INDIGO, line=None)
    add_badge(slide, 0.72, 1.58, 1.25, 0.25, "SPECIMEN #11", C_INDIGO, C_LIGHT_INK, 8.0)
    add_textbox(slide, 2.06, 1.55, 4.30, 0.32, "ASCE Post-Earthquake Lifelines (3 Parts)", FONT_SERIF, 13.5, True, color=C_INK, margin=(0, 0, 0, 0))
    add_textbox(
        slide, 0.72, 1.90, 5.64, 0.24,
        "21m 44s Raw 4K  ·  12.0 MB 16:9 HUD  ·  158 Episodes  ·  Past→Future A₀.₁₀: 7→6",
        FONT_MONO, 7.7, True, color=C_INDIGO, margin=(0, 0, 0, 0),
    )

    # Top photo: Ch. 18 Lock SCADA control room
    add_picture_cover(slide, DOCS_ROOT / "specimen11/plates/04_ch18_lock_scada_control_room.jpg", 0.72, 2.20, 5.64, 1.96, border_color=C_BORDER, cache_dir=cache_dir)
    add_textbox(slide, 0.72, 4.18, 5.64, 0.20, "Plate 04 · Ch. 18 Navigation Lock SCADA Control Room & Telemetry Panels", FONT_SANS, 7.8, False, color=C_MUTED, margin=(0, 0, 0, 0))

    # Bottom twin SVGs
    add_picture_contain(slide, DOCS_ROOT / "specimen11/assets/asce_fig16_1_liquid_fuel_lifeline_svg_preview.png", 0.72, 4.44, 2.74, 1.88, frame_fill=C_CARD_TINT, frame_line=C_BORDER, pad=0.04)
    add_textbox(slide, 0.72, 6.34, 2.74, 0.20, "Fig. 16.1 Liquid Fuel Lifeline SVG", FONT_MONO, 7.3, True, color=C_INK, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    add_picture_contain(slide, DOCS_ROOT / "specimen11/assets/asce_fig11_69_highway_sign_truss_svg_preview.png", 3.62, 4.44, 2.74, 1.88, frame_fill=C_CARD_TINT, frame_line=C_BORDER, pad=0.04)
    add_textbox(slide, 3.62, 6.34, 2.74, 0.20, "Fig. 11.69 Highway Sign Trusses SVG", FONT_MONO, 7.3, True, color=C_INK, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    add_textbox(
        slide, 0.72, 6.56, 5.64, 0.34,
        "Auto-180° phone orientation flip at 25.5s detected & corrected; highlights why ICS/SCADA systems matter to everyday life.",
        FONT_SANS, 8.2, True, color=C_MUTED, margin=(0, 0, 0, 0),
    )

    # --- Right Panel: Specimen #13 Ernst Haeckel ---
    add_rect(slide, 6.80, 1.40, 5.98, 5.54, fill=C_CARD, line=C_BORDER, line_pt=0.85, rounded=True, radius=0.05)
    add_rect(slide, 6.80, 1.40, 5.98, 0.08, fill=C_COPPER, line=None)
    add_badge(slide, 6.97, 1.58, 1.25, 0.25, "SPECIMEN #13", C_COPPER, C_LIGHT_INK, 8.0)
    add_textbox(slide, 8.31, 1.55, 4.30, 0.32, "Ernst Haeckel - Kunstformen der Natur", FONT_SERIF, 13.5, True, color=C_INK, margin=(0, 0, 0, 0))
    add_textbox(
        slide, 6.97, 1.90, 5.64, 0.24,
        "17m 54s Raw 4K  ·  18.5× Reel + Full Studio Dialogue MP3  ·  174 Ep  ·  A₀.₀₄ = 101.8",
        FONT_MONO, 7.7, True, color=C_COPPER, margin=(0, 0, 0, 0),
    )

    # Two grand Haeckel SVGs side by side
    add_picture_contain(slide, DOCS_ROOT / "specimen13/assets/haeckel_phaeodaria_radiolaria_svg_preview.png", 6.97, 2.22, 2.74, 3.08, frame_fill=C_CARD_TINT, frame_line=C_BORDER, pad=0.05)
    add_textbox(slide, 6.97, 5.34, 2.74, 0.22, "Tafel 1 · Phaeodaria Starburst SVG", FONT_MONO, 7.4, True, color=C_INK, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    add_picture_contain(slide, DOCS_ROOT / "specimen13/assets/haeckel_hexagonal_tessellation_svg_preview.png", 9.87, 2.22, 2.74, 3.08, frame_fill=C_CARD_TINT, frame_line=C_BORDER, pad=0.05)
    add_textbox(slide, 9.87, 5.34, 2.74, 0.22, "Hexagonal Honeycomb Lattice SVG", FONT_MONO, 7.4, True, color=C_INK, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    # Bottom technical note box inside card
    add_rect(slide, 6.97, 5.66, 5.64, 1.14, fill=C_PARCHMENT, line=C_BORDER, line_pt=0.65, rounded=True, radius=0.05)
    add_bullets(
        slide, 7.10, 5.74, 5.38, 1.00,
        [
            ("Double-Page Rotation Audit:", "Visual inspection caught upside-down captions on plates 3–6 (90°→270° fix) & tightened lattice crop."),
            ("Dual-Track Archival Audio:", "Pairs a fast 18.5× telemetry reel (14.6 MB) with the full 17m 54s studio dialogue MP3 (4.3 MB)."),
        ],
        font_size=8.6, lead_color=C_COPPER, body_color=C_INK, space_after_pt=4.0,
    )


def build_slide_08_poetry_studio(prs: Presentation, cache_dir: pathlib.Path):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_PARCHMENT)
    add_header_footer(
        slide, 8,
        "07 · Handwritten Ink & Meta-Studio Capture",
        "December Poetry Manuscript (#14)  ·  Live Studio Screencast (#10)",
        "Preserving personal ballpoint-pen manuscripts in Prussian-indigo vector ink alongside the studio building Fieldglass itself.",
        dark=False, accent=C_INDIGO,
    )

    # --- Left Panel: Specimen #14 December Poetry Manuscript ---
    add_rect(slide, 0.55, 1.40, 6.38, 5.54, fill=C_CARD, line=C_BORDER, line_pt=0.85, rounded=True, radius=0.05)
    add_rect(slide, 0.55, 1.40, 6.38, 0.08, fill=C_INDIGO, line=None)
    add_badge(slide, 0.72, 1.58, 1.25, 0.25, "SPECIMEN #14", C_INDIGO, C_LIGHT_INK, 8.0)
    add_textbox(slide, 2.06, 1.55, 4.75, 0.32, "December Poetry Manuscript (Indigo Ink)", FONT_SERIF, 13.5, True, color=C_INK, margin=(0, 0, 0, 0))
    add_textbox(
        slide, 0.72, 1.90, 6.04, 0.24,
        "16m 47s Raw 4K  ·  6.01 MB 18× Reel  ·  168 Ep  ·  \"Yellow House\", \"Hands\" & \"Scribbling Immortality\"",
        FONT_MONO, 6.9, True, color=C_INDIGO, margin=(0, 0, 0, 0),
    )

    add_picture_contain(slide, DOCS_ROOT / "specimen14/assets/yellow_house_pen_drawing_indigo_svg_preview.png", 0.72, 2.22, 2.94, 3.30, frame_fill=C_CARD_TINT, frame_line=C_BORDER, pad=0.05)
    add_textbox(slide, 0.72, 5.55, 2.94, 0.22, "\"The Yellow House\" Pen Sketch SVG", FONT_MONO, 7.5, True, color=C_INDIGO, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    add_picture_contain(slide, DOCS_ROOT / "specimen14/assets/poem_hands_manuscript_indigo_svg_preview.png", 3.82, 2.22, 2.94, 3.30, frame_fill=C_CARD_TINT, frame_line=C_BORDER, pad=0.05)
    add_textbox(slide, 3.82, 5.55, 2.94, 0.22, "\"Hands\" Holograph Poem SVG", FONT_MONO, 7.5, True, color=C_INDIGO, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    add_rect(slide, 0.72, 5.84, 6.04, 0.96, fill=C_PARCHMENT, line=C_BORDER, line_pt=0.65, rounded=True, radius=0.05)
    add_textbox(
        slide, 0.86, 5.92, 5.76, 0.80,
        "Red-Channel Ink Isolation: Dividing R / gaussian_filter(R, σ) cleanly separates hairline blue ballpoint ink from cream paper shadows into archival Prussian-indigo (#162D59 / #5C7498) vector engravings + 72-col Braille.",
        FONT_SANS, 8.7, False, color=C_INK, line_spacing=1.22, margin=(0, 0, 0, 0),
    )

    # --- Right Panel: Specimen #10 Live Studio Screencast ---
    add_rect(slide, 7.12, 1.40, 5.66, 5.54, fill=C_CARD, line=C_BORDER, line_pt=0.85, rounded=True, radius=0.05)
    add_rect(slide, 7.12, 1.40, 5.66, 0.08, fill=C_SAGE, line=None)
    add_badge(slide, 7.29, 1.58, 1.25, 0.25, "SPECIMEN #10", C_SAGE, C_LIGHT_INK, 8.0)
    add_textbox(slide, 8.63, 1.55, 4.02, 0.32, "Live Studio Screencast", FONT_SERIF, 13.5, True, color=C_INK, margin=(0, 0, 0, 0))
    add_textbox(
        slide, 7.29, 1.90, 5.32, 0.24,
        "13m 28s Desktop Capture  ·  152 Episodes  ·  Baseline A₀.₀₄ = 19.11",
        FONT_MONO, 7.5, True, color=C_SAGE, margin=(0, 0, 0, 0),
    )

    add_picture_cover(slide, DOCS_ROOT / "specimen10/plates/01_studio_wave_live_terminal.jpg", 7.29, 2.22, 5.32, 2.86, border_color=C_BORDER, cache_dir=cache_dir)
    add_textbox(slide, 7.29, 5.12, 5.32, 0.22, "Plate 01 · Live Terminal Wave & Antigravity Parallel Build Session", FONT_SANS, 8.0, False, color=C_MUTED, margin=(0, 0, 0, 0))

    add_bullets(
        slide, 7.29, 5.42, 5.32, 1.42,
        [
            ("Fieldglass Building Itself:", "Documents parallel NVMe video encoding, autofs debugging, and live archive curation from the host workstation."),
            ("Quantitative Calibration:", "Dark terminal UI yields A₀.₀₄ = 19.11 & EI = 0.0005 bits - validating that Kloster complexity accurately separates minimalist UIs from dense books."),
        ],
        font_size=8.9, lead_color=C_SAGE, body_color=C_INK, space_after_pt=5.0,
    )


def build_slide_09_specimen15_anthem(prs: Presentation, cache_dir: pathlib.Path):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_SLATE_BG)
    add_header_footer(
        slide, 9,
        "08 · Grand Finale Spotlight",
        "Specimen #15 · The Star-Spangled Banner Impulse-Response Study",
        "71.2s real-time (1.0×) brass-band stereo telemetry across 50+ American iconography slides & matched 1782 Great Seal engravings.",
        dark=True, accent=C_RUBY,
    )

    # Top-Left: 16:9 Live HUD Video Poster
    add_rect(slide, 0.55, 1.40, 6.20, 3.66, fill=C_SLATE_CRD, line=C_RUBY, line_pt=1.0, rounded=True, radius=0.04)
    add_picture_contain(slide, DOCS_ROOT / "specimen15/video/specimen15_poster.png", 0.65, 1.48, 6.00, 3.24, pad=0.02, rounded=False)
    add_textbox(
        slide, 0.68, 4.76, 5.95, 0.24,
        "1.0× Real-Time Stereo (9.27 MB) · Every arrow-key click drives a ruby A₀.₀₂₀ impulse spike!",
        FONT_MONO, 7.3, True, color=C_GOLD, margin=(0, 0, 0, 0),
    )

    # Top-Right: Matched Obverse & Reverse Great Seal SVGs
    add_picture_contain(
        slide, DOCS_ROOT / "specimen15/assets/great_seal_e_pluribus_unum_svg_preview.png",
        6.94, 1.40, 2.84, 3.36, frame_fill=C_CARD, frame_line=C_GOLD, pad=0.06,
    )
    add_textbox(slide, 6.94, 4.79, 2.84, 0.24, "Obverse · E Pluribus Unum (1782)", FONT_MONO, 7.6, True, color=C_GOLD, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    add_picture_contain(
        slide, DOCS_ROOT / "specimen15/assets/great_seal_reverse_annuit_coeptis_svg_preview.png",
        9.94, 1.40, 2.84, 3.36, frame_fill=C_CARD, frame_line=C_GOLD, pad=0.06,
    )
    add_textbox(slide, 9.94, 4.79, 2.84, 0.24, "Reverse · Annuit Cœptis (1782)", FONT_MONO, 7.6, True, color=C_GOLD, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    # Bottom-Left: Chiasm diagram (seamlessly framed in dark slate)
    add_picture_contain(
        slide, DOCS_ROOT / "specimen15/chiasm/specimen15_star_spangled_banner_chiasm.png",
        0.55, 5.16, 4.30, 1.80, frame_fill=C_SLATE_CRD, frame_line=C_SLATE_BDR, pad=0.05,
    )

    # Bottom-Center: Curated plate pair (Statue of Liberty + Stars & Stripes)
    add_picture_cover(slide, DOCS_ROOT / "specimen15/plates/04_statue_of_liberty.jpg", 5.02, 5.16, 2.40, 1.54, border_color=C_SLATE_BDR, cache_dir=cache_dir)
    add_textbox(slide, 5.02, 6.72, 2.40, 0.22, "Plate 04 · Statue of Liberty", FONT_MONO, 7.3, False, color=C_LIGHT_MUT, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    add_picture_cover(slide, DOCS_ROOT / "specimen15/plates/06_stars_and_stripes_finale.jpg", 7.56, 5.16, 2.40, 1.54, border_color=C_SLATE_BDR, cache_dir=cache_dir)
    add_textbox(slide, 7.56, 6.72, 2.40, 0.22, "Plate 06 · Stars & Stripes Finale", FONT_MONO, 7.3, False, color=C_LIGHT_MUT, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))

    # Bottom-Right: Telemetry Readout Card
    add_rect(slide, 10.12, 5.16, 2.66, 1.80, fill=C_SLATE_CRD, line=C_RUBY, line_pt=0.85, rounded=True, radius=0.05)
    add_textbox(slide, 10.26, 5.24, 2.38, 0.24, "TELEMETRY SEAL", FONT_MONO, 8.2, True, color=C_GOLD, margin=(0, 0, 0, 0))
    add_textbox(
        slide, 10.26, 5.50, 2.38, 1.40,
        "• 134 episodes (0.5s)\n• Mean A₀.₀₄ = 103.16\n• Past→Fut A₀.₁₀: 4 → 3\n• EI = 0.0070 bits · ^_^\n• 2×4 Braille (72-col)\n• Checkerboard & bezel\n  erased cleanly",
        FONT_MONO, 7.8, False, color=C_LIGHT_INK, line_spacing=1.22, margin=(0, 0, 0, 0),
    )


def build_slide_10_engineering_qa(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_PARCHMENT)
    add_header_footer(
        slide, 10,
        "09 · Engineering Breakthroughs & Visual Craft",
        "How We Made 150+ Minutes of 4K Footage Fast, Clean & Visually Verified",
        "Real engineering optimizations and visual quality catches made iteratively throughout this session.",
        dark=False, accent=C_RUBY,
    )

    cards = [
        ("01", "60× Faster 4K 120fps Decoding", C_INDIGO,
         "Keyframe-Only & Single-Pass Pipeline",
         [
             ("The Bottleneck:", "Naive setpts=PTS/speed on 5+ GB 4K 120fps Pixel videos took 10+ minutes per specimen with no VAAPI/CUDA available."),
             ("The Breakthrough:", "Switched timelapse decode to ffmpeg -skip_frame nokey -vsync vfr (I-frames only) - cutting runtime ~60× to 15–40s!"),
             ("Real-Time Voice Mode:", "For Specimen #12's 19m 44s lecture, pre-transcoded once to 304×540@10fps so HUD rendering decodes 4K only once (25.75 MB final)."),
         ]),
        ("02", "Domain-Specific Vector Engravings", C_COPPER,
         "Tailored Optics Per Material",
         [
             ("Blue Pen on Paper (#2, #14):", "Red-channel division R / gaussian_filter(R, σ) isolates hairline ballpoint strokes into Prussian-indigo SVGs."),
             ("Chalk on Slate (#12):", "ImageOps.autocontrast(invert(L), cutoff=2) turns dark blackboard drawings into Haeckel-style museum engravings."),
             ("Screen-Captured Seals (#15):", "Raised levels=(0.24, 0.40, 1.2) + tight bezel crops erased PNG transparency checkerboards into crisp 1782 copperplate."),
         ]),
        ("03", "Visual Inspection Catches", C_RUBY,
         "Zero Blind Pushes - Every Frame Audited",
         [
             ("Orientation Fixes:", "Caught auto-180° flip at 25.5s in Specimen #11 and upside-down captions on Haeckel double-pages (#13 plates 3–6)."),
             ("Crop & Bezel Polish:", "Re-cropped Fig. 16.1 to remove thumb/spine, picked frame 16:39 for unobstructed jellyfish, and perfected circular Reverse Great Seal."),
             ("XML Hotfix (9fd42ae):", "Caught sed '&' expansion in Specimen #12's Chiasm SVG visually, fixed via Python regex, re-rendered PNG & re-sealed SHA-256."),
         ]),
        ("04", "Privacy, Testing & Hygiene", C_SAGE,
         "Production-Grade Repository Discipline",
         [
             ("Mandatory Audits:", "Inspected frames & listened to audio tracks before every public push - scrubbed Specimen #6 cleanly."),
             ("Autofs & Runtime Safety:", "Standardized on /usr/bin/python3 to bypass sleeping /media/cowboy/research autofs mounts; used sparse clones for Zoe."),
             ("Verified Green:", "295/295 local HTML links valid, 0 files > 50 MB, pytest 5/5 passed, temp staging reclaimed (41 GB free on NVMe)."),
         ]),
    ]

    cw = 5.98
    ch = 2.66
    gx = 0.27
    gy = 0.22
    for idx, (num, title, acc, sub, bullets) in enumerate(cards):
        r, c = divmod(idx, 2)
        x = 0.55 + c * (cw + gx)
        y = 1.40 + r * (ch + gy)
        add_rect(slide, x, y, cw, ch, fill=C_CARD, line=C_BORDER, line_pt=0.8, rounded=True, radius=0.05)
        add_rect(slide, x, y, cw, 0.07, fill=acc, line=None)
        add_badge(slide, x + 0.16, y + 0.18, 0.44, 0.26, num, acc, C_LIGHT_INK, 8.5)
        add_textbox(slide, x + 0.68, y + 0.14, cw - 0.84, 0.30, title, FONT_SERIF, 13.5, True, color=C_INK, margin=(0, 0, 0, 0))
        add_textbox(slide, x + 0.68, y + 0.43, cw - 0.84, 0.22, sub, FONT_MONO, 7.8, True, color=acc, margin=(0, 0, 0, 0))
        add_bullets(slide, x + 0.16, y + 0.72, cw - 0.32, ch - 0.80, bullets, font_size=9.1, lead_color=acc, body_color=C_INK, space_after_pt=4.2, line_spacing=1.15)


def build_slide_11_ecosystem(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_PARCHMENT)
    add_header_footer(
        slide, 11,
        "10 · Ecosystem Integration & Ship Log",
        "GitHub Identity Migration, Zoe Repository Integration & Pixel 7 Sync",
        "Connecting the standalone Fieldglass observatory cleanly into the broader Zoe monorepo and live mobile showcase.",
        dark=False, accent=C_SAGE,
    )

    # Top 3 integration cards
    pillars = [
        ("GITHUB HANDLE MIGRATION", "Ablation-Tool → Nicholas-Michael-Kloster", C_INDIGO, [
            ("Commit 3ae83f2:", "Updated git origin remote, GitHub Pages homepageUrl, README.md, docs/index.html & src/fieldglass/metrics.py."),
            ("Artifact Cleanliness:", "Updated Specimen #7 Fig. 2.48 subtitle & verified 0 stale Ablation-Tool references remain anywhere in fieldglass."),
            ("Live Verification:", "Confirmed HTTP 200 across nicholas-michael-kloster.github.io/fieldglass/ and all Specimen #15 assets."),
        ]),
        ("ZOE MONOREPO INTEGRATION", "Nicholas-Michael-Kloster/Zoe", C_SAGE, [
            ("Commits 6cf5af2 & fac769e:", "Added #fieldglass observatory section, 2×2 preview grid & expandable 15-specimen index to Zoe's README.md."),
            ("Docs & Code Sync:", "Updated docs/FIELDGLASS.md and guiai-lab/guiai/gem/zoe_fieldglass.py canonical URLs (pytest 2/2 passed)."),
            ("Safe Sparse Workflow:", "Edited via fast temporary sparse shallow clone without disturbing sleeping /media/cowboy/research mounts."),
        ]),
        ("PIXEL 7 LIVE FIELD SYNC", "Device 2A111FDH200CZY", C_COPPER, [
            ("Loopback Daemon:", "Persistent fieldglass serve on 127.0.0.1:8776 mirrored directly to Pixel 7 over adb reverse tcp:8776."),
            ("Gallery Mirror:", "Hero telemetry videos & crisp Great Seal / specimen previews synced to /sdcard/Pictures/FieldglassArchive/."),
            ("Originals Preserved:", "Raw multi-GB 4K source captures kept intact on Pixel 7 while reclaiming 41 GB on local NVMe."),
        ]),
    ]
    pw = 3.92
    pg = 0.235
    for i, (tag, sub, acc, bullets) in enumerate(pillars):
        x = 0.55 + i * (pw + pg)
        add_rect(slide, x, 1.40, pw, 3.22, fill=C_CARD, line=C_BORDER, line_pt=0.8, rounded=True, radius=0.05)
        add_rect(slide, x, 1.40, pw, 0.08, fill=acc, line=None)
        add_textbox(slide, x + 0.16, 1.56, pw - 0.32, 0.24, tag, FONT_MONO, 8.4, True, color=acc, margin=(0, 0, 0, 0))
        add_textbox(slide, x + 0.16, 1.80, pw - 0.32, 0.30, sub, FONT_SERIF, 11.8, True, color=C_INK, margin=(0, 0, 0, 0))
        add_rect(slide, x + 0.16, 2.14, pw - 0.32, 0.012, fill=C_BORDER, line=None)
        add_bullets(slide, x + 0.16, 2.24, pw - 0.32, 2.28, bullets, font_size=9.0, lead_color=acc, body_color=C_INK, space_after_pt=5.5, line_spacing=1.18)

    # Bottom Timeline Ribbon: 10 Fieldglass Commits
    add_rect(slide, 0.55, 4.84, 12.23, 2.08, fill=C_SLATE_BG, line=C_GOLD, line_pt=0.85, rounded=True, radius=0.05)
    add_textbox(slide, 0.78, 4.98, 11.7, 0.26, "SHIPPED GIT MILESTONES IN THIS ROOM  (10 FIELDGLASS COMMITS + 2 ZOE COMMITS)", FONT_MONO, 8.4, True, color=C_GOLD, margin=(0, 0, 0, 0))

    # Horizontal timeline track
    add_rect(slide, 0.90, 5.56, 11.50, 0.03, fill=C_GOLD, line=None)
    milestones = [
        ("e31897f", "v0.1.0\n#1 Orchids", C_TEAL),
        ("cab4444", "#2 Birds &\nFig. 57", C_TEAL),
        ("74e2833", "#3 Linda\nHall KC", C_TEAL),
        ("2f07e55", "#4–#10\nFlagship", C_GOLD),
        ("018708d", "#11–#13\nSCADA/Helen", C_GOLD),
        ("9fd42ae", "Chiasm\nXML Fix", C_RUBY),
        ("8972141", "#14 Poetry\nIndigo", C_GOLD),
        ("3ae83f2", "Handle\nMigration", C_TEAL),
        ("6cf5af2", "Zoe Repo\nREADME", C_TEAL),
        ("028f9cf", "#15 Anthem\n+ Zoe Sync", C_RUBY),
    ]
    step = 11.40 / (len(milestones) - 1)
    for i, (sha, lbl, col) in enumerate(milestones):
        mx = 0.90 + i * step
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(mx - 0.09), Inches(5.485), Inches(0.18), Inches(0.18))
        dot.fill.solid()
        dot.fill.fore_color.rgb = col
        dot.line.color.rgb = C_LIGHT_INK
        dot.line.width = Pt(1.0)
        add_textbox(slide, mx - 0.56, 5.24, 1.12, 0.22, sha, FONT_MONO, 7.2, True, color=C_LIGHT_INK, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0))
        add_textbox(slide, mx - 0.58, 5.74, 1.16, 0.62, lbl, FONT_SANS, 7.8, False, color=C_LIGHT_MUT, align=PP_ALIGN.CENTER, line_spacing=1.15, margin=(0, 0, 0, 0))

    add_textbox(
        slide, 0.78, 6.48, 11.7, 0.30,
        "Repository Head: Nicholas-Michael-Kloster/fieldglass@028f9cf   ·   Zoe Head: Nicholas-Michael-Kloster/Zoe@fac769e   ·   All Public Endpoints HTTP 200",
        FONT_MONO, 8.0, False, color=C_TEAL, margin=(0, 0, 0, 0),
    )


def build_slide_12_closing(prs: Presentation):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, C_SLATE_BG)
    add_rect(slide, 0, 0, 13.333, 0.09, fill=C_GOLD, line=None)
    add_rect(slide, 0.42, 0.36, 12.49, 6.78, fill=None, line=C_SLATE_BDR, line_pt=1.0)

    add_badge(slide, 0.78, 0.64, 3.15, 0.30, "LIVE OBSERVATORY & NEXT HORIZONS", C_SLATE_CRD, C_GOLD, 8.2)
    add_rect(slide, 0.78, 0.64, 3.15, 0.30, fill=None, line=C_GOLD, line_pt=0.75, rounded=True, radius=0.35)

    add_textbox(
        slide, 0.78, 1.10, 11.8, 0.62,
        "15 Specimens Live. Ready for Specimen #16.",
        FONT_SERIF, 30, True, color=C_LIGHT_INK, margin=(0, 0, 0, 0),
    )
    add_textbox(
        slide, 0.78, 1.72, 11.6, 0.42,
        "Everything captured, curated, vectorized, sealed, verified, and published in this room is live for the world to explore.",
        FONT_SANS, 12.5, False, color=C_LIGHT_MUT, margin=(0, 0, 0, 0),
    )

    # Live Endpoints Card
    add_rect(slide, 0.78, 2.34, 11.77, 1.62, fill=C_SLATE_CRD, line=C_GOLD, line_pt=0.9, rounded=True, radius=0.05)
    add_textbox(slide, 1.02, 2.48, 5.0, 0.24, "CANONICAL PUBLIC LINKS (ALL HTTP 200)", FONT_MONO, 8.4, True, color=C_GOLD, margin=(0, 0, 0, 0))

    links = [
        ("Public Fieldglass Archive:", "https://nicholas-michael-kloster.github.io/fieldglass/"),
        ("Specimen #15 Direct Link:",  "https://nicholas-michael-kloster.github.io/fieldglass/#specimen-15"),
        ("Fieldglass Source Repo:",    "https://github.com/Nicholas-Michael-Kloster/fieldglass"),
        ("Zoe Repo Integration:",      "https://github.com/Nicholas-Michael-Kloster/Zoe#fieldglass"),
    ]
    for i, (lbl, url) in enumerate(links):
        ly = 2.78 + i * 0.27
        add_textbox(slide, 1.02, ly, 2.75, 0.24, lbl, FONT_SANS, 9.6, True, color=C_LIGHT_INK, margin=(0, 0, 0, 0))
        add_textbox(slide, 3.82, ly, 8.45, 0.24, url, FONT_MONO, 9.4, True, color=C_TEAL, margin=(0, 0, 0, 0), hyperlink=url)

    # Next 3 Horizons cards
    horizons = [
        ("NEXT 01", "Specimen #16 & Beyond", C_RUBY,
         "Plug in Pixel 7 anytime for the next Dr. Helen lecture, ICS/SCADA engineering walkthrough, or live natural-history field study."),
        ("NEXT 02", "Interactive Observatory Atlas", C_TEAL,
         "Embed a live cross-specimen A_τ(p) & EI explorer chart plus thematic filter tags directly into docs/index.html."),
        ("NEXT 03", "One-Command Pixel Ingest CLI", C_GOLD,
         "Ship fieldglass ingest-pixel to automate adb discovery, privacy/rotation checks, HUD encoding & specimen scaffolding."),
    ]
    hw = 3.75
    hg = 0.26
    for i, (tag, title, acc, desc) in enumerate(horizons):
        hx = 0.78 + i * (hw + hg)
        add_rect(slide, hx, 4.22, hw, 2.02, fill=C_SLATE_CRD, line=C_SLATE_BDR, line_pt=0.8, rounded=True, radius=0.05)
        add_rect(slide, hx, 4.22, hw, 0.07, fill=acc, line=None)
        add_badge(slide, hx + 0.16, 4.42, 0.92, 0.24, tag, acc, C_SLATE_BG if acc == C_GOLD else C_LIGHT_INK, 7.8)
        add_textbox(slide, hx + 0.16, 4.76, hw - 0.32, 0.34, title, FONT_SERIF, 13.5, True, color=C_LIGHT_INK, margin=(0, 0, 0, 0))
        add_textbox(slide, hx + 0.16, 5.14, hw - 0.32, 0.98, desc, FONT_SANS, 9.5, False, color=C_LIGHT_MUT, line_spacing=1.28, margin=(0, 0, 0, 0))

    # Footer Seal
    add_textbox(
        slide, 0.78, 6.50, 11.77, 0.42,
        "Fieldglass Observatory  ·  Nicholas Michael Kloster  ·  executed=False  ·  sentience_claimed=False  ·  12 / 12",
        FONT_MONO, 8.6, False, color=C_LIGHT_MUT, align=PP_ALIGN.CENTER, margin=(0, 0, 0, 0),
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    rows = load_specimen_metrics()

    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    with tempfile.TemporaryDirectory() as tmp_str:
        cache_dir = pathlib.Path(tmp_str)
        chart_png = build_telemetry_chart(rows, cache_dir)

        build_slide_01_cover(prs)
        build_slide_02_metrics(prs, rows, chart_png)
        build_slide_03_architecture(prs)
        build_slide_04_catalog(prs, rows)
        build_slide_05_gallery_1_8(prs)
        build_slide_06_flagships_helen(prs, cache_dir)
        build_slide_07_lifelines_haeckel(prs, cache_dir)
        build_slide_08_poetry_studio(prs, cache_dir)
        build_slide_09_specimen15_anthem(prs, cache_dir)
        build_slide_10_engineering_qa(prs)
        build_slide_11_ecosystem(prs)
        build_slide_12_closing(prs)

        prs.save(str(OUT_PPTX))
    print(f"Wrote {OUT_PPTX} ({OUT_PPTX.stat().st_size / 1e6:.2f} MB, {len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
