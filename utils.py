import io
import re
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle, PageBreak, HRFlowable
)
from reportlab.lib.units import mm
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER, TA_JUSTIFY


def clean(text: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"<b>(.*?)</b>", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def generate_pdf(report: dict, startup_name: str) -> bytes:

    buf = io.BytesIO()
    W, H = A4
    LM, RM = 22*mm, 22*mm
    PW = W - LM - RM   # ~166mm — full usable width

    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=LM, rightMargin=RM,
        topMargin=20*mm, bottomMargin=20*mm,
        title=f"VentureScope — {startup_name}",
        author="VentureScope AI"
    )

    # ── COLOURS ──
    C_INK      = HexColor("#1A1A1A")
    C_BLUE     = HexColor("#2D5BE3")
    C_MUTED    = HexColor("#555555")
    C_LIGHT    = HexColor("#999999")
    C_BORDER   = HexColor("#E0E0DA")
    C_BG_LIGHT = HexColor("#F7F7F5")
    C_BG_BLUE  = HexColor("#F0F4FF")
    C_BG_AMBER = HexColor("#FFFBF0")
    C_BG_GREEN = HexColor("#F4FBF6")
    C_AMBER    = HexColor("#B45309")
    C_GREEN    = HexColor("#166534")
    C_WHITE    = HexColor("#FFFFFF")

    # ── STYLES ──
    def s(name, **kw):
        return ParagraphStyle(name, **kw)

    s_wordmark   = s("wm",  fontName="Helvetica-Bold", fontSize=11, textColor=C_INK,   leading=14)
    s_cover_date = s("cd",  fontName="Helvetica",      fontSize=9,  textColor=C_LIGHT, leading=12, alignment=TA_RIGHT)
    s_cover_h    = s("ch",  fontName="Helvetica-Bold", fontSize=28, textColor=C_INK,   leading=34, spaceAfter=4)
    s_cover_sub  = s("cs",  fontName="Helvetica",      fontSize=10, textColor=C_MUTED, leading=16)
    s_cover_name = s("cn",  fontName="Helvetica-Bold", fontSize=15, textColor=C_WHITE, leading=20)
    s_toc_num    = s("tn",  fontName="Helvetica",      fontSize=9,  textColor=C_LIGHT, leading=14)
    s_toc_title  = s("tt",  fontName="Helvetica",      fontSize=9,  textColor=C_INK,   leading=14)
    s_sec_num    = s("sn",  fontName="Helvetica",      fontSize=8,  textColor=C_LIGHT, leading=12)
    s_sec_title  = s("st",  fontName="Helvetica-Bold", fontSize=10, textColor=C_INK,   leading=14, spaceAfter=2)
    s_body       = s("bd",  fontName="Helvetica",      fontSize=9,  textColor=C_MUTED, leading=16, spaceAfter=5, alignment=TA_JUSTIFY)
    s_about      = s("ab",  fontName="Helvetica",      fontSize=9,  textColor=C_MUTED, leading=15)
    s_risk_label = s("rl",  fontName="Helvetica-Bold", fontSize=8,  textColor=C_AMBER, leading=11)
    s_risk_title = s("rt",  fontName="Helvetica-Bold", fontSize=9,  textColor=C_AMBER, leading=13, spaceAfter=3)
    s_risk_body  = s("rb",  fontName="Helvetica",      fontSize=9,  textColor=C_MUTED, leading=15)
    s_verdict    = s("vd",  fontName="Helvetica",      fontSize=9,  textColor=C_INK,   leading=16, spaceAfter=5, alignment=TA_JUSTIFY)
    s_footer     = s("ft",  fontName="Helvetica",      fontSize=7,  textColor=C_LIGHT, leading=10, alignment=TA_CENTER)
    s_pg_l       = s("pgl", fontName="Helvetica",      fontSize=7.5,textColor=C_LIGHT, leading=10)
    s_pg_r       = s("pgr", fontName="Helvetica",      fontSize=7.5,textColor=C_LIGHT, leading=10, alignment=TA_RIGHT)

    story = []
    date_str = datetime.now().strftime("%d %B %Y")

    # ══════════════════════════════
    # COVER PAGE
    # ══════════════════════════════
    wm_row = Table([
        [Paragraph("VentureScope", s_wordmark),
         Paragraph(date_str, s_cover_date)]
    ], colWidths=[PW*0.5, PW*0.5])
    wm_row.setStyle(TableStyle([
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
        ("TOPPADDING",    (0,0),(-1,-1), 0),
        ("BOTTOMPADDING", (0,0),(-1,-1), 0),
    ]))
    story.append(wm_row)
    story.append(HRFlowable(width=PW, thickness=0.5, color=C_BORDER, spaceAfter=12))
    story.append(Spacer(1, 16*mm))

    story.append(Paragraph("Startup Intelligence Report", s_cover_h))
    story.append(Spacer(1, 2*mm))
    story.append(Paragraph("Prepared by VentureScope AI Research Engine", s_cover_sub))
    story.append(Spacer(1, 10*mm))
    story.append(HRFlowable(width=PW, thickness=2, color=C_BLUE, spaceAfter=8))
    story.append(Spacer(1, 6*mm))

    subject = Table(
        [[Paragraph(startup_name.title(), s_cover_name)]],
        colWidths=[PW]
    )
    subject.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,-1), C_BLUE),
        ("TOPPADDING",    (0,0),(-1,-1), 14),
        ("BOTTOMPADDING", (0,0),(-1,-1), 14),
        ("LEFTPADDING",   (0,0),(-1,-1), 16),
        ("RIGHTPADDING",  (0,0),(-1,-1), 16),
    ]))
    story.append(subject)
    story.append(Spacer(1, 10*mm))

    about = Table(
        [[Paragraph(
            f"This report was prepared by the VentureScope AI Research Engine using four "
            f"specialised agents conducting live web research. It covers recent news, competitive "
            f"dynamics, market trends, risk factors, and a strategic verdict for "
            f"{startup_name.title()}. Generated on {date_str}.",
            s_about
        )]],
        colWidths=[PW]
    )
    about.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,-1), C_BG_LIGHT),
        ("TOPPADDING",    (0,0),(-1,-1), 12),
        ("BOTTOMPADDING", (0,0),(-1,-1), 12),
        ("LEFTPADDING",   (0,0),(-1,-1), 14),
        ("RIGHTPADDING",  (0,0),(-1,-1), 14),
        ("LINEBEFORE",    (0,0),(0,-1),  2, C_BLUE),
    ]))
    story.append(about)
    story.append(Spacer(1, 10*mm))

    toc_items = [
        ("01", "News & Recent Developments"),
        ("02", "Competitive Landscape"),
        ("03", "Market & Trends"),
        ("04", "Risk Analysis"),
        ("05", "Strategic Verdict"),
    ]
    toc_rows = [[Paragraph(n, s_toc_num), Paragraph(t, s_toc_title)]
                for n, t in toc_items]
    toc = Table(toc_rows, colWidths=[12*mm, PW - 12*mm])
    toc.setStyle(TableStyle([
        ("TOPPADDING",    (0,0),(-1,-1), 7),
        ("BOTTOMPADDING", (0,0),(-1,-1), 7),
        ("LEFTPADDING",   (0,0),(-1,-1), 0),
        ("RIGHTPADDING",  (0,0),(-1,-1), 0),
        ("LINEBELOW",     (0,0),(-1,-2), 0.5, C_BORDER),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
    ]))
    story.append(toc)
    story.append(Spacer(1, 14*mm))
    story.append(HRFlowable(width=PW, thickness=0.5, color=C_BORDER, spaceAfter=6))
    story.append(Paragraph(
        "VentureScope AI · For informational purposes only · Not financial advice",
        s_footer
    ))
    story.append(PageBreak())

    # ══════════════════════════════
    # CONTENT SECTIONS
    # ══════════════════════════════
    SECTIONS = [
        ("01", "News & Recent Developments", "news",        "body",    C_BLUE,  C_BG_LIGHT),
        ("02", "Competitive Landscape",      "competitors", "body",    C_BLUE,  C_BG_LIGHT),
        ("03", "Market & Trends",            "trends",      "body",    C_BLUE,  C_BG_LIGHT),
        ("04", "Risk Analysis",              "risks",       "risk",    C_AMBER, C_BG_AMBER),
        ("05", "Strategic Verdict",          "verdict",     "verdict", C_GREEN, C_BG_GREEN),
    ]

    for idx, (num, title, key, style, accent, bg) in enumerate(SECTIONS):
        raw = clean(report.get(key, "No data available."))

        # Page header
        pg_hdr = Table([[
            Paragraph("VentureScope AI", s_pg_l),
            Paragraph(f"{num} — {title}", s_pg_r)
        ]], colWidths=[PW * 0.5, PW * 0.5])
        pg_hdr.setStyle(TableStyle([
            ("TOPPADDING",    (0,0),(-1,-1), 0),
            ("BOTTOMPADDING", (0,0),(-1,-1), 0),
            ("LEFTPADDING",   (0,0),(-1,-1), 0),
            ("RIGHTPADDING",  (0,0),(-1,-1), 0),
        ]))
        story.append(pg_hdr)
        story.append(HRFlowable(width=PW, thickness=0.5, color=C_BORDER, spaceAfter=10))
        story.append(Spacer(1, 3*mm))

        # Section heading
        story.append(Paragraph(f"Section {num}", s_sec_num))
        story.append(Paragraph(title.upper(), s_sec_title))
        story.append(HRFlowable(width=PW, thickness=1.5, color=accent, spaceAfter=8))
        story.append(Spacer(1, 2*mm))

        # ── BODY ──
        if style == "body":
            paras = [p.strip() for p in raw.split("\n") if p.strip()]
            for para in paras:
                story.append(Paragraph(para, s_body))
                story.append(HRFlowable(width=PW, thickness=0.3,
                    color=C_BORDER, spaceAfter=4))

        # ── RISK ──
        elif style == "risk":
            paras = [p.strip() for p in raw.split("\n") if p.strip()]
            for para in paras:
                m = re.match(r"^(\d+)\.\s*(.*)", para, re.DOTALL)
                if m:
                    risk_num  = m.group(1)
                    body_text = m.group(2).strip()

                    # Split title from description at first colon
                    if ":" in body_text:
                        risk_title, risk_desc = body_text.split(":", 1)
                        risk_title = risk_title.strip()
                        risk_desc  = risk_desc.strip()
                    else:
                        risk_title = ""
                        risk_desc  = body_text

                    # Build content cell — single column, full width minus label
                    LABEL_W   = 14*mm
                    CONTENT_W = PW - LABEL_W - 4*mm  # safe inner width

                    content_rows = []
                    if risk_title:
                        content_rows.append(Paragraph(risk_title, s_risk_title))
                    content_rows.append(Paragraph(risk_desc, s_risk_body))

                    # Single-column inner table for content
                    inner = Table(
                        [[row] for row in content_rows],
                        colWidths=[CONTENT_W]
                    )
                    inner.setStyle(TableStyle([
                        ("TOPPADDING",    (0,0),(-1,-1), 1),
                        ("BOTTOMPADDING", (0,0),(-1,-1), 2),
                        ("LEFTPADDING",   (0,0),(-1,-1), 0),
                        ("RIGHTPADDING",  (0,0),(-1,-1), 0),
                    ]))

                    # Outer 2-col: label | content
                    risk_card = Table(
                        [[Paragraph(f"Risk\n{risk_num}", s_risk_label), inner]],
                        colWidths=[LABEL_W, CONTENT_W]
                    )
                    risk_card.setStyle(TableStyle([
                        ("BACKGROUND",    (0,0),(-1,-1), C_BG_AMBER),
                        ("TOPPADDING",    (0,0),(-1,-1), 10),
                        ("BOTTOMPADDING", (0,0),(-1,-1), 10),
                        ("LEFTPADDING",   (0,0),(-1,-1), 10),
                        ("RIGHTPADDING",  (0,0),(-1,-1), 10),
                        ("VALIGN",        (0,0),(-1,-1), "TOP"),
                        ("LINEBELOW",     (0,0),(-1,-1), 0.5, C_BORDER),
                    ]))
                    story.append(risk_card)
                    story.append(Spacer(1, 2*mm))
                else:
                    # Plain paragraph (intro text like "Here are the top 5 risks...")
                    story.append(Paragraph(para, s_body))
                    story.append(Spacer(1, 2*mm))

        # ── VERDICT ──
        elif style == "verdict":
            paras = [p.strip() for p in raw.split("\n") if p.strip()]
            for para in paras:
                card = Table(
                    [[Paragraph(para, s_verdict)]],
                    colWidths=[PW]
                )
                card.setStyle(TableStyle([
                    ("BACKGROUND",    (0,0),(-1,-1), C_BG_GREEN),
                    ("TOPPADDING",    (0,0),(-1,-1), 10),
                    ("BOTTOMPADDING", (0,0),(-1,-1), 10),
                    ("LEFTPADDING",   (0,0),(-1,-1), 14),
                    ("RIGHTPADDING",  (0,0),(-1,-1), 14),
                    ("LINEBEFORE",    (0,0),(0,-1),  2, C_GREEN),
                    ("LINEBELOW",     (0,0),(-1,-1), 0.5, C_BORDER),
                ]))
                story.append(card)
                story.append(Spacer(1, 2*mm))

        # Section footer
        story.append(Spacer(1, 8*mm))
        story.append(HRFlowable(width=PW, thickness=0.5, color=C_BORDER, spaceAfter=5))
        story.append(Paragraph(
            f"VentureScope AI · {startup_name.title()} · {date_str} · Page {idx + 2}",
            s_footer
        ))

        if idx < len(SECTIONS) - 1:
            story.append(PageBreak())

    doc.build(story)
    buf.seek(0)
    return buf.read()
