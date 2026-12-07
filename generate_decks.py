import glob
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


# -------------------------------------------------------------
# MICROSOFT FLUENT / AZURE DESIGN SYSTEM
# -------------------------------------------------------------
FONT_FAMILY = "Segoe UI"

MS_DARK_NAVY = RGBColor(0, 32, 80)       # #002050 - Hero & Primary Headers
MS_SLATE = RGBColor(30, 41, 59)          # #1E293B - Body Text
MS_MUTED = RGBColor(96, 94, 92)          # #605E5C - Fluent Neutral Secondary
MS_AZURE = RGBColor(0, 120, 212)         # #0078D4 - Azure Blue
MS_CYAN = RGBColor(80, 230, 255)         # #50E6FF - Hero Highlight
MS_PURPLE = RGBColor(92, 45, 145)        # #5C2D91 - Microsoft Purple
MS_GREEN = RGBColor(16, 124, 16)         # #107C10 - Microsoft Green (Pass / 0% leak)
MS_ORANGE = RGBColor(216, 59, 1)         # #D83B01 - Microsoft Alert (Baseline leak)
MS_CANVAS = RGBColor(243, 242, 241)      # #F3F2F1 - Fluent Light Canvas
MS_CARD_BG = RGBColor(255, 255, 255)     # #FFFFFF - Card Surface
MS_BORDER = RGBColor(225, 223, 221)      # #E1DFDD - Card Border
MS_SOFT_BLUE = RGBColor(239, 246, 252)   # #EFF6FC - Soft Azure Tint
MS_DARK_CARD = RGBColor(10, 50, 108)     # #0A326C - Hero Card Surface
WHITE = RGBColor(255, 255, 255)


def _set_slide_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_rect(slide, left, top, width, height, fill_color, border_color=None, border_pt=1.0, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if border_color is not None:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(border_pt)
    else:
        shape.line.fill.background()
    if rounded and len(shape.adjustments) > 0:
        shape.adjustments[0] = 0.04
    return shape


def _add_textbox(slide, left, top, width, height, text="", font_size=14, bold=False,
                 color=MS_SLATE, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.text = text
    p.alignment = align
    p.font.name = FONT_FAMILY
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.color.rgb = color
    return box


def _add_header_and_footer(slide, tag: str, title: str, subtitle: str, slide_num: int, total_slides: int) -> None:
    _set_slide_bg(slide, MS_CANVAS)
    # Top Azure Blue accent bar
    _add_rect(slide, Inches(0), Inches(0), Inches(13.333), Inches(0.08), MS_AZURE)

    # Header text block
    header = slide.shapes.add_textbox(Inches(0.7), Inches(0.28), Inches(11.9), Inches(1.3))
    tf = header.text_frame
    tf.word_wrap = True

    p_tag = tf.paragraphs[0]
    p_tag.text = tag.upper()
    p_tag.font.name = FONT_FAMILY
    p_tag.font.size = Pt(11)
    p_tag.font.bold = True
    p_tag.font.color.rgb = MS_AZURE
    p_tag.space_after = Pt(2)

    p_title = tf.add_paragraph()
    p_title.text = title
    p_title.font.name = FONT_FAMILY
    p_title.font.size = Pt(26)
    p_title.font.bold = True
    p_title.font.color.rgb = MS_DARK_NAVY
    p_title.space_after = Pt(2)

    p_sub = tf.add_paragraph()
    p_sub.text = subtitle
    p_sub.font.name = FONT_FAMILY
    p_sub.font.size = Pt(13)
    p_sub.font.color.rgb = MS_MUTED

    # Subtle divider line under header
    _add_rect(slide, Inches(0.7), Inches(1.58), Inches(11.933), Inches(0.015), MS_BORDER)

    # Footer
    _add_textbox(
        slide, Inches(0.7), Inches(7.05), Inches(8.0), Inches(0.3),
        "SovereignGate  |  Microsoft Agentathon 2026  •  learn.founderz.com",
        font_size=9.5, color=MS_MUTED
    )
    _add_textbox(
        slide, Inches(11.3), Inches(7.05), Inches(1.333), Inches(0.3),
        f"{slide_num} / {total_slides}",
        font_size=9.5, bold=True, color=MS_MUTED, align=PP_ALIGN.RIGHT
    )


def _add_card(slide, left, top, width, height, heading: str, body_lines: list,
              accent_color: RGBColor = MS_AZURE, bg_color: RGBColor = MS_CARD_BG,
              top_strip: bool = True):
    _add_rect(slide, left, top, width, height, bg_color, border_color=MS_BORDER, border_pt=1.0, rounded=True)
    if top_strip:
        _add_rect(slide, left, top, width, Inches(0.07), accent_color)
    else:
        _add_rect(slide, left, top, Inches(0.08), height, accent_color)

    pad_left = Inches(0.22) if top_strip else Inches(0.28)
    pad_top = Inches(0.20) if top_strip else Inches(0.14)
    tb = slide.shapes.add_textbox(left + pad_left, top + pad_top, width - pad_left - Inches(0.18), height - pad_top - Inches(0.12))
    tf = tb.text_frame
    tf.word_wrap = True

    p_head = tf.paragraphs[0]
    p_head.text = heading
    p_head.font.name = FONT_FAMILY
    p_head.font.size = Pt(14.5)
    p_head.font.bold = True
    p_head.font.color.rgb = MS_DARK_NAVY
    p_head.space_after = Pt(6)

    for line in body_lines:
        p = tf.add_paragraph()
        p.text = line
        p.font.name = FONT_FAMILY
        p.font.size = Pt(12)
        p.font.color.rgb = MS_SLATE
        p.space_after = Pt(4)


# -------------------------------------------------------------
# 1. BUILD MICROSOFT-THEMED PPTX PRESENTATION
# -------------------------------------------------------------
def create_pptx():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    total_slides = 8

    # ---------------------------------------------------------
    # SLIDE 1: HERO COVER (DARK MICROSOFT AZURE)
    # ---------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    _set_slide_bg(s1, MS_DARK_NAVY)
    _add_rect(s1, Inches(0), Inches(0), Inches(13.333), Inches(0.10), MS_AZURE)

    # Pill badge
    _add_rect(s1, Inches(0.9), Inches(0.95), Inches(5.6), Inches(0.42), MS_DARK_CARD, border_color=MS_AZURE, border_pt=1.2, rounded=True)
    _add_textbox(
        s1, Inches(0.9), Inches(0.95), Inches(5.6), Inches(0.42),
        "MICROSOFT AGENTATHON 2026  •  TRACK 3: ARCHITECT",
        font_size=11, bold=True, color=MS_CYAN, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE
    )

    _add_textbox(s1, Inches(0.9), Inches(1.65), Inches(11.5), Inches(0.9), "SovereignGate", font_size=46, bold=True, color=WHITE)
    _add_textbox(
        s1, Inches(0.9), Inches(2.60), Inches(10.8), Inches(0.9),
        "A privacy-first, residency-grounded multi-agent MVP on Azure AI Foundry for enterprise contract analysis.",
        font_size=20, color=RGBColor(203, 213, 225)
    )

    # 3 Bottom Hero KPI Cards
    hero_cards = [
        ("0 / 144", "Planted Values Leaked", "Presidio + custom recognizers vs. 50.69% regex baseline leakage across 36 contracts."),
        ("3 Boundaries", "Fail-Closed Architecture", "Sentinel (raw text) -> Dispatcher (sanitized) -> Reconstructor (integrity gate)."),
        ("Azure Native", "Control & Observability", "Azure AI Search policy grounding, Content Safety Prompt Shields, and OpenTelemetry."),
    ]
    for i, (metric, label, desc) in enumerate(hero_cards):
        cx = Inches(0.9 + i * 3.92)
        cy = Inches(4.25)
        _add_rect(s1, cx, cy, Inches(3.68), Inches(2.25), MS_DARK_CARD, border_color=MS_AZURE, border_pt=1.2, rounded=True)
        _add_rect(s1, cx, cy, Inches(3.68), Inches(0.07), MS_CYAN)
        _add_textbox(s1, cx + Inches(0.22), cy + Inches(0.22), Inches(3.24), Inches(0.55), metric, font_size=26, bold=True, color=MS_CYAN)
        _add_textbox(s1, cx + Inches(0.22), cy + Inches(0.80), Inches(3.24), Inches(0.35), label, font_size=13.5, bold=True, color=WHITE)
        _add_textbox(s1, cx + Inches(0.22), cy + Inches(1.20), Inches(3.24), Inches(0.9), desc, font_size=11.5, color=RGBColor(203, 213, 225))

    _add_textbox(
        s1, Inches(0.9), Inches(6.95), Inches(11.5), Inches(0.3),
        "learn.founderz.com Competition Submission  |  Python + Azure AI Foundry + Streamlit",
        font_size=10, color=RGBColor(148, 163, 184)
    )

    # ---------------------------------------------------------
    # SLIDE 2: STEP 1 — BUSINESS PROBLEM & MULTI-AGENT RATIONALE
    # ---------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s2, "STEP 1: SOLUTION DESIGN",
        "Business Problem, Users & Multi-Agent Rationale",
        "Why contract AI requires privilege separation instead of a single monolithic prompt",
        2, total_slides
    )

    _add_card(
        s2, Inches(0.7), Inches(1.85), Inches(6.1), Inches(1.52),
        "Intended Users & Scenario",
        [
            "Legal Counsel, Procurement Managers, and DPO/Compliance Reviewers analyzing commercial agreements.",
            "Teams need rapid summaries of fees, liabilities, and governing law without exposing party identities."
        ],
        accent_color=MS_AZURE, top_strip=False
    )
    _add_card(
        s2, Inches(0.7), Inches(3.55), Inches(6.1), Inches(1.52),
        "The Privacy & Residency Bottleneck",
        [
            "Contracts carry PII, legal entity names, and commercial terms subject to UK GDPR, DPA 2018, and EU SCCs.",
            "Without deterministic controls, organizations block LLM adoption altogether."
        ],
        accent_color=MS_ORANGE, top_strip=False
    )
    _add_card(
        s2, Inches(0.7), Inches(5.25), Inches(6.1), Inches(1.55),
        "Why Multi-Agent Beats a Single Agent",
        [
            "A single agent seeing raw PII + untrusted contract text violates least privilege (prompt injection risk).",
            "Splitting Sentinel, Dispatcher, and Reconstructor enforces deterministic redaction and auditable handoffs."
        ],
        accent_color=MS_PURPLE, top_strip=False
    )

    # Right highlight panel
    _add_card(
        s2, Inches(7.1), Inches(1.85), Inches(5.53), Inches(4.95),
        "SovereignGate's Governed Path",
        [
            "1. Local Deterministic Redaction: Presidio + custom contract recognizers mask entities before any model call.",
            "",
            "2. Policy-Grounded Routing: Azure AI Search retrieves UK/EU residency rules using tier + legal references only (zero contract text sent to Search).",
            "",
            "3. Fail-Closed Guarantees: Unclassified residency, unapproved regions, or malformed placeholders block delivery automatically.",
            "",
            "4. Human-in-the-Loop Audit: Unknown tokens trigger explicit compliance review before restoration."
        ],
        accent_color=MS_AZURE, bg_color=MS_SOFT_BLUE, top_strip=True
    )

    # ---------------------------------------------------------
    # SLIDE 3: STEP 3 — END-TO-END MULTI-AGENT ARCHITECTURE
    # ---------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s3, "STEP 3: END-TO-END WORKFLOW",
        "Three Specialized Roles, One Clear Data Path",
        "Clear logical boundaries in Python MVP designed for Azure service-level separation",
        3, total_slides
    )

    agents = [
        (
            "1. Compliance Sentinel", MS_AZURE,
            [
                "Boundary: Only role touching raw text.",
                "Tools: Presidio + custom ORG/MONEY regex recognizers.",
                "Output: Sanitized text ({{ORG_1}}, {{MONEY_1}}), residency tier (UK_ONLY / EU_ONLY), and in-memory vault.",
                "Handoff: Raw values stay local; never sent to Search or LLM."
            ]
        ),
        (
            "2. Sovereign Dispatcher", MS_PURPLE,
            [
                "Boundary: Sanitized text only.",
                "Tools: Azure AI Search policy index, Content Safety Prompt Shields, Azure AI Foundry.",
                "Action: Verifies allowed regions against SOVEREIGN_ROUTING_TABLE, then calls regional deployment.",
                "Output: Raw model response with preserved tokens."
            ]
        ),
        (
            "3. Reconstructor & Audit", MS_GREEN,
            [
                "Boundary: Integrity verification gate.",
                "Tools: Placeholder regex validator + request vault.",
                "Action: Checks every {{TOKEN}} against vault; flags unknown or malformed tokens for human review.",
                "Output: Restored response + compliance audit JSON."
            ]
        ),
    ]

    for i, (name, accent, lines) in enumerate(agents):
        cx = Inches(0.7 + i * 4.12)
        _add_card(s3, cx, Inches(1.90), Inches(3.68), Inches(3.95), name, lines, accent_color=accent, top_strip=True)
        if i < 2:
            _add_textbox(
                s3, cx + Inches(3.70), Inches(3.55), Inches(0.40), Inches(0.5),
                "->", font_size=22, bold=True, color=MS_AZURE, align=PP_ALIGN.CENTER
            )

    _add_card(
        s3, Inches(0.7), Inches(6.05), Inches(11.93), Inches(0.82),
        "Fail-Closed Trust Boundary",
        ["Unrecognized jurisdiction, empty policy-index citations, region mismatch, Prompt Shield attack detection, or unknown placeholders all halt delivery."],
        accent_color=MS_DARK_NAVY, bg_color=MS_SOFT_BLUE, top_strip=False
    )

    # ---------------------------------------------------------
    # SLIDE 4: STEP 2 — CONTROL PLANE, GOVERNANCE & OBSERVABILITY
    # ---------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s4, "STEP 2: PRODUCTION READINESS",
        "Governance, Safety & Diagnostic Observability",
        "Azure-native policy grounding, prompt screening, and OpenTelemetry insights",
        4, total_slides
    )

    grid_cards = [
        (
            "Azure AI Search Policy Grounding", MS_AZURE,
            [
                "Corpus indexes UK GDPR, Data Protection Act 2018, and EU SCC (2021/914) references.",
                "Queries use only jurisdiction tier + fixed legal text; document text never leaves Sentinel.",
                "Requires citable policy sources before routing."
            ]
        ),
        (
            "Residency-Aligned Foundry Routing", MS_PURPLE,
            [
                "SOVEREIGN_ROUTING_TABLE maps UK_ONLY (uk-south) and EU_ONLY (west-europe, sweden-central, france-central).",
                "Validates configured deployment against Search-returned allowed_regions."
            ]
        ),
        (
            "Azure AI Content Safety Prompt Shields", MS_ORANGE,
            [
                "Inspects sanitized prompts after deterministic redaction.",
                "Blocks adversarial instructions embedded inside untrusted contract clauses before Foundry inference."
            ]
        ),
        (
            "OpenTelemetry & Diagnostic Playbook", MS_GREEN,
            [
                "Exports spans (redaction, Search, Prompt Shields, inference, integrity) to Application Insights without vault values.",
                "Diagnoses placeholder drift (unknown_count), regional latency spikes, token cost, and missing policy rules."
            ]
        ),
    ]

    for idx, (heading, accent, lines) in enumerate(grid_cards):
        col = idx % 2
        row = idx // 2
        cx = Inches(0.7 + col * 6.08)
        cy = Inches(1.88 + row * 2.52)
        _add_card(s4, cx, cy, Inches(5.85), Inches(2.30), heading, lines, accent_color=accent, top_strip=True)

    # ---------------------------------------------------------
    # SLIDE 5: STEP 2 — EVALUATION STRATEGY & MEASURED RESULTS
    # ---------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s5, "STEP 2: EVALUATION STRATEGY",
        "Measured Synthetic Leakage & CI Regression Gate",
        "36 synthetic contracts (12 clean, 12 messy, 12 adversarial) · 144 planted sensitive values",
        5, total_slides
    )

    # Top KPI Callouts
    _add_rect(s5, Inches(0.7), Inches(1.85), Inches(5.85), Inches(1.45), MS_CARD_BG, border_color=MS_BORDER, rounded=True)
    _add_rect(s5, Inches(0.7), Inches(1.85), Inches(0.10), Inches(1.45), MS_ORANGE)
    _add_textbox(s5, Inches(1.0), Inches(1.98), Inches(2.2), Inches(0.7), "50.69%", font_size=36, bold=True, color=MS_ORANGE)
    _add_textbox(s5, Inches(1.0), Inches(2.70), Inches(5.3), Inches(0.45), "Regex Baseline Leakage (73 / 144 planted values leaked across 36 contracts)", font_size=12, color=MS_SLATE)

    _add_rect(s5, Inches(6.78), Inches(1.85), Inches(5.85), Inches(1.45), MS_CARD_BG, border_color=MS_BORDER, rounded=True)
    _add_rect(s5, Inches(6.78), Inches(1.85), Inches(0.10), Inches(1.45), MS_GREEN)
    _add_textbox(s5, Inches(7.08), Inches(1.98), Inches(2.2), Inches(0.7), "0.00%", font_size=36, bold=True, color=MS_GREEN)
    _add_textbox(s5, Inches(7.08), Inches(2.70), Inches(5.3), Inches(0.45), "Presidio + Custom Recognizers (0 / 144 planted values leaked; 0 / 144 vault leaks)", font_size=12, color=MS_SLATE)

    # Native Comparison Table
    table_shape = s5.shapes.add_table(3, 6, Inches(0.7), Inches(3.55), Inches(11.93), Inches(1.85))
    table = table_shape.table
    headers = ["Detector", "Contracts", "Planted Values", "Values Leaked", "Leak Rate", "Vault Values Leaked"]
    rows = [
        ["Regex baseline", "36", "144", "73", "50.69%", "0 / 71"],
        ["Presidio + custom recognizers", "36", "144", "0", "0.00%", "0 / 144"],
    ]
    col_widths = [Inches(3.6), Inches(1.4), Inches(1.7), Inches(1.7), Inches(1.5), Inches(2.03)]
    for c_idx, w in enumerate(col_widths):
        table.columns[c_idx].width = w

    for c_idx, h in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = MS_DARK_NAVY
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.name = FONT_FAMILY
        p.font.size = Pt(12)
        p.font.bold = True
        p.font.color.rgb = WHITE
        p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER

    for r_idx, row_data in enumerate(rows, start=1):
        for c_idx, val in enumerate(row_data):
            cell = table.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if r_idx == 1 else MS_SOFT_BLUE
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_FAMILY
            p.font.size = Pt(12.5)
            p.font.bold = (r_idx == 2)
            p.font.color.rgb = MS_GREEN if (r_idx == 2 and c_idx in (3, 4)) else (MS_ORANGE if (r_idx == 1 and c_idx in (3, 4)) else MS_SLATE)
            p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER

    _add_card(
        s5, Inches(0.7), Inches(5.65), Inches(11.93), Inches(1.15),
        "Continuous Evaluation Lifecycle (CI Gate + Foundry Evaluators)",
        [
            "GitHub Actions (.github/workflows/evaluation.yml) runs unit tests and blocks PRs on any Presidio leakage.",
            "Hosted evaluate_foundry.py adds model-assisted Groundedness, Relevance, Task Adherence, and Content Safety scoring."
        ],
        accent_color=MS_AZURE, bg_color=MS_SOFT_BLUE, top_strip=False
    )

    # ---------------------------------------------------------
    # SLIDE 6: LIVE WORKFLOW & STREAMLIT MVP
    # ---------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s6, "STEP 3: WORKING PROTOTYPE",
        "Interactive Streamlit Governance Console",
        "Live demonstration of redaction, policy citation, Foundry routing, cost tracking, and audit",
        6, total_slides
    )

    # Left: embed screenshot if available
    screenshots = sorted(glob.glob(os.path.join("screenshots", "*.png")))
    _add_rect(s6, Inches(0.7), Inches(1.88), Inches(7.1), Inches(4.88), MS_CARD_BG, border_color=MS_BORDER, rounded=True)
    if screenshots:
        s6.shapes.add_picture(screenshots[0], Inches(0.82), Inches(2.00), width=Inches(6.86))
    else:
        _add_textbox(
            s6, Inches(0.9), Inches(3.8), Inches(6.7), Inches(1.0),
            "Streamlit UI Preview (app.py): Sentinel Redaction | Policy Evidence | Foundry Metrics | Audit Record",
            font_size=14, color=MS_MUTED, align=PP_ALIGN.CENTER
        )

    # Right: 4 workflow step cards
    steps = [
        ("1. Ingest & Redact", "Sentinel masks ORG, MONEY, EMAIL, and PERSON into {{TOKEN}} placeholders locally."),
        ("2. Policy & Shield", "AI Search retrieves UK/EU allowed regions; Prompt Shields screens sanitized text."),
        ("3. Foundry Inference", "Dispatcher routes to regional deployment and records latency, tokens, and cost."),
        ("4. Integrity & Audit", "Reconstructor verifies tokens, supports human review, and logs compliance audit JSON."),
    ]
    for i, (st_title, st_desc) in enumerate(steps):
        _add_card(
            s6, Inches(8.05), Inches(1.88 + i * 1.24), Inches(4.58), Inches(1.12),
            st_title, [st_desc], accent_color=MS_AZURE if i % 2 == 0 else MS_PURPLE, top_strip=False
        )

    # ---------------------------------------------------------
    # SLIDE 7: PROTOTYPE -> PRODUCTION REFLECTION
    # ---------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s7, "COURSE REFLECTION",
        "From Prototype Idea to Production-Ready Architecture",
        "How Agentathon architecture, evaluation, and observability principles shaped SovereignGate",
        7, total_slides
    )

    stages = [
        ("Stage 1: Prototype", MS_ORANGE, [
            "Simple regex masking + direct LLM call.",
            "Measured 50.69% leakage on messy & adversarial contracts."
        ]),
        ("Stage 2: Deterministic Privacy", MS_AZURE, [
            "Adopted Presidio + custom contract ORG/MONEY recognizers.",
            "Tightened span boundaries & noisy org filtering -> 0.00% leakage."
        ]),
        ("Stage 3: Policy & Safety", MS_PURPLE, [
            "Added Azure AI Search policy grounding & fail-closed routing.",
            "Integrated Prompt Shields & placeholder integrity human-review gate."
        ]),
        ("Stage 4: Production Ops", MS_GREEN, [
            "Added OpenTelemetry spans, token cost tracking, and PR CI gate.",
            "Added Foundry evaluators for groundedness, relevance & safety."
        ]),
    ]

    for i, (stage_title, accent, lines) in enumerate(stages):
        cx = Inches(0.7 + i * 3.04)
        _add_card(s7, cx, Inches(1.95), Inches(2.82), Inches(3.65), stage_title, lines, accent_color=accent, top_strip=True)

    _add_card(
        s7, Inches(0.7), Inches(5.85), Inches(11.93), Inches(0.95),
        "Key Architectural Takeaway",
        ["Treat the LLM as an untrusted reasoning engine behind deterministic privacy, policy-grounded routing, and verifiable output reconstruction."],
        accent_color=MS_DARK_NAVY, bg_color=MS_SOFT_BLUE, top_strip=False
    )

    # ---------------------------------------------------------
    # SLIDE 8: AZURE DEPLOYMENT PATH
    # ---------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    _add_header_and_footer(
        s8, "ROADMAP",
        "Azure Deployment Path & Enterprise Scale",
        "Extending logical MVP boundaries with Azure-native infrastructure and identity controls",
        8, total_slides
    )

    roadmap = [
        ("IaC with azd & Bicep", MS_AZURE, [
            "Codify Foundry, AI Search, Content Safety, Key Vault, and App Insights in Bicep for repeatable deployment."
        ]),
        ("Keyless Managed Identity", MS_PURPLE, [
            "Standardize on DefaultAzureCredential across Sentinel, Search, Prompt Shields, and Foundry."
        ]),
        ("Service-Level Separation", MS_GREEN, [
            "Host Sentinel + Reconstructor in an isolated VNet/Container App with short-TTL vault storage."
        ]),
        ("Live Foundry Evaluation", MS_ORANGE, [
            "Expand test corpus with approved representative contracts and publish hosted Foundry evaluator scores."
        ]),
    ]

    for idx, (r_title, accent, lines) in enumerate(roadmap):
        col = idx % 2
        row = idx // 2
        cx = Inches(0.7 + col * 6.08)
        cy = Inches(1.95 + row * 2.40)
        _add_card(s8, cx, cy, Inches(5.85), Inches(2.15), r_title, lines, accent_color=accent, top_strip=True)

    pptx_path = "SovereignGate_Pitch.pptx"
    prs.save(pptx_path)
    print(f"[+] PPTX generated successfully: {pptx_path}")


# -------------------------------------------------------------
# 2. BUILD PDF PRESENTATION (Matching 8 Slides, Landscape)
# -------------------------------------------------------------
def create_pdf():
    pdf_path = "SovereignGate_Pitch.pdf"
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=landscape(letter),
        leftMargin=40,
        rightMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()
    tag_style = ParagraphStyle(
        'TagStyle', parent=styles['Normal'], fontName='Helvetica-Bold',
        fontSize=10, textColor=colors.HexColor('#0078D4'), spaceAfter=4
    )
    title_style = ParagraphStyle(
        'TitleStyle', parent=styles['Heading1'], fontName='Helvetica-Bold',
        fontSize=22, textColor=colors.HexColor('#002050'), spaceAfter=4
    )
    sub_style = ParagraphStyle(
        'SubStyle', parent=styles['Normal'], fontName='Helvetica',
        fontSize=12, textColor=colors.HexColor('#605E5C'), spaceAfter=14
    )
    bullet_style = ParagraphStyle(
        'BulletStyle', parent=styles['Normal'], fontName='Helvetica',
        fontSize=11, leading=16, textColor=colors.HexColor('#1E293B'), spaceAfter=8
    )

    slides_data = [
        ("MICROSOFT AGENTATHON 2026 • TRACK 3: ARCHITECT", "SovereignGate",
         "A privacy-first, residency-grounded multi-agent MVP on Azure AI Foundry for contract analysis", [
             "0 / 144 planted values leaked using Presidio + custom recognizers (vs. 50.69% regex baseline).",
             "3 logical trust boundaries: Compliance Sentinel, Sovereign Dispatcher, and Reconstructor & Audit.",
             "Azure-native control plane: Azure AI Search policy grounding, Content Safety Prompt Shields, and OpenTelemetry.",
             "Built for learn.founderz.com competition submission."
         ]),
        ("STEP 1: SOLUTION DESIGN", "Business Problem, Users & Multi-Agent Rationale",
         "Why contract AI requires privilege separation instead of a single monolithic prompt", [
             "Intended Users: Legal Counsel, Procurement Managers, and Compliance/DPO Reviewers.",
             "Business Problem: Teams need fast contract analysis without exposing PII, fees, or party identities across UK/EU borders.",
             "Why Multi-Agent: A single agent holding raw PII + untrusted contract text violates least privilege against prompt injection.",
             "SovereignGate enforces deterministic redaction, policy-grounded routing, and fail-closed human review."
         ]),
        ("STEP 3: END-TO-END WORKFLOW", "Three Specialized Roles, One Clear Data Path",
         "Clear logical boundaries in Python MVP designed for Azure service-level separation", [
             "1. Compliance Sentinel: Only role touching raw text; masks entities into {{TOKEN}} placeholders and keeps originals in a local vault.",
             "2. Sovereign Dispatcher: Receives sanitized text only; queries AI Search by tier + legal ref, checks Prompt Shields, and calls Foundry.",
             "3. Reconstructor & Audit: Validates every placeholder against the vault; flags unknown/malformed tokens for human review.",
             "Fail-closed at every boundary: unknown jurisdiction, missing citations, region mismatch, or attack detection."
         ]),
        ("STEP 2: PRODUCTION READINESS", "Governance, Safety & Diagnostic Observability",
         "Azure-native policy grounding, prompt screening, and OpenTelemetry insights", [
             "Azure AI Search indexes UK GDPR, DPA 2018, and EU SCC (2021/914) without ever receiving document text.",
             "SOVEREIGN_ROUTING_TABLE validates regional deployments against Search-returned allowed_regions.",
             "Azure AI Content Safety Prompt Shields inspect sanitized prompts after redaction.",
             "OpenTelemetry spans diagnose placeholder drift, regional latency spikes, token cost, and missing policy rules."
         ]),
        ("STEP 2: EVALUATION STRATEGY", "Measured Synthetic Leakage & CI Regression Gate",
         "36 synthetic contracts (12 clean, 12 messy, 12 adversarial) · 144 planted sensitive values", [
             "Regex baseline: 73 / 144 planted values leaked (50.69%); 0 / 71 vault values leaked.",
             "Presidio + custom recognizers: 0 / 144 planted values leaked (0.00%); 0 / 144 vault values leaked.",
             "GitHub Actions (.github/workflows/evaluation.yml) gates PRs on unit tests and Presidio leakage.",
             "Hosted evaluate_foundry.py covers Groundedness, Relevance, Task Adherence, and Content Safety."
         ]),
        ("STEP 3: WORKING PROTOTYPE", "Interactive Streamlit Governance Console",
         "Live demonstration of redaction, policy citation, Foundry routing, cost tracking, and audit", [
             "1. Ingest & Redact: Sentinel masks ORG, MONEY, EMAIL, and PERSON locally.",
             "2. Policy & Shield: AI Search retrieves allowed regions; Prompt Shields screens sanitized text.",
             "3. Foundry Inference: Dispatcher routes to regional deployment and captures latency, tokens, and cost.",
             "4. Integrity & Audit: Reconstructor verifies tokens, supports human approval, and emits audit JSON."
         ]),
        ("COURSE REFLECTION", "From Prototype Idea to Production-Ready Architecture",
         "How Agentathon architecture, evaluation, and observability principles shaped SovereignGate", [
             "Stage 1 (Prototype): Naive regex masking leaked 50.69% of sensitive values on messy/adversarial clauses.",
             "Stage 2 (Deterministic Privacy): Presidio + custom contract recognizers and span tightening reached 0.00% leakage.",
             "Stage 3 (Policy & Safety): Added Azure AI Search grounding, Prompt Shields, and placeholder integrity review.",
             "Stage 4 (Production Ops): Added OpenTelemetry tracing, cost telemetry, PR CI gating, and Foundry evaluators."
         ]),
        ("ROADMAP", "Azure Deployment Path & Enterprise Scale",
         "Extending logical MVP boundaries with Azure-native infrastructure and identity controls", [
             "Codify Foundry, AI Search, Content Safety, Key Vault, and App Insights using azd + Bicep.",
             "Standardize on DefaultAzureCredential (Managed Identity) across all Azure service calls.",
             "Isolate Sentinel and Reconstructor inside a VNet/Container App with short-TTL vault storage.",
             "Expand evaluation with approved representative contracts and publish hosted Foundry evaluator scores."
         ]),
    ]

    elements = []
    for i, (tag, title, subtitle, bullets) in enumerate(slides_data):
        card_content = [
            [Paragraph(tag, tag_style)],
            [Paragraph(title, title_style)],
            [Paragraph(subtitle, sub_style)],
            [Spacer(1, 10)]
        ]
        for b in bullets:
            card_content.append([Paragraph(f"•  {b}", bullet_style)])

        table = Table(card_content, colWidths=[710])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F3F2F1')),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#E1DFDD')),
            ('ROUNDEDCORNERS', [8, 8, 8, 8]),
            ('TOPPADDING', (0, 0), (-1, -1), 14),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 14),
            ('LEFTPADDING', (0, 0), (-1, -1), 24),
            ('RIGHTPADDING', (0, 0), (-1, -1), 24),
        ]))

        elements.append(table)
        if i < len(slides_data) - 1:
            elements.append(PageBreak())

    doc.build(elements)
    print(f"[+] PDF generated successfully: {pdf_path}")


if __name__ == "__main__":
    create_pptx()
    create_pdf()
