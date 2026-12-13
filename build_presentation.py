#!/usr/bin/env python3
"""
Build the 13-slide (12-minute) UT Austin Cockrell School of Engineering presentation:
  "Improving Local Bug Repair with Neural Localization:
   Integrating SWERank Retrieve-and-Rerank into Agentless"

Built directly on top of the uploaded UT Austin PPTX template:
  - Preserves 26.667" x 15.0" widescreen master & theme
  - Uses Template Slide 1 (Cover) and Slide 15 (Thank You)
  - Builds Slides 2-12 on UT Layout '33' ('TEXAS ENGINEERING' header)
  - Embeds original paper figures & UT-themed 300 DPI Matplotlib plots
  - Populates detailed Speaker Notes on every slide
"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

TEMPLATE_PATH = (
    "/home/qazer/.gemini/antigravity/brain/f81a66c4-69a7-4b46-8292-4bbe3193b250/"
    ".user_uploaded/media_1796117383483_e8cee033.pptx"
)
ASSETS_DIR = "/home/qazer/NonDetSWProject/presentation_assets"
OUT_PPTX = "/home/qazer/NonDetSWProject/UT_SWERank_Agentless_Presentation.pptx"

# UT Austin Theme Palette
UT_ORANGE = RGBColor(0xBF, 0x57, 0x00)      # Official Burnt Orange
UT_CHARCOAL = RGBColor(0x33, 0x3F, 0x48)    # Official Dark Slate/Charcoal
UT_TEAL = RGBColor(0x00, 0x5F, 0x86)        # UT Accent Teal
UT_AMBER = RGBColor(0xF8, 0x97, 0x1F)       # UT Accent Amber
UT_OLIVE = RGBColor(0x78, 0x9D, 0x2A)       # UT Accent Olive
UT_SLATE = RGBColor(0x9C, 0xAD, 0xB7)       # Muted Gray-Blue
UT_LIGHT_BG = RGBColor(0xF7, 0xF8, 0xFA)    # Soft Card Fill
UT_ORANGE_BG = RGBColor(0xFF, 0xF5, 0xED)   # Soft Burnt Orange Tint
UT_TEAL_BG = RGBColor(0xF0, 0xF7, 0xFA)     # Soft Teal Tint
UT_CODE_BG = RGBColor(0x1E, 0x24, 0x2B)     # Dark Code Block Fill
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MUTED_TEXT = RGBColor(0x5C, 0x67, 0x70)
GREEN_OK = RGBColor(0x1E, 0x7E, 0x34)
RED_FAIL = RGBColor(0xB9, 0x1C, 0x1C)


def set_notes(slide, text: str):
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = text.strip()


def add_left_bar(slide, color=UT_ORANGE):
    bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.0), Inches(0.0), Inches(0.67), Inches(15.0)
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = color
    bar.line.fill.background()
    return bar


def add_title_block(slide, title_text: str, subtitle_badge: str = "", slide_num: int = 2):
    """Consistent UT Engineering slide header + thin orange rule + slide footer."""
    add_left_bar(slide, UT_ORANGE)

    # Eyebrow tag (Layout '33' already draws 'TEXAS ENGINEERING' at (2.67, 1.73) in 16pt)
    if subtitle_badge:
        tb_sub = slide.shapes.add_textbox(Inches(13.17), Inches(1.70), Inches(11.0), Inches(0.42))
        tf_sub = tb_sub.text_frame
        tf_sub.margin_left = tf_sub.margin_right = tf_sub.margin_top = tf_sub.margin_bottom = 0
        p = tf_sub.paragraphs[0]
        p.alignment = PP_ALIGN.RIGHT
        r = p.add_run()
        r.text = subtitle_badge.upper()
        r.font.name = "Arial Black"
        r.font.size = Pt(16)
        r.font.bold = True
        r.font.color.rgb = UT_ORANGE

    # Main Title
    tb = slide.shapes.add_textbox(Inches(2.67), Inches(2.25), Inches(21.5), Inches(1.25))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title_text
    r.font.name = "Arial Black"
    r.font.size = Pt(46)
    r.font.bold = True
    r.font.color.rgb = UT_CHARCOAL

    # Burnt Orange underline rule
    line = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(2.67), Inches(3.55), Inches(21.5), Inches(0.06)
    )
    line.fill.solid()
    line.fill.fore_color.rgb = UT_ORANGE
    line.line.fill.background()

    # Clean footer
    ft = slide.shapes.add_textbox(Inches(2.67), Inches(14.15), Inches(18.0), Inches(0.45))
    p_ft = ft.text_frame.paragraphs[0]
    r_ft = p_ft.add_run()
    r_ft.text = "Automated Program Repair with Local LLMs  •  SWERank + Agentless"
    r_ft.font.name = "Arial"
    r_ft.font.size = Pt(15)
    r_ft.font.color.rgb = UT_SLATE

    pg = slide.shapes.add_textbox(Inches(22.5), Inches(14.15), Inches(1.7), Inches(0.45))
    p_pg = pg.text_frame.paragraphs[0]
    p_pg.alignment = PP_ALIGN.RIGHT
    r_pg = p_pg.add_run()
    r_pg.text = f"{slide_num} / 13"
    r_pg.font.name = "Arial"
    r_pg.font.size = Pt(16)
    r_pg.font.bold = True
    r_pg.font.color.rgb = UT_CHARCOAL


def add_card(slide, x, y, w, h, title=None, bullets=None, top_accent=UT_ORANGE, bg_color=UT_LIGHT_BG, border_color=UT_SLATE, title_size=24, body_size=20):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    card.adjustments[0] = 0.03
    card.fill.solid()
    card.fill.fore_color.rgb = bg_color
    if border_color:
        card.line.color.rgb = border_color
        card.line.width = Pt(1.25)
    else:
        card.line.fill.background()

    if top_accent:
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(0.14))
        bar.fill.solid()
        bar.fill.fore_color.rgb = top_accent
        bar.line.fill.background()

    if title or bullets:
        tb = slide.shapes.add_textbox(Inches(x + 0.35), Inches(y + 0.35), Inches(w - 0.7), Inches(h - 0.55))
        tf = tb.text_frame
        tf.word_wrap = True
        first = True
        if title:
            p = tf.paragraphs[0]
            first = False
            p.space_after = Pt(10)
            r = p.add_run()
            r.text = title
            r.font.name = "Arial"
            r.font.size = Pt(title_size)
            r.font.bold = True
            r.font.color.rgb = top_accent if top_accent else UT_CHARCOAL
        if bullets:
            for item in bullets:
                p = tf.paragraphs[0] if first else tf.add_paragraph()
                first = False
                p.space_after = Pt(10)
                if isinstance(item, tuple):
                    lead, rest = item
                    r1 = p.add_run()
                    r1.text = f"• {lead} "
                    r1.font.name = "Arial"
                    r1.font.size = Pt(body_size)
                    r1.font.bold = True
                    r1.font.color.rgb = UT_CHARCOAL
                    r2 = p.add_run()
                    r2.text = rest
                    r2.font.name = "Arial"
                    r2.font.size = Pt(body_size)
                    r2.font.color.rgb = MUTED_TEXT
                else:
                    r = p.add_run()
                    r.text = f"• {item}"
                    r.font.name = "Arial"
                    r.font.size = Pt(body_size)
                    r.font.color.rgb = UT_CHARCOAL
    return card


def add_stat_tile(slide, x, y, w, h, big_num, label, sublabel="", accent=UT_ORANGE, bg=UT_ORANGE_BG):
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    box.adjustments[0] = 0.05
    box.fill.solid()
    box.fill.fore_color.rgb = bg
    box.line.color.rgb = accent
    box.line.width = Pt(1.8)

    tb = slide.shapes.add_textbox(Inches(x + 0.25), Inches(y + 0.2), Inches(w - 0.5), Inches(h - 0.3))
    tf = tb.text_frame
    tf.word_wrap = True

    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.LEFT
    r1 = p1.add_run()
    r1.text = big_num
    r1.font.name = "Arial Black"
    r1.font.size = Pt(40)
    r1.font.bold = True
    r1.font.color.rgb = accent

    p2 = tf.add_paragraph()
    p2.space_before = Pt(4)
    r2 = p2.add_run()
    r2.text = label
    r2.font.name = "Arial"
    r2.font.size = Pt(20)
    r2.font.bold = True
    r2.font.color.rgb = UT_CHARCOAL

    if sublabel:
        p3 = tf.add_paragraph()
        p3.space_before = Pt(3)
        r3 = p3.add_run()
        r3.text = sublabel
        r3.font.name = "Arial"
        r3.font.size = Pt(16)
        r3.font.color.rgb = MUTED_TEXT


def add_picture_fit(slide, img_path, box_x, box_y, box_w, box_h, frame_color=None):
    """Add picture preserving aspect ratio centered inside (box_x, box_y, box_w, box_h)."""
    from PIL import Image
    with Image.open(img_path) as im:
        iw, ih = im.size
    aspect = iw / ih
    box_aspect = box_w / box_h

    if aspect > box_aspect:
        w = box_w
        h = box_w / aspect
        x = box_x
        y = box_y + (box_h - h) / 2
    else:
        h = box_h
        w = box_h * aspect
        y = box_y
        x = box_x + (box_w - w) / 2

    if frame_color:
        bg = slide.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(x - 0.12), Inches(y - 0.12), Inches(w + 0.24), Inches(h + 0.24)
        )
        bg.adjustments[0] = 0.02
        bg.fill.solid()
        bg.fill.fore_color.rgb = WHITE
        bg.line.color.rgb = frame_color
        bg.line.width = Pt(1.5)

    return slide.shapes.add_picture(img_path, Inches(x), Inches(y), Inches(w), Inches(h))


def build_deck():
    prs = Presentation(TEMPLATE_PATH)

    # Keep Slide 0 (Template Cover) and Slide 14 (Template Thank You); remove others cleanly
    slide_cover = prs.slides[0]
    slide_thanks = prs.slides[14]

    # Drop unused template slides
    sldIdLst = prs.slides._sldIdLst
    keep_ids = {sldIdLst[0], sldIdLst[14]}
    for sldId in list(sldIdLst):
        if sldId not in keep_ids:
            rId = sldId.rId
            prs.part.drop_rel(rId)
            sldIdLst.remove(sldId)

    # =========================================================================
    # SLIDE 1: COVER (In-Place Update on Template Slide 1)
    # =========================================================================
    for sh in slide_cover.shapes:
        if sh.name == "Title Placeholder 7":
            tf = sh.text_frame
            tf.clear()
            p = tf.paragraphs[0]
            r = p.add_run()
            r.text = "Improving Local Bug Repair\nwith Neural Localization"
            r.font.name = "Arial Black"
            r.font.size = Pt(72)
            r.font.bold = True
            r.font.color.rgb = UT_CHARCOAL
        elif sh.name == "TextBox 10":
            tf = sh.text_frame
            tf.clear()
            p = tf.paragraphs[0]
            r = p.add_run()
            r.text = "Integrating SWERank Retrieve-and-Rerank into the Agentless Framework"
            r.font.name = "Arial"
            r.font.size = Pt(32)
            r.font.color.rgb = MUTED_TEXT
        elif sh.name == "TextBox 12":
            tf = sh.text_frame
            tf.clear()
            p = tf.paragraphs[0]
            r = p.add_run()
            r.text = "DECEMBER 2026"
            r.font.name = "Arial Black"
            r.font.size = Pt(26)
            r.font.bold = True
            r.font.color.rgb = UT_ORANGE
        elif sh.name == "TextBox 16":
            tf = sh.text_frame
            tf.clear()
            p1 = tf.paragraphs[0]
            r1 = p1.add_run()
            r1.text = "AKSHAY MUNIYAPPA (asm4795)"
            r1.font.name = "Arial Black"
            r1.font.size = Pt(22)
            r1.font.bold = True
            r1.font.color.rgb = UT_CHARCOAL
            p2 = tf.add_paragraph()
            r2 = p2.add_run()
            r2.text = "The University of Texas at Austin"
            r2.font.name = "Arial"
            r2.font.size = Pt(20)
            r2.font.color.rgb = MUTED_TEXT

    set_notes(slide_cover, """[Target: ~0:30]
Hello everyone, I'm Akshay Muniyappa. Today I'm presenting my project on improving local, privacy-preserving automated bug fixing by upgrading the localization stage of the Agentless framework with neural retrieve-and-rerank models from SWERank.

Earlier in the semester, we discussed Agentless and how remarkably well a simple non-agentic pipeline performed on SWE-bench Lite. My focus was investigating what happens when you bring Agentless onto consumer local hardware—and fixing the specific bottleneck that holds smaller open-weights models back.""")

    content_layout = prs.slide_layouts[50]  # '33' with 'TEXAS ENGINEERING' badge

    # =========================================================================
    # SLIDE 2: PROBLEM DESCRIPTION (Cloud vs Local Trade-offs)
    # =========================================================================
    s2 = prs.slides.add_slide(content_layout)
    add_title_block(s2, "The Local LLM Dilemma in Automated Bug Repair", "Motivation & Problem", 2)

    add_card(
        s2, 2.67, 4.1, 10.3, 7.2,
        title="Commercial Frontier APIs (e.g., GPT-4o)",
        bullets=[
            ("Strong Accuracy:", "32.0% resolve rate on SWE-bench Lite."),
            ("High Financial Cost:", "~$0.70 per issue ($210 full benchmark run)."),
            ("Privacy Exposure:", "Proprietary source code must leave local infrastructure to external APIs."),
        ],
        top_accent=UT_TEAL, bg_color=UT_TEAL_BG, border_color=UT_TEAL,
        title_size=26, body_size=22
    )

    add_card(
        s2, 13.85, 4.1, 10.3, 7.2,
        title="Local Open-Weights Models (Qwen 2.5 14B)",
        bullets=[
            ("Full Code Privacy:", "All inference runs offline on a single 16 GB consumer GPU."),
            ("Zero API Cost:", "~134× cheaper on equivalent hosted compute ($0.00 local)."),
            ("Accuracy Gap:", "Baseline Agentless drops sharply from 32.0% → 24.7%."),
        ],
        top_accent=UT_ORANGE, bg_color=UT_ORANGE_BG, border_color=UT_ORANGE,
        title_size=26, body_size=22
    )

    # Bottom thesis pill
    pill = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(2.67), Inches(11.75), Inches(21.5), Inches(1.55))
    pill.adjustments[0] = 0.12
    pill.fill.solid()
    pill.fill.fore_color.rgb = UT_CHARCOAL
    pill.line.fill.background()
    p_tb = pill.text_frame
    p_tb.word_wrap = True
    p_tb.margin_left = Inches(0.45)
    p_tb.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = p_tb.paragraphs[0]
    r1 = p.add_run()
    r1.text = "Project Hypothesis:  "
    r1.font.name = "Arial Black"
    r1.font.size = Pt(22)
    r1.font.color.rgb = UT_AMBER
    r2 = p.add_run()
    r2.text = "14B local models don't lack coding skill—they fail because heuristic localization sends them to the wrong code."
    r2.font.name = "Arial"
    r2.font.size = Pt(22)
    r2.font.color.rgb = WHITE

    set_notes(s2, """[Target: ~1:00]
To motivate this project, look at the central trade-off organizations face in automated program repair today.

On the left, commercial frontier models like GPT-4o deliver strong repair performance—32% on SWE-bench Lite—but at ~$0.70 per task, scaling that across large codebases or continuous CI runs gets expensive quickly. Even more critically for many engineering teams, calling commercial APIs means sending private, proprietary repositories to external servers.

On the right, hosting open-weights 14B coder models locally solves both privacy and API cost—running entirely offline on a single 16 GB GPU. However, simply swapping GPT-4o for a local 14B model inside Agentless causes resolve rate to drop from 32.0% down to 24.7%.

My guiding hypothesis was that a 14B coding model is actually strong enough to write the patch—its real bottleneck is finding the buggy code in the first place.""")

    # =========================================================================
    # SLIDE 3: PRIOR WORK - AGENTLESS
    # =========================================================================
    s3 = prs.slides.add_slide(content_layout)
    add_title_block(s3, "Prior Work: Agentless (Xia et al., 2024)", "Background", 3)

    add_card(
        s3, 2.67, 4.1, 7.6, 9.2,
        title="Fixed 3-Phase Design",
        bullets=[
            ("No Complex Agents:", "Avoids brittle 30–40 turn planning loops and shell tools."),
            ("1. Localization:", "Hierarchical narrowing: File → Class/Func → Edit Lines."),
            ("2. Repair:", "Generates small Search/Replace diffs within context windows."),
            ("3. Validation:", "Filters candidate patches via regression & generated tests."),
        ],
        top_accent=UT_TEAL, bg_color=UT_LIGHT_BG, border_color=UT_SLATE,
        title_size=24, body_size=20
    )

    add_picture_fit(
        s3, os.path.join(ASSETS_DIR, "fig_agentless_overview.png"),
        10.7, 4.0, 13.5, 8.7, frame_color=UT_SLATE
    )
    cap3 = s3.shapes.add_textbox(Inches(10.7), Inches(12.85), Inches(13.5), Inches(0.5))
    p3 = cap3.text_frame.paragraphs[0]
    p3.alignment = PP_ALIGN.CENTER
    r3 = p3.add_run()
    r3.text = "Figure 1 (Xia et al., 2024): Agentless 3-phase pipeline architecture."
    r3.font.name = "Arial"
    r3.font.size = Pt(16)
    r3.font.italic = True
    r3.font.color.rgb = MUTED_TEXT

    set_notes(s3, """[Target: ~1:00]
Agentless was introduced as a minimalist counter-argument to complex autonomous coding agents like Devin or SWE-agent, which take 30 to 40 tool-calling turns and frequently get lost.

Instead, Agentless locks the workflow into three deterministic phases shown in the authors' original diagram:
1. Hierarchical Localization: narrow the repository down to suspicious files, then relevant classes/functions, and finally exact edit line windows.
2. Patch Repair: show the LLM those localized snippets and sample Search/Replace diffs.
3. Patch Validation: run regression tests and LLM-generated reproduction tests to vote on the best patch.

With GPT-4o, this simple framework outperformed open-source agents at 32.0% resolved. But look closely at that blue Localization box on top—that's where things break down.""")

    # =========================================================================
    # SLIDE 4: LIMITATION OF PRIOR WORK
    # =========================================================================
    s4 = prs.slides.add_slide(content_layout)
    add_title_block(s4, "Limitation: Why Agentless Localization Struggles", "Problem Diagnosis", 4)

    add_card(
        s4, 2.67, 4.1, 11.8, 2.8,
        title="1. Blind Filename Guessing",
        bullets=[
            ("Paths Only:", "Prompts the LLM with directory trees (no source code)."),
            ("Low Signal Names:", "Files like utils.py, core.py, or static.py give few clues."),
        ],
        top_accent=UT_ORANGE, bg_color=UT_LIGHT_BG, border_color=UT_SLATE,
        title_size=23, body_size=19
    )

    add_card(
        s4, 2.67, 7.2, 11.8, 2.9,
        title="2. Skeletonization Discards Buggy Logic",
        bullets=[
            ("Stripped Bodies (...):", "Replaces all function implementations with ellipses."),
            ("Signatures Aren't Bugs:", "Subtle off-by-one or None checks inside bodies disappear."),
        ],
        top_accent=UT_ORANGE, bg_color=UT_LIGHT_BG, border_color=UT_SLATE,
        title_size=23, body_size=19
    )

    add_card(
        s4, 2.67, 10.4, 11.8, 2.9,
        title="3. Cascading Top-N Cutoff Failures",
        bullets=[
            ("Hard Top-3 File Limit:", "If the ground-truth file falls outside Top-3, repair gets 0%."),
            ("Severe on 14B Models:", "Qwen 2.5 File@1 drops to 52.3% (vs. 69.7% for GPT-4o)."),
        ],
        top_accent=UT_CHARCOAL, bg_color=UT_ORANGE_BG, border_color=UT_ORANGE,
        title_size=23, body_size=19
    )

    add_picture_fit(
        s4, os.path.join(ASSETS_DIR, "fig_agentless_skeleton.png"),
        15.0, 4.1, 9.2, 8.2, frame_color=UT_SLATE
    )
    cap4 = s4.shapes.add_textbox(Inches(15.0), Inches(12.55), Inches(9.2), Inches(0.8))
    tf4 = cap4.text_frame
    tf4.word_wrap = True
    p4 = tf4.paragraphs[0]
    p4.alignment = PP_ALIGN.CENTER
    r4 = p4.add_run()
    r4.text = "Figure 2 (Xia et al., 2024): Agentless file skeleton format strips function bodies."
    r4.font.name = "Arial"
    r4.font.size = Pt(16)
    r4.font.italic = True
    r4.font.color.rgb = MUTED_TEXT

    set_notes(s4, """[Target: ~1:00]
When we examined Agentless earlier this semester, its fault localization stood out as a major weakness—even compared to prior search-based agents.

There are three concrete failure modes:
First, file localization relies heavily on prompting with only the repository file tree. No source code is shown. If a bug lives in a generically named module like `core.py` or `static.py`, the LLM has to guess blindly from filenames.
Second, for the chosen files, Agentless converts them into the 'skeleton format' shown on the right—keeping class headers and signatures, but replacing every function body with `...`. Bugs rarely live in function signatures; they live in the stripped-out conditionals and logic inside the body.
Third, localization errors cascade: Agentless caps step 2 at the top 3 files. If a smaller 14B model misses the file at that stage—which happens nearly half the time, at 52.3% File@1—the downstream repair stage never even sees the right code.""")

    # =========================================================================
    # SLIDE 5: SOLUTION - SWERANK + AGENTLESS
    # =========================================================================
    s5 = prs.slides.add_slide(content_layout)
    add_title_block(s5, "Solution: Retrieve-and-Rerank Localization (SWERank)", "Architecture", 5)

    # Top horizontal pipeline diagram (3 phases + arrows)
    phases = [
        ("Phase 1: Dense Retrieval", "SWERankEmbed-Large (7B Q8)", "Indexes FULL function bodies.\nCosine similarity filters 10k+ snippets to Top-K candidates.", UT_TEAL, UT_TEAL_BG),
        ("Phase 2: Listwise Reranker", "SweRankLLM-Small (7B Q8)", "Cross-attention over issue + full candidate code bodies.\nOutputs permutation: [4] > [2] > [1]...", UT_ORANGE, UT_ORANGE_BG),
        ("Phase 3: Agentless Repair", "Qwen 2.5 Coder (14B)", "Receives exact Top-K functions.\nGenerates Search/Replace patch diff & validates.", UT_CHARCOAL, UT_LIGHT_BG),
    ]
    px_list = [2.67, 10.1, 17.53]
    for idx, (ptit, psub, pdesc, paccent, pbg) in enumerate(phases):
        px = px_list[idx]
        card = add_card(s5, px, 3.95, 6.65, 3.55, top_accent=paccent, bg_color=pbg, border_color=paccent)
        tb = s5.shapes.add_textbox(Inches(px + 0.25), Inches(4.2), Inches(6.15), Inches(3.15))
        tf = tb.text_frame
        tf.word_wrap = True
        p0 = tf.paragraphs[0]
        r0 = p0.add_run()
        r0.text = ptit
        r0.font.name = "Arial Black"
        r0.font.size = Pt(21)
        r0.font.color.rgb = paccent
        p1 = tf.add_paragraph()
        p1.space_before = Pt(4)
        p1.space_after = Pt(10)
        r1 = p1.add_run()
        r1.text = psub
        r1.font.name = "Arial"
        r1.font.size = Pt(18)
        r1.font.bold = True
        r1.font.color.rgb = UT_CHARCOAL
        p2 = tf.add_paragraph()
        r2 = p2.add_run()
        r2.text = pdesc
        r2.font.name = "Arial"
        r2.font.size = Pt(17)
        r2.font.color.rgb = MUTED_TEXT

        if idx < 2:
            arr = s5.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(px + 6.75), Inches(5.45), Inches(0.55), Inches(0.55))
            arr.fill.solid()
            arr.fill.fore_color.rgb = UT_ORANGE
            arr.line.fill.background()

    # Bottom row: Key design wins on left + SWERank Fig 1 on right
    add_card(
        s5, 2.67, 7.9, 10.6, 5.4,
        title="Why SWERank Bridges the Gap",
        bullets=[
            ("Trained on SWELoc:", "Contrastively tuned on real GitHub issue-to-buggy-function pairs (Reddy et al., ICLR 2026)."),
            ("No Skeleton Blindness:", "Both retriever and reranker inspect complete function implementations."),
            ("Single-Shot Efficiency:", "Eliminates multi-turn agent loops—runs locally in ~2s per rerank."),
        ],
        top_accent=UT_ORANGE, bg_color=UT_LIGHT_BG, border_color=UT_SLATE,
        title_size=24, body_size=19
    )

    add_picture_fit(
        s5, os.path.join(ASSETS_DIR, "fig_swerank_cost_acc.png"),
        13.7, 7.85, 10.45, 5.1, frame_color=UT_SLATE
    )
    cap5 = s5.shapes.add_textbox(Inches(13.7), Inches(13.05), Inches(10.45), Inches(0.4))
    p5 = cap5.text_frame.paragraphs[0]
    p5.alignment = PP_ALIGN.CENTER
    r5 = p5.add_run()
    r5.text = "Figure 1 (Reddy et al., ICLR 2026): SWERank localization Acc@10 vs. cost."
    r5.font.name = "Arial"
    r5.font.size = Pt(15)
    r5.font.italic = True
    r5.font.color.rgb = MUTED_TEXT

    set_notes(s5, """[Target: ~1:00]
To solve Agentless's localization weakness, I replaced its file and function localization stages with SWERank—a specialized two-stage Information Retrieval pipeline trained on real GitHub issue-to-patch pairs (SWELoc).

Here is how the modified pipeline works:
- In Phase 1, `SWERankEmbed-Large` embeds every function in the repository *along with its complete body*—no skeleton stripping. Given the issue description, dense cosine similarity narrows thousands of functions down to the top candidates.
- In Phase 2, `SweRankLLM-Small` (7B) acts as a listwise reranker. It reads the GitHub issue alongside the full code of the Top-20 functions at once and outputs a ranked permutation, bringing subtle logical faults to Rank 1.
- In Phase 3, those high-precision locations are passed directly into Agentless's standard repair stage using Qwen 2.5 Coder 14B.

As shown in the original SWERank paper plot at bottom-right, SWERank beats expensive multi-turn agents like SWE-agent and LocAgent at a tiny fraction of the cost.""")

    # =========================================================================
    # SLIDE 6: EXAMPLE TASK FROM DATASET (django__django-15498)
    # =========================================================================
    s6 = prs.slides.add_slide(content_layout)
    add_title_block(s6, "Inside a Benchmark Task: django__django-15498", "Dataset Example (1/2)", 6)

    # Top card: Issue description
    add_card(
        s6, 2.67, 4.0, 21.5, 2.75,
        title="Input: GitHub Issue Description  (SWE-bench Lite)",
        bullets=[
            ("Issue Title:", "Fix handling empty string for If-Modified-Since header"),
            ("Report:", "\"Empty string used to be ignored for If-Modified-Since header, but now raises exception since d6aff369ad3.\""),
        ],
        top_accent=UT_TEAL, bg_color=UT_TEAL_BG, border_color=UT_TEAL,
        title_size=24, body_size=21
    )

    # Bottom-left: Task Context
    add_card(
        s6, 2.67, 7.15, 9.5, 6.1,
        title="What the Model Must Do",
        bullets=[
            ("Search Space:", "~1,500+ Python files across the entire Django repository."),
            ("Hidden Ground Truth:", "Bug lives in django/views/static.py inside was_modified_since() — not in http/request.py!"),
            ("Evaluation:", "Generated git diff must pass Django's hidden developer regression & fail-to-pass tests."),
        ],
        top_accent=UT_ORANGE, bg_color=UT_LIGHT_BG, border_color=UT_SLATE,
        title_size=24, body_size=20
    )

    # Bottom-right: Code Diff Card (Dark Terminal Styling)
    code_bg = s6.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(12.6), Inches(7.15), Inches(11.55), Inches(6.1))
    code_bg.adjustments[0] = 0.03
    code_bg.fill.solid()
    code_bg.fill.fore_color.rgb = UT_CODE_BG
    code_bg.line.color.rgb = UT_CHARCOAL
    code_bg.line.width = Pt(1.5)

    ctb = s6.shapes.add_textbox(Inches(13.0), Inches(7.4), Inches(10.8), Inches(5.6))
    ctf = ctb.text_frame
    ctf.word_wrap = True
    cp0 = ctf.paragraphs[0]
    cp0.space_after = Pt(12)
    cr0 = cp0.add_run()
    cr0.text = "Output: Ground-Truth Patch  (django/views/static.py)"
    cr0.font.name = "Arial"
    cr0.font.size = Pt(22)
    cr0.font.bold = True
    cr0.font.color.rgb = UT_AMBER

    code_lines = [
        ("def was_modified_since(header=None, mtime=0, size=0):", RGBColor(0xD1, 0xD5, 0xDB)),
        ("    try:", RGBColor(0xD1, 0xD5, 0xDB)),
        ("        if header is None: raise ValueError", RGBColor(0xD1, 0xD5, 0xDB)),
        ("        matches = re.match(r'^([^;]+)(; length=([0-9]+))?$', header)", RGBColor(0xD1, 0xD5, 0xDB)),
        ("+       if matches is None:", RGBColor(0x86, 0xEF, 0xAC)),
        ("+           raise ValueError", RGBColor(0x86, 0xEF, 0xAC)),
        ("        header_mtime = parse_http_date(matches[1])", RGBColor(0xD1, 0xD5, 0xDB)),
        ("        ...", RGBColor(0x9C, 0xA3, 0xAF)),
        ("-   except (AttributeError, ValueError, OverflowError):", RGBColor(0xFC, 0xA5, 0xA5)),
        ("+   except (ValueError, OverflowError):", RGBColor(0x86, 0xEF, 0xAC)),
        ("        return True", RGBColor(0xD1, 0xD5, 0xDB)),
    ]
    for ln, lcol in code_lines:
        p = ctf.add_paragraph()
        p.space_after = Pt(2)
        r = p.add_run()
        r.text = ln
        r.font.name = "DejaVu Sans Mono"
        r.font.size = Pt(15.5)
        r.font.color.rgb = lcol

    set_notes(s6, """[Target: ~0:45]
To make this concrete, here is a real task from SWE-bench Lite: `django__django-15498`.

The model is given only a two-sentence bug report: passing an empty string for the `If-Modified-Since` HTTP header used to be ignored, but now throws an exception—plus a full checkout of the Django codebase (over 1,500 files).

Notice the trap here: the actual bug is NOT in Django's HTTP request module (`http/request.py`). It's inside `django/views/static.py` in `was_modified_since()`. When `header` is an empty string, `re.match(...)` returns `None`, and the very next line crashes indexing `matches[1]` with a `TypeError` that isn't caught by `except ValueError`. Adding `if matches is None: raise ValueError` fixes it.

Let's look at how Agentless vs. SWERank behave step-by-step on this exact task.""")

    # =========================================================================
    # SLIDE 7: EXAMPLE TRACE COMPARISON (Intermediate Results)
    # =========================================================================
    s7 = prs.slides.add_slide(content_layout)
    add_title_block(s7, "Task Walkthrough: Agentless vs. SWERank Trace", "Dataset Example (2/2)", 7)

    # Left Column: Agentless Trace
    add_card(
        s7, 2.67, 4.0, 10.35, 9.3,
        title="Agentless (Qwen 2.5 14B Baseline)",
        bullets=[
            ("1. LLM File Guess (Tree Only):", "Predicts django/http/request.py (#1), common.py (#2), staticfiles/views.py (#3)."),
            ("2. Embedding + Top-3 Cutoff:", "Embedding ranks static.py #5—dropped immediately by Top-3 cutoff!"),
            ("3. Skeletonization:", "Inspects HttpRequest & CommonMiddleware skeletons (never sees regex code)."),
            ("4. Repair Outcome:", "Patches django/http/request.py → wrong file."),
        ],
        top_accent=UT_CHARCOAL, bg_color=UT_LIGHT_BG, border_color=UT_CHARCOAL,
        title_size=24, body_size=19
    )
    b_fail = s7.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(3.2), Inches(11.9), Inches(9.3), Inches(1.05))
    b_fail.adjustments[0] = 0.1
    b_fail.fill.solid()
    b_fail.fill.fore_color.rgb = RED_FAIL
    b_fail.line.fill.background()
    pf = b_fail.text_frame
    pf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p_f = pf.paragraphs[0]
    p_f.alignment = PP_ALIGN.CENTER
    rf = p_f.add_run()
    rf.text = "✗  RESULT: UNRESOLVED (Localized Wrong File)"
    rf.font.name = "Arial Black"
    rf.font.size = Pt(21)
    rf.font.color.rgb = WHITE

    # Right Column: SWERank Trace
    add_card(
        s7, 13.8, 4.0, 10.35, 9.3,
        title="SWERank + Agentless (Qwen 2.5 14B)",
        bullets=[
            ("1. Phase 1 Dense Retrieval:", "Embeds full functions; catches static.py/was_modified_since at Rank #5."),
            ("2. Phase 2 Listwise Reranker:", "Sees re.match() + matches[1] crash on \"\" inside body → promotes #5 → Rank #1!"),
            ("3. Phase 3 Repair (Qwen 14B):", "Given exact function body, generates: if matches is None: raise ValueError."),
            ("4. Validation:", "Passes all developer unit tests cleanly."),
        ],
        top_accent=UT_ORANGE, bg_color=UT_ORANGE_BG, border_color=UT_ORANGE,
        title_size=24, body_size=19
    )
    b_pass = s7.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(14.33), Inches(11.9), Inches(9.3), Inches(1.05))
    b_pass.adjustments[0] = 0.1
    b_pass.fill.solid()
    b_pass.fill.fore_color.rgb = GREEN_OK
    b_pass.line.fill.background()
    pp = b_pass.text_frame
    pp.vertical_anchor = MSO_ANCHOR.MIDDLE
    p_p = pp.paragraphs[0]
    p_p.alignment = PP_ALIGN.CENTER
    rp = p_p.add_run()
    rp.text = "✓  RESULT: RESOLVED (Exact Fix Applied)"
    rp.font.name = "Arial Black"
    rp.font.size = Pt(21)
    rp.font.color.rgb = WHITE

    set_notes(s7, """[Target: ~1:15]
Here are the actual intermediate outputs logged from both pipelines on `django__django-15498`:

On the left, look at what Agentless with Qwen 14B did:
1. Guessing from filenames alone, the LLM picks `django/http/request.py` first, along with `middleware/common.py` and `staticfiles/views.py`.
2. Agentless's lightweight chunk embedding actually noticed `views/static.py` at Rank #5—but because Agentless truncates at Top-3 files before skeletonization, `views/static.py` was silently dropped!
3. Qwen 14B then inspected `HttpRequest` skeletons and tried editing `request.py`, failing the task.

On the right, look at our SWERank pipeline:
1. Phase 1 (`SWERankEmbed-Large`) retrieved `django/views/static.py/was_modified_since` at Rank #5 among all functions in Django.
2. Phase 2 (`SweRankLLM-Small`) inspected the Top-20 full function bodies simultaneously, saw `re.match(...)` followed immediately by `matches[1]` without a `None` check, and promoted `was_modified_since` from Rank #5 straight to **Rank #1** (`[4] > ...`).
3. Finally, Qwen 14B generated the exact 2-line fix and resolved the issue!""")

    # =========================================================================
    # SLIDE 8: EXPERIMENTAL SETUP
    # =========================================================================
    s8 = prs.slides.add_slide(content_layout)
    add_title_block(s8, "Experimental Setup & Local Environment", "Methodology", 8)

    add_card(
        s8, 2.67, 4.0, 9.8, 4.3,
        title="Local Hardware & Runtime",
        bullets=[
            ("Workstation GPU:", "16 GB VRAM, 32 GB RAM, 6-core CPU."),
            ("Inference Server:", "LM Studio 0.4.26 (OpenAI-compatible API)."),
            ("Quantization:", "FP16 → Q8_0 GGUF (~7.5 GB) for 16 GB fit."),
        ],
        top_accent=UT_CHARCOAL, bg_color=UT_LIGHT_BG, border_color=UT_SLATE,
        title_size=24, body_size=20
    )

    add_card(
        s8, 2.67, 8.65, 9.8, 4.6,
        title="Benchmark & Evaluation Runs",
        bullets=[
            ("SWE-bench Lite:", "274 function-level tasks (of 300 total)."),
            ("Run 1 (Baseline):", "Agentless end-to-end with Qwen 2.5 14B."),
            ("Run 2 (Oracle):", "Ground-truth file/function + Qwen 14B repair."),
            ("Run 3 (Ours):", "SWERank Embed + Rerank + Qwen 14B repair."),
        ],
        top_accent=UT_TEAL, bg_color=UT_TEAL_BG, border_color=UT_TEAL,
        title_size=24, body_size=20
    )

    # Right side: Models Table
    rows, cols = 4, 3
    tbl_shape = s8.shapes.add_table(rows, cols, Inches(13.0), Inches(4.0), Inches(11.15), Inches(5.8))
    tbl = tbl_shape.table
    tbl.columns[0].width = Inches(4.9)
    tbl.columns[1].width = Inches(3.8)
    tbl.columns[2].width = Inches(2.45)

    headers = ["Model", "Pipeline Role", "Size / Format"]
    data_rows = [
        ["Qwen2.5-Coder-14B-Instruct", "Baseline & Patch Repair", "14B (Local)"],
        ["SWERankEmbed-Large", "Phase 1 Function Retrieval", "7B (Q8_0 GGUF)"],
        ["SweRankLLM-Small", "Phase 2 Listwise Reranker", "7B (Q8_0 GGUF)"],
    ]

    for c_idx, h_txt in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = UT_CHARCOAL
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = h_txt
        r.font.name = "Arial Black"
        r.font.size = Pt(18)
        r.font.color.rgb = WHITE

    for r_idx, row_vals in enumerate(data_rows, 1):
        for c_idx, val in enumerate(row_vals):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if r_idx % 2 == 1 else UT_LIGHT_BG
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = val
            r.font.name = "Arial"
            r.font.size = Pt(18)
            r.font.bold = (c_idx == 0)
            r.font.color.rgb = UT_ORANGE if (r_idx > 1 and c_idx == 0) else UT_CHARCOAL

    add_card(
        s8, 13.0, 10.2, 11.15, 3.05,
        title="Metrics Tracked Across All Runs",
        bullets=[
            ("Localization:", "File@1 and Function@5 accuracy vs. developer ground truth."),
            ("End-to-End:", "Test-verified Resolve Rate, Token Footprint, & Wall-Clock Latency."),
        ],
        top_accent=UT_ORANGE, bg_color=UT_ORANGE_BG, border_color=UT_ORANGE,
        title_size=22, body_size=19
    )

    set_notes(s8, """[Target: ~0:45]
All experiments ran locally on my workstation with 16 GB of GPU VRAM, 32 GB of system RAM, and LM Studio 0.4.26.

To make everything fit comfortably in 16 GB VRAM:
- I used `Qwen2.5-Coder-14B-Instruct` for both the Agentless baseline and all Phase 3 patch generation.
- For Phase 1, I converted `SWERankEmbed-Large` (7B) from Hugging Face to `Q8_0` GGUF (~7.5 GB), preserving >99.9% embedding cosine fidelity instead of using the 137M small variant.
- For Phase 2, I chose `SweRankLLM-Small` (7B) converted to `Q8_0` GGUF because the 32B large reranker exceeds 16 GB VRAM.

We evaluated all 3 configurations—Local Baseline, Oracle Upper Bound, and SWERank + Agentless—across SWE-bench Lite (the 274 function-modifying issues used in SWERank's benchmark protocol).""")

    # =========================================================================
    # SLIDE 9: RESEARCH QUESTIONS
    # =========================================================================
    s9 = prs.slides.add_slide(content_layout)
    add_title_block(s9, "Research Questions", "Evaluation Framework", 9)

    rqs = [
        ("RQ1", "Local Agentless Baseline",
         "How effectively does standard Agentless perform when executed locally with Qwen2.5-Coder-14B compared to the commercial GPT-4o baseline?",
         UT_TEAL, UT_TEAL_BG),
        ("RQ2", "Localization Bottleneck & SWERank Recovery",
         "To what extent is local repair bottlenecked by localization, and how much accuracy does SWERank (Embed + Rerank) recover relative to an Oracle upper bound?",
         UT_ORANGE, UT_ORANGE_BG),
        ("RQ3", "Cost & Inference Efficiency",
         "What are the financial (API-equivalent cost) and computational (token count & latency) trade-offs of our local pipeline vs. cloud frontier and local baselines?",
         UT_CHARCOAL, UT_LIGHT_BG),
    ]

    for idx, (tag, subtitle, question, acc, bg) in enumerate(rqs):
        ry = 4.0 + idx * 3.15
        box = s9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(2.67), Inches(ry), Inches(21.5), Inches(2.8))
        box.adjustments[0] = 0.04
        box.fill.solid()
        box.fill.fore_color.rgb = bg
        box.line.color.rgb = acc
        box.line.width = Pt(2.0)

        # Left Badge Pill
        badge = s9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(2.95), Inches(ry + 0.35), Inches(2.5), Inches(2.1))
        badge.adjustments[0] = 0.1
        badge.fill.solid()
        badge.fill.fore_color.rgb = acc
        badge.line.fill.background()
        btf = badge.text_frame
        btf.vertical_anchor = MSO_ANCHOR.MIDDLE
        bp = btf.paragraphs[0]
        bp.alignment = PP_ALIGN.CENTER
        br = bp.add_run()
        br.text = tag
        br.font.name = "Arial Black"
        br.font.size = Pt(38)
        br.font.color.rgb = WHITE

        # Question Text
        qtb = s9.shapes.add_textbox(Inches(5.8), Inches(ry + 0.3), Inches(18.0), Inches(2.2))
        qtf = qtb.text_frame
        qtf.word_wrap = True
        qp0 = qtf.paragraphs[0]
        qp0.space_after = Pt(6)
        qr0 = qp0.add_run()
        qr0.text = subtitle
        qr0.font.name = "Arial Black"
        qr0.font.size = Pt(22)
        qr0.font.color.rgb = acc

        qp1 = qtf.add_paragraph()
        qr1 = qp1.add_run()
        qr1.text = question
        qr1.font.name = "Arial"
        qr1.font.size = Pt(21)
        qr1.font.color.rgb = UT_CHARCOAL

    set_notes(s9, """[Target: ~0:45]
Notice how neither paper answered the intersection we care about: Agentless focused primarily on GPT-4o, and SWERank only evaluated file-level downstream repair with SWE-Fixer—never testing function-level SWERank inside Agentless on consumer 14B local models.

This led to three concrete Research Questions:
- RQ1 quantifies how much Agentless degrades when moving from GPT-4o to a local 14B model.
- RQ2 tests whether localization is truly the bottleneck using an Oracle upper bound, and measures how much SWERank's two-stage localization recovers.
- RQ3 measures the practical cost and latency trade-offs across all runs.""")

    # =========================================================================
    # SLIDE 10: RQ1 RESULTS (LOCAL BASELINE)
    # =========================================================================
    s10 = prs.slides.add_slide(content_layout)
    add_title_block(s10, "RQ1: Local Agentless Drops Sharply at Localization", "Results — RQ1", 10)

    add_picture_fit(
        s10, os.path.join(ASSETS_DIR, "pres_rq1_baseline.png"),
        2.67, 3.9, 14.9, 8.8, frame_color=UT_SLATE
    )

    add_stat_tile(s10, 18.0, 4.0, 6.15, 2.7, "-17.4 pts", "File@1 Accuracy", "69.7% (GPT-4o) → 52.3% (Qwen)", UT_ORANGE, UT_ORANGE_BG)
    add_stat_tile(s10, 18.0, 7.0, 6.15, 2.7, "-7.0 pts", "Function@5 Accuracy", "52.0% (GPT-4o) → 45.0% (Qwen)", UT_CHARCOAL, UT_LIGHT_BG)
    add_stat_tile(s10, 18.0, 10.0, 6.15, 2.7, "-7.3 pts", "Final Resolve Rate", "32.0% (96/300) → 24.7% (74/300)", UT_TEAL, UT_TEAL_BG)

    set_notes(s10, """[Target: ~1:00]
Here are the results for RQ1 comparing Agentless with GPT-4o against our local Qwen 2.5 14B baseline.

Look at where the largest degradation happens:
- File@1 accuracy plummets by 17.4 percentage points, from 69.7% down to 52.3%. Nearly half the time, the local 14B model fails to put the right file at Rank 1 when forced to guess from directory names alone.
- Function@5 drops from 52.0% to 45.0%.
- As a direct consequence, end-to-end Resolve Rate drops from 32.0% (96 resolved tasks) down to 24.7% (74 resolved tasks).

This confirms that heuristic repository-tree guessing and skeletonization are particularly punishing for smaller open-weights models.""")

    # =========================================================================
    # SLIDE 11: RQ2 RESULTS (SWERANK + ORACLE)
    # =========================================================================
    s11 = prs.slides.add_slide(content_layout)
    add_title_block(s11, "RQ2: Neural Localization Surpasses GPT-4o Resolve Rate", "Results — RQ2", 11)

    add_picture_fit(
        s11, os.path.join(ASSETS_DIR, "pres_rq2_swerank_results.png"),
        2.67, 3.85, 15.6, 9.1, frame_color=UT_SLATE
    )

    add_stat_tile(s11, 18.65, 3.95, 5.5, 2.7, "38.7%", "Oracle Upper Bound", "Perfect FL + Qwen 14B (+14.0 pts)", UT_OLIVE, RGBColor(0xF4, 0xF9, 0xEB))
    add_stat_tile(s11, 18.65, 6.95, 5.5, 2.85, "79.2%", "Function@5 (SWERank)", "+34.2 pts over local baseline\nPhase 1: 77.0% → Phase 2: 79.2%", UT_ORANGE, UT_ORANGE_BG)
    add_stat_tile(s11, 18.65, 10.1, 5.5, 2.85, "32.5%", "Final Resolve Rate (89/274)", "Exceeds Agentless GPT-4o (32.0%)\nusing 100% local models!", UT_ORANGE, UT_ORANGE_BG)

    set_notes(s11, """[Target: ~1:15]
Turning to RQ2, let's first look at the green hatched Oracle bars: when we bypass localization completely and feed Qwen 2.5 14B the exact ground-truth file and function, its Resolve Rate leaps from 24.7% all the way to 38.7%! That proves localization—not coding ability—was holding Qwen 14B back.

Now look at the Burnt Orange bars—our actual SWERank + Agentless pipeline:
- File@1 rises from 52.3% to 74.5% (+22.2 points), beating even GPT-4o's 69.7%!
- Function@5 jumps from 45.0% to 79.2% (+34.2 points), with Phase 2 reranking boosting both File@1 (71.2% → 74.5%) and Function@1 (48.9% → 58.4%).
- Most importantly, those localization gains transfer cleanly into end-to-end bug fixing: SWERank + Qwen 14B resolves 32.5% (89/274 tasks), surpassing the original Agentless GPT-4o result of 32.0%!""")

    # =========================================================================
    # SLIDE 12: RQ3 RESULTS (COST & LATENCY EFFICIENCY)
    # =========================================================================
    s12 = prs.slides.add_slide(content_layout)
    add_title_block(s12, "RQ3: 134× Lower Cost and 4.8× Faster Inference", "Results — RQ3", 12)

    add_picture_fit(
        s12, os.path.join(ASSETS_DIR, "pres_rq3_cost_latency.png"),
        2.67, 3.85, 21.5, 7.65, frame_color=UT_SLATE
    )

    add_stat_tile(s12, 2.67, 11.75, 6.85, 2.05, "$0.0052 / task", "134× Cheaper API Equiv.", "GPT-4o: $0.700  •  Self-hosted: ~$0.00", UT_ORANGE, UT_ORANGE_BG)
    add_stat_tile(s12, 9.95, 11.75, 6.9, 2.05, "$0.016 / fix", "136× Lower Cost / Bug", "GPT-4o: $2.19  •  Full run: $1.44 vs $210", UT_CHARCOAL, UT_LIGHT_BG)
    add_stat_tile(s12, 17.3, 11.75, 6.85, 2.05, "42.3s / task", "4.8× Faster Than Agentless", "P2 Rerank (1.9s) + P3 Repair (40.4s)", UT_TEAL, UT_TEAL_BG)

    set_notes(s12, """[Target: ~1:00]
For RQ3, we evaluated financial cost and local wall-clock latency:

Because our models ran locally via LM Studio, the direct API fee was zero dollars (~$0.0003 in electricity). To compare fairly on a dollar footing against GPT-4o ($5/$15 per 1M tokens in Agentless), we used published serverless rate cards from Together AI and DeepInfra ($0.02/1M embedding, $0.18/1M 7B reranker, $0.30/$0.60 14B coder) multiplied by our exact measured token logs (117.6k Phase 1, 3.97k Phase 2, 6.75k Phase 3).
- Left panel: SWERank + Qwen 14B averages just $0.0052 per task and $0.016 per resolved bug—134× to 136× cheaper than GPT-4o ($0.70/task, $2.19/fix).
- Right panel: Because SWERank replaces Agentless's slow 134-second multi-prompt localization loop with pre-indexed embeddings plus a 1.9-second rerank, online execution drops from 201.8s down to 42.3s—nearly 5× faster (and still 2.6× faster even when indexing a repository cold).""")

    # =========================================================================
    # SLIDE 13: CONCLUSION (Template Slide 15 Dark Layout Updated In-Place)
    # =========================================================================
    for sh in slide_thanks.shapes:
        if sh.name == "Title Placeholder 7":
            tf = sh.text_frame
            tf.clear()
            p = tf.paragraphs[0]
            r = p.add_run()
            r.text = "THANK YOU."
            r.font.name = "Arial Black"
            r.font.size = Pt(88)
            r.font.bold = True
            r.font.color.rgb = WHITE
            p2 = tf.add_paragraph()
            p2.space_before = Pt(14)
            r2 = p2.add_run()
            r2.text = "Questions & Discussion"
            r2.font.name = "Arial"
            r2.font.size = Pt(34)
            r2.font.color.rgb = UT_AMBER
        elif sh.name == "Straight Connector 6":
            sh.top = Inches(2.5)
            sh.height = Inches(10.0)
        elif sh.name == "TextBox 5":
            sh.top = Inches(2.6)
            sh.height = Inches(10.0)
            sh.width = Inches(11.0)
            tf = sh.text_frame
            tf.clear()
            takeaways = [
                ("1. Localization Was the Bottleneck", "14B local models have strong repair capability (38.7% Oracle), but fail under filename + skeleton heuristics."),
                ("2. Retrieval + Reranking Closes the Gap", "SWERank boosts Function@5 to 79.2% and lifts local resolve rate from 24.7% → 32.5%, beating GPT-4o (32.0%)."),
                ("3. Practical Local Engineering", "Fits on a single 16 GB consumer GPU, 134× cheaper API-equivalent cost, and 4.8× faster than local Agentless."),
                ("Repository", "github.com/amuniyappa/nondetproject\nAkshay Muniyappa  •  asm4795"),
            ]
            first = True
            for head, body in takeaways:
                p = tf.paragraphs[0] if first else tf.add_paragraph()
                first = False
                p.space_after = Pt(5)
                r1 = p.add_run()
                r1.text = head
                r1.font.name = "Arial Black"
                r1.font.size = Pt(22)
                r1.font.color.rgb = UT_AMBER if "Repository" not in head else WHITE

                p_b = tf.add_paragraph()
                p_b.space_after = Pt(20)
                r2 = p_b.add_run()
                r2.text = body
                r2.font.name = "Arial"
                r2.font.size = Pt(19)
                r2.font.color.rgb = RGBColor(0xE5, 0xE7, 0xEB)

    set_notes(slide_thanks, """[Target: ~0:45]
To wrap up, three key takeaways from this work:
1. Smaller local 14B models aren't blocked by patch-writing ability—their main bottleneck in Agentless is heuristic localization losing code context through filenames and skeletons.
2. Replacing Agentless localization with SWERank's full-body embeddings and listwise reranking elevates local 14B repair to 32.5%—matching and slightly beating commercial GPT-4o.
3. All of this runs privately on a single 16 GB GPU at 4.8× faster speed and over 130× lower compute cost.

Everything is open-sourced in my GitHub repository linked on the slide. Thank you, and I'm happy to take any questions!""")

    # Reorder sldIdLst: Cover (0), Thanks (1), Slides 2..12 (2..12) -> put Thanks LAST!
    thanks_id = sldIdLst[1]
    sldIdLst.remove(thanks_id)
    sldIdLst.append(thanks_id)

    prs.save(OUT_PPTX)
    print(f"✓ Saved presentation with {len(prs.slides)} slides to: {OUT_PPTX}")


if __name__ == "__main__":
    build_deck()
