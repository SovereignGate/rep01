import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

# -------------------------------------------------------------
# 1. BUILD PPTX PRESENTATION
# -------------------------------------------------------------
def create_pptx():
    prs = Presentation()
    prs.slide_width = Inches(13.333)  # 16:9 widescreen
    prs.slide_height = Inches(7.5)

    blank_layout = prs.slide_layouts[6]

    NAVY = RGBColor(15, 23, 42)
    AZURE = RGBColor(0, 120, 212)
    GRAY = RGBColor(100, 116, 139)
    LIGHT_BG = RGBColor(248, 250, 252)
    WHITE = RGBColor(255, 255, 255)

    slides_data = [
        {
            "tag": "MICROSOFT AGENTATHON 2026",
            "title": "SovereignGate",
            "subtitle": "A privacy-first Azure AI Foundry MVP for contract analysis",
            "bullets": [
                "Three logical components protect the data path: deterministic redaction, policy-guided routing, and verified restoration.",
                "Presidio + custom recognizers: 0 / 144 planted values leaked in the local synthetic run.",
                "Compared with the regex baseline: 73 / 144 values leaked (50.69%) across the same 36 contracts.",
                "An MVP foundation for privacy-aware contract workflows and Azure deployment."
            ]
        },
        {
            "tag": "THE PROBLEM",
            "title": "A Governed Path to Contract AI",
            "subtitle": "Productivity, privacy, and residency in contract workflows",
            "bullets": [
                "Contract teams need useful AI assistance while protecting party identities, personal data, and commercial terms.",
                "Residency decisions combine data jurisdiction, Azure deployment region, processing terms, and organizational policy.",
                "Policy-guided routing creates a productive alternative to broad access restrictions.",
                "SovereignGate brings deterministic privacy controls and grounded analysis into the workflow."
            ]
        },
        {
            "tag": "THE DESIGN",
            "title": "Three Components, a Clear Data Path",
            "subtitle": "The MVP separates responsibilities in one Python application",
            "bullets": [
                "Sentinel alone receives raw text; Presidio and custom recognizers redact sensitive spans and retain originals in a request-scoped vault.",
                "Dispatcher receives sanitized text and uses fixed legal-reference queries plus organization policy to select a Foundry deployment.",
                "Reconstructor verifies placeholders before restoration and offers human review for unresolved cases.",
                "The LLM adds value through classification and grounded analysis after deterministic redaction."
            ]
        },
        {
            "tag": "CONTROL PLANE",
            "title": "Policy, Safety & Observability",
            "subtitle": "Designed for the Azure deployment",
            "bullets": [
                "Azure AI Search brings UK GDPR, DPA 2018, EU SCC references, and organization routing policy into the residency decision.",
                "The routing table aligns each jurisdiction tier with a Foundry deployment and policy-approved region.",
                "Azure AI Content Safety Prompt Shields inspect sanitized prompts after redaction.",
                "OpenTelemetry traces redaction, policy lookup, route, tools, latency, tokens, and errors; the UI presents route, usage, latency, and estimated cost."
            ]
        },
        {
            "tag": "EVALUATION",
            "title": "Measured Synthetic Leakage Results",
            "subtitle": "36 contracts · 144 planted values · deterministic exact-match check",
            "bullets": [
                "Corpus: 12 clean, 12 messy, and 12 adversarial-style synthetic contracts.",
                "Regex baseline: 73 / 144 planted values leaked (50.69%); 0 / 71 values actually held in its vault leaked.",
                "Presidio + custom recognizers: 0 / 144 planted values leaked (0.00%); 0 / 144 vault values leaked.",
                "GitHub Actions runs tests and evaluation on pushes and pull requests; this reproducible result establishes a baseline for broader validation."
            ]
        },
        {
            "tag": "MVP PROGRESS",
            "title": "Continuous Improvement",
            "subtitle": "Evaluation and deployment extend in focused increments",
            "bullets": [
                "Evaluation iterations refined Presidio span boundaries, organization-entity filtering, and realistic synthetic test inputs.",
                "Foundry evaluators cover groundedness, relevance, task adherence, and safety for model-quality assessment.",
                "The local benchmark establishes a repeatable baseline; Azure deployment connects Search, inference, Prompt Shields, and Application Insights.",
                "The Streamlit MVP presents the workflow; Azure deployment adds live inference and operational traces."
            ]
        },
        {
            "tag": "AZURE DEPLOYMENT PATH",
            "title": "Build from the MVP",
            "subtitle": "Operational ownership extends the privacy boundary",
            "bullets": [
                "Provision Search, Foundry, Content Safety, and Application Insights; validate routing and end-to-end traces.",
                "Align the demo allowlist and legal-reference corpus with organization policy and reviewed regional requirements.",
                "Extend application boundaries with Azure identities, secret management, retention, and audit services.",
                "Broaden evaluation with approved representative contracts and publish hosted Foundry evaluator results."
            ]
        }
    ]

    for slide_data in slides_data:
        slide = prs.slides.add_slide(blank_layout)

        # Header Box
        header_box = slide.shapes.add_textbox(Inches(1.0), Inches(0.8), Inches(11.3), Inches(1.8))
        tf = header_box.text_frame
        tf.word_wrap = True

        # Tag
        p_tag = tf.paragraphs[0]
        p_tag.text = slide_data["tag"]
        p_tag.font.size = Pt(12)
        p_tag.font.bold = True
        p_tag.font.color.rgb = AZURE

        # Title
        p_title = tf.add_paragraph()
        p_title.text = slide_data["title"]
        p_title.font.size = Pt(28)
        p_title.font.bold = True
        p_title.font.color.rgb = NAVY

        # Subtitle
        p_sub = tf.add_paragraph()
        p_sub.text = slide_data["subtitle"]
        p_sub.font.size = Pt(14)
        p_sub.font.color.rgb = GRAY

        # Content Box
        content_box = slide.shapes.add_textbox(Inches(1.0), Inches(2.8), Inches(11.3), Inches(4.0))
        c_tf = content_box.text_frame
        c_tf.word_wrap = True

        for i, bullet in enumerate(slide_data["bullets"]):
            p = c_tf.paragraphs[0] if i == 0 else c_tf.add_paragraph()
            p.text = "•  " + bullet
            p.font.size = Pt(16)
            p.font.color.rgb = NAVY
            p.space_after = Pt(14)

    pptx_path = "SovereignGate_Pitch.pptx"
    prs.save(pptx_path)
    print(f"[+] PPTX generated successfully: {pptx_path}")


# -------------------------------------------------------------
# 2. BUILD PDF PRESENTATION (Landscape Slides)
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
        'TagStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        textColor=colors.HexColor('#0078D4'),
        spaceAfter=4
    )
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=22,
        textColor=colors.HexColor('#0F172A'),
        spaceAfter=4
    )
    sub_style = ParagraphStyle(
        'SubStyle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=12,
        textColor=colors.HexColor('#64748B'),
        spaceAfter=14
    )
    bullet_style = ParagraphStyle(
        'BulletStyle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=11,
        leading=16,
        textColor=colors.HexColor('#1E293B'),
        spaceAfter=8
    )

    slides_data = [
        ("MICROSOFT AGENTATHON 2026", "SovereignGate", "A privacy-first Azure AI Foundry MVP for contract analysis", [
            "Three logical components protect the data path: deterministic redaction, policy-guided routing, and verified restoration.",
            "Presidio + custom recognizers: 0 / 144 planted values leaked in the local synthetic run.",
            "Compared with the regex baseline: 73 / 144 values leaked (50.69%) across the same 36 contracts.",
            "An MVP foundation for privacy-aware contract workflows and Azure deployment."
        ]),
        ("THE PROBLEM", "A Governed Path to Contract AI", "Productivity, privacy, and residency in contract workflows", [
            "Contract teams need useful AI assistance while protecting party identities, personal data, and commercial terms.",
            "Residency decisions combine data jurisdiction, Azure deployment region, processing terms, and organizational policy.",
            "Policy-guided routing creates a productive alternative to broad access restrictions.",
            "SovereignGate brings deterministic privacy controls and grounded analysis into the workflow."
        ]),
        ("THE DESIGN", "Three Components, a Clear Data Path", "The MVP separates responsibilities in one Python application", [
            "Sentinel alone receives raw text; Presidio and custom recognizers redact sensitive spans and retain originals in a request-scoped vault.",
            "Dispatcher receives sanitized text and uses fixed legal-reference queries plus organization policy to select a Foundry deployment.",
            "Reconstructor verifies placeholders before restoration and offers human review for unresolved cases.",
            "The LLM adds value through classification and grounded analysis after deterministic redaction."
        ]),
        ("CONTROL PLANE", "Policy, Safety & Observability", "Designed for the Azure deployment", [
            "Azure AI Search brings UK GDPR, DPA 2018, EU SCC references, and organization routing policy into the residency decision.",
            "The routing table aligns each jurisdiction tier with a Foundry deployment and policy-approved region.",
            "Azure AI Content Safety Prompt Shields inspect sanitized prompts after redaction.",
            "OpenTelemetry traces redaction, policy lookup, route, tools, latency, tokens, and errors; the UI presents route, usage, latency, and estimated cost."
        ]),
        ("EVALUATION", "Measured Synthetic Leakage Results", "36 contracts · 144 planted values · deterministic exact-match check", [
            "Corpus: 12 clean, 12 messy, and 12 adversarial-style synthetic contracts.",
            "Regex baseline: 73 / 144 planted values leaked (50.69%); 0 / 71 values actually held in its vault leaked.",
            "Presidio + custom recognizers: 0 / 144 planted values leaked (0.00%); 0 / 144 vault values leaked.",
            "GitHub Actions runs tests and evaluation on pushes and pull requests; this reproducible result establishes a baseline for broader validation."
        ]),
        ("MVP PROGRESS", "Continuous Improvement", "Evaluation and deployment extend in focused increments", [
            "Evaluation iterations refined Presidio span boundaries, organization-entity filtering, and realistic synthetic test inputs.",
            "Foundry evaluators cover groundedness, relevance, task adherence, and safety for model-quality assessment.",
            "The local benchmark establishes a repeatable baseline; Azure deployment connects Search, inference, Prompt Shields, and Application Insights.",
            "The Streamlit MVP presents the workflow; Azure deployment adds live inference and operational traces."
        ]),
        ("AZURE DEPLOYMENT PATH", "Build from the MVP", "Operational ownership extends the privacy boundary", [
            "Provision Search, Foundry, Content Safety, and Application Insights; validate routing and end-to-end traces.",
            "Align the demo allowlist and legal-reference corpus with organization policy and reviewed regional requirements.",
            "Extend application boundaries with Azure identities, secret management, retention, and audit services.",
            "Broaden evaluation with approved representative contracts and publish hosted Foundry evaluator results."
        ])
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
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F8FAFC')),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#E2E8F0')),
            ('ROUNDEDCORNERS', [8, 8, 8, 8]),
            ('TOPPADDING', (0, 0), (-1, -1), 14),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 14),
            ('LEFTPADDING', (0, 0), (-1, -1), 24),
            ('RIGHTPADDING', (0, 0), (-1, -1), 24),
        ]))

        elements.append(table)
        if i < len(slides_data) - 1:
            from reportlab.platypus import PageBreak
            elements.append(PageBreak())

    doc.build(elements)
    print(f"[+] PDF generated successfully: {pdf_path}")


if __name__ == "__main__":
    create_pptx()
    create_pdf()
