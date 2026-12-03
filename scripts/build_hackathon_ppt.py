"""Generate a clean, attractive 16:9 hackathon presentation for SchemeSetu."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

# SchemeSetu Civic Color Palette
C_PRIMARY = RGBColor(0x17, 0x6B, 0x45)      # Deep natural green
C_DARK_GREEN = RGBColor(0x10, 0x4D, 0x32)   # Forest green
C_SECONDARY = RGBColor(0xE8, 0xF3, 0xEC)    # Soft green tint
C_BG = RGBColor(0xF8, 0xFA, 0xF8)           # Off-white background
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_TEXT = RGBColor(0x25, 0x33, 0x2B)         # Dark charcoal
C_MUTED = RGBColor(0x5A, 0x6B, 0x61)        # Muted slate
C_BORDER = RGBColor(0xCE, 0xDF, 0xD4)

# Status Accents
C_ELIGIBLE_BG = RGBColor(0xE6, 0xF4, 0xEC)
C_ELIGIBLE_FG = RGBColor(0x13, 0x5E, 0x3C)
C_POTENTIAL_BG = RGBColor(0xFE, 0xF6, 0xE6)
C_POTENTIAL_FG = RGBColor(0x8A, 0x53, 0x00)
C_INSUFF_BG = RGBColor(0xEE, 0xF3, 0xF8)
C_INSUFF_FG = RGBColor(0x2B, 0x4C, 0x6F)
C_INELIG_BG = RGBColor(0xFB, 0xEC, 0xEC)
C_INELIG_FG = RGBColor(0x99, 0x2B, 0x2B)

FONT_MAIN = "Segoe UI"


def set_slide_bg(slide, color=C_BG):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, kicker, title, slide_num):
    # Top slim green accent bar
    bar = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.1)
    )
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_PRIMARY
    bar.line.fill.background()

    # Kicker pill
    pill = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(0.32), Inches(2.6), Inches(0.34)
    )
    pill.fill.solid()
    pill.fill.fore_color.rgb = C_SECONDARY
    pill.line.color.rgb = C_BORDER
    tf_p = pill.text_frame
    tf_p.word_wrap = False
    tf_p.margin_left = Inches(0.1)
    tf_p.margin_right = Inches(0.1)
    tf_p.margin_top = Inches(0.02)
    tf_p.margin_bottom = Inches(0.02)
    p = tf_p.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = kicker.upper()
    r.font.name = FONT_MAIN
    r.font.size = Pt(10)
    r.font.bold = True
    r.font.color.rgb = C_PRIMARY

    # Slide title
    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.72), Inches(11.4), Inches(0.65))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_top = 0
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = FONT_MAIN
    r.font.size = Pt(26)
    r.font.bold = True
    r.font.color.rgb = C_TEXT

    # Subtle divider line
    div = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.65), Inches(1.42), Inches(12.03), Inches(0.02)
    )
    div.fill.solid()
    div.fill.fore_color.rgb = C_BORDER
    div.line.fill.background()

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.65), Inches(7.05), Inches(9.5), Inches(0.3))
    tf_f = ft.text_frame
    p_f = tf_f.paragraphs[0]
    r_f = p_f.add_run()
    r_f.text = "SchemeSetu  |  Central & Karnataka Government Scheme Discovery Platform"
    r_f.font.name = FONT_MAIN
    r_f.font.size = Pt(10)
    r_f.font.color.rgb = C_MUTED

    num_tb = slide.shapes.add_textbox(Inches(11.8), Inches(7.05), Inches(0.88), Inches(0.3))
    tf_n = num_tb.text_frame
    p_n = tf_n.paragraphs[0]
    p_n.alignment = PP_ALIGN.RIGHT
    r_n = p_n.add_run()
    r_n.text = f"{slide_num} / 9"
    r_n.font.name = FONT_MAIN
    r_n.font.size = Pt(10)
    r_n.font.bold = True
    r_n.font.color.rgb = C_PRIMARY


def add_card(
    slide,
    left,
    top,
    width,
    height,
    title=None,
    body_lines=None,
    *,
    fill_color=C_WHITE,
    border_color=C_BORDER,
    title_color=C_PRIMARY,
    title_size=15,
    body_size=12.5,
    accent_top=False,
):
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = fill_color
    card.line.color.rgb = border_color
    card.line.width = Pt(1.2)

    if accent_top:
        accent = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Inches(left + 0.14), Inches(top), Inches(width - 0.28), Inches(0.07)
        )
        accent.fill.solid()
        accent.fill.fore_color.rgb = C_PRIMARY
        accent.line.fill.background()

    tf = card.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = Inches(0.22)
    tf.margin_right = Inches(0.22)
    tf.margin_top = Inches(0.2)
    tf.margin_bottom = Inches(0.16)

    first = True
    if title:
        p = tf.paragraphs[0]
        first = False
        p.space_after = Pt(6)
        r = p.add_run()
        r.text = title
        r.font.name = FONT_MAIN
        r.font.size = Pt(title_size)
        r.font.bold = True
        r.font.color.rgb = title_color

    for line in body_lines or []:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(4)
        p.line_spacing = 1.18
        r = p.add_run()
        r.text = line
        r.font.name = FONT_MAIN
        r.font.size = Pt(body_size)
        r.font.color.rgb = C_TEXT

    return card


def build_presentation(out_path: Path):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: TITLE SLIDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s1, C_DARK_GREEN)

    # Subtle decorative right panel
    panel = s1.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.6), Inches(1.1), Inches(4.05), Inches(5.3)
    )
    panel.adjustments[0] = 0.05
    panel.fill.solid()
    panel.fill.fore_color.rgb = C_WHITE
    panel.line.fill.background()

    tf_rp = panel.text_frame
    tf_rp.word_wrap = True
    tf_rp.margin_left = Inches(0.32)
    tf_rp.margin_right = Inches(0.32)
    tf_rp.margin_top = Inches(0.35)

    p0 = tf_rp.paragraphs[0]
    p0.space_after = Pt(12)
    r0 = p0.add_run()
    r0.text = "HACKATHON MVP SNAPSHOT"
    r0.font.name = FONT_MAIN
    r0.font.size = Pt(11)
    r0.font.bold = True
    r0.font.color.rgb = C_PRIMARY

    highlights = [
        ("14 Verified Schemes", "Central & Karnataka Govt schemes with official portal links"),
        ("Rule-Based Engine", "4 transparent statuses; missing data is never treated as a match"),
        ("Supabase Auth + RLS", "Register with citizen details, login anytime, family profiles"),
        ("Bilingual EN / ಕನ್ನಡ", "Full English & Kannada support + document checklists"),
    ]
    for h_title, h_desc in highlights:
        p = tf_rp.add_paragraph()
        p.space_after = Pt(2)
        rt = p.add_run()
        rt.text = f"• {h_title}"
        rt.font.name = FONT_MAIN
        rt.font.size = Pt(14)
        rt.font.bold = True
        rt.font.color.rgb = C_TEXT

        p2 = tf_rp.add_paragraph()
        p2.space_after = Pt(12)
        rd = p2.add_run()
        rd.text = f"  {h_desc}"
        rd.font.name = FONT_MAIN
        rd.font.size = Pt(11)
        rd.font.color.rgb = C_MUTED

    # Left Hero Content
    badge = s1.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.75), Inches(1.25), Inches(3.7), Inches(0.42)
    )
    badge.fill.solid()
    badge.fill.fore_color.rgb = C_PRIMARY
    badge.line.color.rgb = RGBColor(0x4F, 0xA8, 0x7A)
    tf_b = badge.text_frame
    pb = tf_b.paragraphs[0]
    pb.alignment = PP_ALIGN.CENTER
    rb = pb.add_run()
    rb.text = "CIVIC TECH  •  CITIZEN WELFARE PLATFORM"
    rb.font.name = FONT_MAIN
    rb.font.size = Pt(10.5)
    rb.font.bold = True
    rb.font.color.rgb = C_WHITE

    title_box = s1.shapes.add_textbox(Inches(0.75), Inches(1.9), Inches(7.4), Inches(1.8))
    tf_t = title_box.text_frame
    tf_t.word_wrap = True
    pt = tf_t.paragraphs[0]
    rt = pt.add_run()
    rt.text = "SchemeSetu"
    rt.font.name = FONT_MAIN
    rt.font.size = Pt(54)
    rt.font.bold = True
    rt.font.color.rgb = C_WHITE

    pt2 = tf_t.add_paragraph()
    rt2 = pt2.add_run()
    rt2.text = "Personalised Central & Karnataka Government Scheme Discovery"
    rt2.font.name = FONT_MAIN
    rt2.font.size = Pt(22)
    rt2.font.color.rgb = C_SECONDARY

    sub_box = s1.shapes.add_textbox(Inches(0.75), Inches(4.05), Inches(7.3), Inches(1.2))
    tf_s = sub_box.text_frame
    tf_s.word_wrap = True
    ps = tf_s.paragraphs[0]
    ps.line_spacing = 1.3
    rs = ps.add_run()
    rs.text = (
        "Helping Farmers, Students, Senior Citizens, and Families discover eligible "
        "welfare schemes, verify conditions transparently, track required documents, "
        "and apply on official portals."
    )
    rs.font.name = FONT_MAIN
    rs.font.size = Pt(15)
    rs.font.color.rgb = RGBColor(0xD5, 0xE8, 0xDC)

    # Bottom Tagline Pills
    pills = ["Python Flask", "Supabase Auth & Postgres", "Rule-Based Engine", "HTML5 / CSS3 / JS"]
    for idx, label in enumerate(pills):
        pl = s1.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE,
            Inches(0.75 + idx * 1.92),
            Inches(5.75),
            Inches(1.8),
            Inches(0.42),
        )
        pl.fill.solid()
        pl.fill.fore_color.rgb = RGBColor(0x1D, 0x62, 0x42)
        pl.line.color.rgb = RGBColor(0x52, 0x9C, 0x76)
        tf_pl = pl.text_frame
        p_pl = tf_pl.paragraphs[0]
        p_pl.alignment = PP_ALIGN.CENTER
        r_pl = p_pl.add_run()
        r_pl.text = label
        r_pl.font.name = FONT_MAIN
        r_pl.font.size = Pt(10.5)
        r_pl.font.bold = True
        r_pl.font.color.rgb = C_WHITE

    # =========================================================================
    # SLIDE 2: PROBLEM STATEMENT & TARGET CITIZENS
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s2)
    add_header(s2, "Problem Statement", "Why Citizens Miss Government Welfare Benefits", 2)

    problems = [
        (
            "1. Fragmented Portals & Rules",
            [
                "• Schemes are spread across PM-KISAN, PMFBY, NSP, Karnataka SSP, Seva Sindhu, FRUITS, and NSAP.",
                "• Citizens must manually read lengthy circulars just to know where to apply.",
            ],
        ),
        (
            "2. Confusing Eligibility Criteria",
            [
                "• Income caps, age cutoffs, landholding rules, and exclusions (taxpayer/pension) vary per scheme.",
                "• Generic websites don't explain which exact condition matched or failed.",
            ],
        ),
        (
            "3. Unprepared Visits & Rejections",
            [
                "• Applicants reach CSC / Grama One centers missing key certificates (RTC, RD number, UDID).",
                "• Families need separate checks for farmers, students, and elderly parents.",
            ],
        ),
    ]
    for i, (ptitle, pbody) in enumerate(problems):
        add_card(
            s2,
            0.65 + i * 4.1,
            1.7,
            3.85,
            2.65,
            title=ptitle,
            body_lines=pbody,
            accent_top=True,
            title_size=15,
            body_size=12.5,
        )

    # Bottom Target Audience Strip
    add_card(
        s2,
        0.65,
        4.65,
        12.03,
        2.1,
        title="Who SchemeSetu Serves (Target Beneficiaries)",
        body_lines=[
            "• Farmers: Income support, crop insurance, credit cards, millet incentives, farm-pond irrigation subsidies.",
            "• Students: Post-matric scholarships, hostel food/lodging assistance (Vidyasiri), and graduate allowance (Yuva Nidhi).",
            "• Senior Citizens: BPL old-age pensions, Karnataka Sandhya Suraksha (65+), and 70+ Ayushman Vay Vandana health cover.",
            "• General Citizens & Families: Women head-of-household grants (Gruha Lakshmi) and severe disability pensions (IGNDPS).",
        ],
        fill_color=C_SECONDARY,
        title_size=15,
        body_size=12.5,
    )

    # =========================================================================
    # SLIDE 3: CORE MVP FEATURES WITH DESCRIPTIONS
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s3)
    add_header(s3, "Core MVP", "Important MVP Features & How Each Helps Citizens", 3)

    mvp_cards = [
        (
            "1. Citizen Login & 3-Step Registration",
            [
                "• New users register once with email, password, and full citizen profile (age, income, Karnataka district, category).",
                "• Existing users sign in directly via Supabase Auth; profiles & saved items load immediately from Postgres.",
            ],
        ),
        (
            "2. Deterministic Rule-Based Engine",
            [
                "• Evaluates mandatory & optional rules against verified JSON/Postgres scheme records.",
                "• Outputs transparent match score (%) and 4 clear statuses—never invents criteria or fakes eligibility.",
            ],
        ),
        (
            "3. Family Benefit Discovery",
            [
                "• One logged-in account can create & switch between separate family member profiles (Self, Mother, Student Child).",
                "• Keeps each member's eligibility results and document checklists completely isolated.",
            ],
        ),
        (
            "4. Document Checklist & Bilingual UI",
            [
                "• Tracks Available vs Needed documents per scheme & family member with readiness % (zero sensitive file uploads).",
                "• Instant English / Kannada (ಕನ್ನಡ) toggle + direct links to official Central & Karnataka portals.",
            ],
        ),
    ]
    coords = [(0.65, 1.7), (6.8, 1.7), (0.65, 4.35), (6.8, 4.35)]
    for (x, y), (mtitle, mbody) in zip(coords, mvp_cards):
        add_card(
            s3,
            x,
            y,
            5.88,
            2.4,
            title=mtitle,
            body_lines=mbody,
            accent_top=True,
            title_size=15.5,
            body_size=12.5,
        )

    # =========================================================================
    # SLIDE 4: TECH STACK & DEVELOPER TOOLS
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s4)
    add_header(s4, "Technology & Tools", "Tech Stack & Engineering Tools Used", 4)

    stack_cols = [
        (
            "Frontend",
            [
                "• HTML5 & Jinja2 Templates",
                "• CSS3 (Responsive Civic UI, #176B45 Green Palette)",
                "• Vanilla JavaScript (Fetch API, Multi-step Wizards)",
                "• Bilingual i18n.js (English & Kannada)",
            ],
        ),
        (
            "Backend",
            [
                "• Python 3.13 & Flask 3.0.0",
                "• Modular Blueprints & REST APIs",
                "• Rule Engine (scheme_engine.py)",
                "• Input Normalization & Validators",
            ],
        ),
        (
            "Database & Auth",
            [
                "• Supabase PostgreSQL 17",
                "• Supabase Auth (Email/Password + JWT)",
                "• Row-Level Security (RLS) + Explicit Grants",
                "• Local JSON Fallback (schemes.json)",
            ],
        ),
        (
            "Tools & Quality",
            [
                "• supabase-py 2.34.1 & python-dotenv",
                "• pytest (9 automated unit & API tests)",
                "• Official Portal Verification (web search)",
                "• Git-ready SQL Migrations & Seed Scripts",
            ],
        ),
    ]
    for i, (stitle, sbody) in enumerate(stack_cols):
        add_card(
            s4,
            0.65 + i * 3.07,
            1.7,
            2.87,
            3.55,
            title=stitle,
            body_lines=sbody,
            accent_top=True,
            title_size=15,
            body_size=12,
        )

    add_card(
        s4,
        0.65,
        5.5,
        12.03,
        1.25,
        title="Why This Stack Works for a Civic Hackathon",
        body_lines=[
            "• Lightweight, zero-build-overhead web stack (no bloated JS frameworks) with rapid server rendering and clean REST endpoints.",
            "• Production-grade cloud security via Supabase Auth + Postgres RLS while remaining resilient offline with local JSON fallback.",
        ],
        fill_color=C_SECONDARY,
        title_size=14,
        body_size=12,
    )

    # =========================================================================
    # SLIDE 5: SYSTEM ARCHITECTURE & SUPABASE RLS DESIGN
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s5)
    add_header(s5, "Architecture & Security", "System Architecture & Supabase Data Model", 5)

    # 3 Architecture Columns with Arrows
    add_card(
        s5,
        0.65,
        1.75,
        3.4,
        2.6,
        title="1. Client Browser",
        body_lines=[
            "• Auth Gateway (/login, /register)",
            "• Family Profile Wizard",
            "• Filterable Recommendations",
            "• Document Checklist & EN/KN UI",
        ],
        accent_top=True,
        body_size=12,
    )
    add_card(
        s5,
        4.75,
        1.75,
        3.8,
        2.6,
        title="2. Flask Server & Engine",
        body_lines=[
            "• Session cookie (HttpOnly, Lax)",
            "• Validates & normalizes profile",
            "• Runs deterministic matching",
            "• Passes user JWT to Supabase",
        ],
        accent_top=True,
        body_size=12,
    )
    add_card(
        s5,
        9.25,
        1.75,
        3.43,
        2.6,
        title="3. Supabase Cloud (RLS)",
        body_lines=[
            "• Supabase Auth (JWT issuance)",
            "• public.schemes (14 verified)",
            "• citizen_family_profiles",
            "• saved_schemes & checklists",
        ],
        accent_top=True,
        body_size=12,
    )

    for ax in (4.15, 8.65):
        arr = s5.shapes.add_shape(
            MSO_SHAPE.RIGHT_ARROW, Inches(ax), Inches(2.85), Inches(0.5), Inches(0.35)
        )
        arr.fill.solid()
        arr.fill.fore_color.rgb = C_PRIMARY
        arr.line.fill.background()

    # Security Highlights Bottom Box
    add_card(
        s5,
        0.65,
        4.65,
        12.03,
        2.1,
        title="Database Security & Privacy Architecture",
        body_lines=[
            "• Zero Secret Exposure: Backend uses the Supabase Publishable Key + per-user JWT (postgrest.auth(token)); no service_role key required.",
            "• Row-Level Security (RLS): Every user table enforces (select auth.uid()) = user_id on SELECT, INSERT, UPDATE, and DELETE.",
            "• Explicit Least-Privilege Grants: Anon role can only SELECT public.schemes; authenticated users can only modify their own rows.",
            "• Privacy by Design: Citizens never upload Aadhaar cards, land records, or income certificates—only track readiness status.",
        ],
        fill_color=C_SECONDARY,
        title_size=14.5,
        body_size=12,
    )

    # =========================================================================
    # SLIDE 6: ELIGIBILITY MATCHING ENGINE (CORE INNOVATION)
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s6)
    add_header(s6, "Core Innovation", "Transparent Rule-Based Eligibility Engine", 6)

    add_card(
        s6,
        0.65,
        1.7,
        5.55,
        5.05,
        title="How Matching & Scoring Work",
        body_lines=[
            "• Condition Structure: Every scheme defines weighted rules (Mandatory = 2.0, Optional = 1.0) with operators (eq, in, gte, lte, bool_true/false).",
            "",
            "• 3 Per-Condition Outcomes:",
            "   ✓ Satisfied — user attribute meets requirement",
            "   ✗ Failed — user attribute violates requirement",
            "   ? Unknown — missing field (kept strictly as None)",
            "",
            "• Match Score Formula:",
            "   Score = round((Earned Weight / Total Weight) × 100)",
            "",
            "• Anti-Hallucination Guardrail:",
            "   Missing data earns 0 points and is NEVER counted as eligible.",
        ],
        accent_top=True,
        title_size=15.5,
        body_size=12.5,
    )

    statuses = [
        (
            "1. Likely Eligible",
            "All known mandatory conditions are satisfied (0 failed, 0 unknown mandatory checks).",
            C_ELIGIBLE_BG,
            C_ELIGIBLE_FG,
        ),
        (
            "2. Potential Match",
            "Core criteria match, but confirmation rules (e.g., non-taxpayer, BPL list) need user confirmation.",
            C_POTENTIAL_BG,
            C_POTENTIAL_FG,
        ),
        (
            "3. Insufficient Information",
            "Important core profile details (age, income, land ownership) are missing from the profile.",
            C_INSUFF_BG,
            C_INSUFF_FG,
        ),
        (
            "4. Not Eligible",
            "One or more mandatory conditions failed (e.g., outside Karnataka or age below threshold).",
            C_INELIG_BG,
            C_INELIG_FG,
        ),
    ]
    for i, (st_title, st_desc, bg_c, fg_c) in enumerate(statuses):
        add_card(
            s6,
            6.5,
            1.7 + i * 1.3,
            6.18,
            1.14,
            title=st_title,
            body_lines=[st_desc],
            fill_color=bg_c,
            border_color=fg_c,
            title_color=fg_c,
            title_size=13.5,
            body_size=11.5,
        )

    # =========================================================================
    # SLIDE 7: VERIFIED CENTRAL & KARNATAKA SCHEME CATALOG
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s7)
    add_header(s7, "Verified Data", "14 Verified Central & Karnataka Schemes (Zero Fake Data)", 7)

    catalog_cols = [
        (
            "Farmers (5)",
            [
                "• PM-KISAN (Central) — ₹6,000/yr income support",
                "• PMFBY (Central) — Subsidized crop insurance",
                "• Kisan Credit Card (Central) — ~4% effective farm credit",
                "• Raitha Siri (Karnataka) — Millet grower incentive",
                "• Krishi Bhagya (Karnataka) — Farm pond & irrigation aid",
            ],
        ),
        (
            "Students (4)",
            [
                "• PM-USP CSSS (Central) — Merit-cum-means UG/PG scholarship",
                "• SSP Post-Matric (Karnataka) — SC/ST/OBC/Minority aid",
                "• Vidyasiri (Karnataka) — Food & lodging aid (non-hostellers)",
                "• Yuva Nidhi (Karnataka) — ₹1,500–₹3,000/mo graduate aid",
            ],
        ),
        (
            "Senior Citizens (3)",
            [
                "• IGNOAPS (Central) — BPL old-age pension (60+)",
                "• Sandhya Suraksha (Karnataka) — ₹1,200/mo pension (65+)",
                "• Ayushman Vay Vandana (Central) — ₹5L health cover (70+)",
            ],
        ),
        (
            "General Citizens (2)",
            [
                "• Gruha Lakshmi (Karnataka) — ₹2,000/mo for women heads",
                "• IGNDPS (Central) — BPL severe disability (80%+) pension",
                "",
                "All records include official portal links & verification dates.",
            ],
        ),
    ]
    for i, (ctitle, cbody) in enumerate(catalog_cols):
        add_card(
            s7,
            0.65 + i * 3.07,
            1.7,
            2.87,
            5.0,
            title=ctitle,
            body_lines=cbody,
            accent_top=True,
            title_size=14.5,
            body_size=11.5,
        )

    # =========================================================================
    # SLIDE 8: LIVE DEMO WALKTHROUGH
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s8)
    add_header(s8, "Live Demo Flow", "End-to-End Hackathon Demonstration Journey", 8)

    demo_steps = [
        ("Step 1", "Register / Login", "New citizen registers with full profile (stored in Supabase); existing users log in directly."),
        ("Step 2", "Family Profiles", "Switch or add family members (Farmer father, Student daughter, Senior mother) cleanly."),
        ("Step 3", "Find Schemes", "Filter matched schemes by status, Central vs Karnataka, category, or keyword."),
        ("Step 4", "Inspect Rules", "See exact satisfied vs unmet/confirmation conditions + why the scheme fits."),
        ("Step 5", "Prepare & Apply", "Check off required documents, toggle EN/ಕನ್ನಡ, and open official portal."),
    ]
    for i, (snum, stitle, sdesc) in enumerate(demo_steps):
        add_card(
            s8,
            0.65 + i * 2.44,
            1.85,
            2.26,
            3.05,
            title=f"{snum}\n{stitle}",
            body_lines=[sdesc],
            accent_top=True,
            title_size=13.5,
            body_size=11.5,
        )

    add_card(
        s8,
        0.65,
        5.2,
        12.03,
        1.5,
        title="Demo Highlight: Incomplete Profile Protection",
        body_lines=[
            "• During the live demo, switching to a profile with missing Age or Land Ownership immediately flags schemes as 'Insufficient Information' instead of falsely marking them 'Eligible'.",
            "• Every recommendation links directly to verified official portals (pmkisan.gov.in, ssp.karnataka.gov.in, sevasindhu.karnataka.gov.in, nsap.nic.in).",
        ],
        fill_color=C_SECONDARY,
        title_size=14,
        body_size=12,
    )

    # =========================================================================
    # SLIDE 9: VALIDATION, IMPACT & FUTURE ROADMAP
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s9)
    add_header(s9, "Impact & Roadmap", "Verification Results & Future Scope", 9)

    add_card(
        s9,
        0.65,
        1.75,
        5.85,
        3.55,
        title="Verified & Hackathon-Ready Today",
        body_lines=[
            "• Automated Test Suite: 9/9 pytest tests passing (Farmer, Student, Senior, Incomplete Profile, Auth Gateway & APIs).",
            "• Live Cloud Integration: 14 schemes verified in Supabase Postgres + Auth + RLS active.",
            "• Honest Civic UX: No inflated counts, no fabricated benefits, clear guidance-only disclaimer.",
            "• Bilingual Access: Ready for English & Kannada citizens across Karnataka.",
        ],
        accent_top=True,
        title_size=15,
        body_size=12.5,
    )

    add_card(
        s9,
        6.83,
        1.75,
        5.85,
        3.55,
        title="Future Roadmap",
        body_lines=[
            "• AI Plain-Language Simplifier: Summarize verified scheme rules in simple spoken Kannada/English (strictly non-generative for eligibility).",
            "• Grama One / CSC Operator Mode: Assisted multi-citizen queue & printable checklist PDF.",
            "• Expanded Scheme Coverage: Add Karnataka Shakti, Anna Bhagya, and district-level agricultural notifications.",
            "• Notification Alerts: Remind citizens when SSP / PMFBY seasonal windows open.",
        ],
        accent_top=True,
        title_size=15,
        body_size=12.5,
    )

    add_card(
        s9,
        0.65,
        5.55,
        12.03,
        1.15,
        title="Thank You!  —  SchemeSetu: Bridging Citizens to Verified Government Benefits",
        body_lines=[
            "Ready for Live Demo at http://127.0.0.1:5000  •  Questions & Feedback Welcome",
        ],
        fill_color=C_DARK_GREEN,
        border_color=C_DARK_GREEN,
        title_color=C_WHITE,
        title_size=16,
        body_size=12,
    )
    # Fix bottom banner body text color to soft green on dark background
    banner = s9.shapes[-1]
    for p in banner.text_frame.paragraphs[1:]:
        for r in p.runs:
            r.font.color.rgb = C_SECONDARY

    prs.save(str(out_path))
    print(f"Saved presentation to {out_path}")


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parent.parent
    build_presentation(project_root / "SchemeSetu_Hackathon_Presentation.pptx")
