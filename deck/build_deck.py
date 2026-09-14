"""Build the Projects Landing slide deck as described in POWERPOINT_SPEC.md."""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import datetime
from pathlib import Path

# ── Palette ────────────────────────────────────────────────────────────────────
BG_DARK      = RGBColor(0x0C, 0x10, 0x1F)   # near-black blue
ACCENT       = RGBColor(0x38, 0xBD, 0xF8)   # sky-blue
ACCENT2      = RGBColor(0x34, 0xD3, 0x99)   # teal/green
MUTED        = RGBColor(0x94, 0xA3, 0xB8)   # slate-grey
WHITE        = RGBColor(0xFF, 0xFF, 0xFF)
AMBER        = RGBColor(0xFB, 0xBF, 0x24)
CARD_BG      = RGBColor(0x1E, 0x29, 0x3B)   # dark card

# ── Slide size: 16:9 ───────────────────────────────────────────────────────────
W = Inches(13.333)
H = Inches(7.5)

prs = Presentation()
prs.slide_width  = W
prs.slide_height = H

BLANK = prs.slide_layouts[6]   # completely blank


# ── Helpers ────────────────────────────────────────────────────────────────────

def add_rect(slide, left, top, width, height, fill_color=None, line_color=None):
    shape = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        Inches(left), Inches(top), Inches(width), Inches(height),
    )
    shape.line.fill.background()
    if fill_color:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill_color
    else:
        shape.fill.background()
    if line_color:
        shape.line.color.rgb = line_color
        shape.line.width = Pt(1.2)
    else:
        shape.line.fill.background()
    return shape


def add_text_box(slide, text, left, top, width, height,
                 font_size=18, bold=False, color=WHITE,
                 align=PP_ALIGN.LEFT, wrap=True):
    txb = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = txb.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return txb


def slide_bg(slide, color=BG_DARK):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def accent_bar(slide, y=0.55, h=0.04, color=ACCENT):
    """Thin horizontal accent bar near the top."""
    add_rect(slide, 0, y, 13.333, h, fill_color=color)


def slide_number(slide, n, total=8):
    add_text_box(slide, f"{n} / {total}",
                 left=12.2, top=7.0, width=1.0, height=0.4,
                 font_size=11, color=MUTED, align=PP_ALIGN.RIGHT)


def footer_label(slide, label):
    add_text_box(slide, label,
                 left=0.4, top=7.0, width=8.0, height=0.4,
                 font_size=11, color=MUTED)


def bullet_list(slide, items, left, top, width, height,
                font_size=18, color=WHITE, bullet="•"):
    txb = slide.shapes.add_textbox(
        Inches(left), Inches(top), Inches(width), Inches(height)
    )
    tf = txb.text_frame
    tf.word_wrap = True
    first = True
    for item in items:
        if first:
            p = tf.paragraphs[0]
            first = False
        else:
            p = tf.add_paragraph()
        p.space_before = Pt(4)
        run = p.add_run()
        run.text = f"{bullet}  {item}"
        run.font.size = Pt(font_size)
        run.font.color.rgb = color


# ── Code-chip helper (draws a dark rounded rect + monospace text) ──────────────

def code_chip(slide, text, left, top, width=2.6, height=0.38,
              font_size=14, bg=CARD_BG, fg=ACCENT2):
    add_rect(slide, left, top, width, height, fill_color=bg)
    add_text_box(slide, text, left + 0.12, top + 0.02,
                 width - 0.24, height - 0.04,
                 font_size=font_size, color=fg)


# ══════════════════════════════════════════════════════════════════════════════
# Slide 1 — Title
# ══════════════════════════════════════════════════════════════════════════════
s1 = prs.slides.add_slide(BLANK)
slide_bg(s1)
add_rect(s1, 0, 0, 13.333, 7.5, fill_color=BG_DARK)

# Big diagonal accent block (decorative)
add_rect(s1, 8.5, 0, 4.833, 7.5, fill_color=RGBColor(0x0F, 0x17, 0x2A))

# Accent bar
accent_bar(s1, y=3.0, h=0.06)

# Title
add_text_box(s1, "Projects Landing",
             left=0.6, top=1.2, width=7.8, height=1.1,
             font_size=52, bold=True, color=WHITE)

# Subtitle
add_text_box(s1, "A live index of the fable5 workspace",
             left=0.6, top=2.5, width=7.8, height=0.7,
             font_size=26, color=ACCENT)

# Tag line
add_text_box(s1, "FastAPI · React · Vite · python-pptx",
             left=0.6, top=3.35, width=7.8, height=0.5,
             font_size=15, color=MUTED)

# Date
add_text_box(s1, datetime.date.today().strftime("%-d %B %Y"),
             left=0.6, top=6.6, width=4.0, height=0.4,
             font_size=13, color=MUTED)

slide_number(s1, 1)


# ══════════════════════════════════════════════════════════════════════════════
# Slide 2 — The Problem
# ══════════════════════════════════════════════════════════════════════════════
s2 = prs.slides.add_slide(BLANK)
slide_bg(s2)
accent_bar(s2)

add_text_box(s2, "The Problem", left=0.6, top=0.6, width=12.0, height=0.7,
             font_size=36, bold=True, color=WHITE)

add_text_box(s2,
    "The fable5 workspace has grown to ~20 project folders.",
    left=0.6, top=1.5, width=11.5, height=0.6,
    font_size=22, color=WHITE)

pain_points = [
    "No quick way to know what each folder does",
    "Can't tell at a glance which projects have a git repo",
    "Hard to spot stale, unhealthy, or bloated projects",
    "Context-switching cost is high when folder names aren't self-explanatory",
]
bullet_list(s2, pain_points, left=0.8, top=2.3, width=11.5, height=3.5,
            font_size=20, color=MUTED)

# Visual: folder grid hint
for i, name in enumerate(["project_a", "project_b", "llm_toolkit",
                           "stock-agents", "slides2video", "???"]):
    col = i % 3
    row = i // 3
    lft = 8.2 + col * 1.6
    tp  = 2.4 + row * 1.1
    add_rect(s2, lft, tp, 1.4, 0.85,
             fill_color=CARD_BG, line_color=RGBColor(0x33, 0x44, 0x55))
    color = MUTED if name == "???" else WHITE
    add_text_box(s2, name, lft + 0.08, tp + 0.2, 1.24, 0.45,
                 font_size=10, color=color)

add_text_box(s2, "← hard to survey 20+ of these",
             left=7.8, top=4.65, width=5.0, height=0.4,
             font_size=12, color=MUTED)

footer_label(s2, "Projects Landing  ·  The Problem")
slide_number(s2, 2)


# ══════════════════════════════════════════════════════════════════════════════
# Slide 3 — What It Is
# ══════════════════════════════════════════════════════════════════════════════
s3 = prs.slides.add_slide(BLANK)
slide_bg(s3)
accent_bar(s3, color=ACCENT2)

add_text_box(s3, "What It Is", left=0.6, top=0.6, width=12.0, height=0.7,
             font_size=36, bold=True, color=WHITE)

add_text_box(s3,
    "A full-stack web app that turns the fable5 workspace into a "
    "searchable, filterable dashboard.",
    left=0.6, top=1.45, width=8.5, height=0.9,
    font_size=20, color=WHITE)

features = [
    "Lists every top-level project directory in /home/john/fable5",
    "Generates a plain-English summary for each project",
    "Shows whether each project has its own git repository",
    "Detects tech stack, health score, disk usage, and staleness",
    "Lets you search names, summaries, and README content",
]
bullet_list(s3, features, left=0.8, top=2.55, width=8.0, height=3.8,
            font_size=18, color=MUTED, bullet="✓")

# Right-side highlight card
add_rect(s3, 9.3, 1.3, 3.6, 5.0, fill_color=CARD_BG,
         line_color=RGBColor(0x38, 0xBD, 0xF8))
add_text_box(s3, "One URL, all projects", left=9.45, top=1.5, width=3.3, height=0.5,
             font_size=15, bold=True, color=ACCENT)
add_text_box(s3,
    "Open the dashboard in any browser — no config needed if the backend "
    "and frontend are running.",
    left=9.45, top=2.1, width=3.3, height=1.5,
    font_size=13, color=MUTED)
add_text_box(s3, "localhost:5177", left=9.45, top=3.75, width=3.3, height=0.4,
             font_size=16, bold=True, color=ACCENT2)

footer_label(s3, "Projects Landing  ·  What It Is")
slide_number(s3, 3)


# ══════════════════════════════════════════════════════════════════════════════
# Slide 4 — Architecture
# ══════════════════════════════════════════════════════════════════════════════
s4 = prs.slides.add_slide(BLANK)
slide_bg(s4)
accent_bar(s4, color=AMBER)

add_text_box(s4, "Architecture", left=0.6, top=0.6, width=12.0, height=0.7,
             font_size=36, bold=True, color=WHITE)

# Diagram: three boxes + arrows
boxes = [
    (0.6,  2.8, 3.4, 2.2, "/home/john/fable5\n(filesystem)",   BG_DARK,  MUTED),
    (5.0,  2.8, 3.4, 2.2, "FastAPI backend\nlocalhost:8000",    CARD_BG,  ACCENT),
    (9.4,  2.8, 3.4, 2.2, "React + Vite\nfrontend :5177",       CARD_BG,  ACCENT2),
]
for lft, tp, w, h, label, bg, fg in boxes:
    add_rect(s4, lft, tp, w, h, fill_color=bg,
             line_color=fg)
    add_text_box(s4, label, lft + 0.15, tp + 0.55, w - 0.3, h - 0.6,
                 font_size=16, bold=True, color=fg, align=PP_ALIGN.CENTER)

# Arrows (simple text "→")
add_text_box(s4, "→", left=4.05, top=3.5, width=0.9, height=0.5,
             font_size=28, bold=True, color=ACCENT, align=PP_ALIGN.CENTER)
add_text_box(s4, "→", left=8.45, top=3.5, width=0.9, height=0.5,
             font_size=28, bold=True, color=ACCENT2, align=PP_ALIGN.CENTER)

# Labels under arrows
add_text_box(s4, "scans folders\ngenerates metadata",
             left=3.9, top=4.1, width=1.2, height=0.7,
             font_size=10, color=MUTED, align=PP_ALIGN.CENTER)
add_text_box(s4, "GET /api/projects\nJSON response",
             left=8.3, top=4.1, width=1.3, height=0.7,
             font_size=10, color=MUTED, align=PP_ALIGN.CENTER)

# Bullet notes below
notes = [
    "Backend reads scan_config.json — no code change needed to add/remove projects",
    "Frontend is a pure SPA; all filtering/sorting happens client-side",
    "Single endpoint: GET /api/projects  (+ /api/activity, /api/dep-graph, …)",
]
bullet_list(s4, notes, left=0.6, top=5.4, width=12.4, height=1.6,
            font_size=14, color=MUTED)

footer_label(s4, "Projects Landing  ·  Architecture")
slide_number(s4, 4)


# ══════════════════════════════════════════════════════════════════════════════
# Slide 5 — What a Card Shows
# ══════════════════════════════════════════════════════════════════════════════
s5 = prs.slides.add_slide(BLANK)
slide_bg(s5)
accent_bar(s5, color=ACCENT2)

add_text_box(s5, "What a Card Shows", left=0.6, top=0.6, width=12.0, height=0.7,
             font_size=36, bold=True, color=WHITE)

# Mock project card (left side)
card_l, card_t, card_w, card_h = 0.55, 1.45, 5.8, 5.2
add_rect(s5, card_l, card_t, card_w, card_h,
         fill_color=CARD_BG, line_color=RGBColor(0x2D, 0x3E, 0x55))

# Card title row
add_text_box(s5, "slides2video", card_l + 0.2, card_t + 0.18, 4.0, 0.45,
             font_size=20, bold=True, color=WHITE)
add_text_box(s5, "⎘", card_l + 4.3, card_t + 0.22, 0.4, 0.38,
             font_size=15, color=MUTED)

# Git badge
add_rect(s5, card_l + 0.2, card_t + 0.72, 0.95, 0.3,
         fill_color=RGBColor(0x16, 0x30, 0x20), line_color=ACCENT2)
add_text_box(s5, "Git Repo", card_l + 0.25, card_t + 0.73, 0.85, 0.28,
             font_size=10, color=ACCENT2)

# Health ring placeholder
add_rect(s5, card_l + 4.9, card_t + 0.6, 0.6, 0.6,
         fill_color=RGBColor(0x16, 0x30, 0x20), line_color=ACCENT2)
add_text_box(s5, "92", card_l + 4.92, card_t + 0.66, 0.56, 0.38,
             font_size=13, bold=True, color=ACCENT2, align=PP_ALIGN.CENTER)

# Summary
add_text_box(s5,
    "Converts a PowerPoint deck into a narrated MP4 video using pyttsx3 "
    "and python-pptx. Reads speaker notes as the narration script.",
    card_l + 0.2, card_t + 1.15, card_w - 0.4, 1.1,
    font_size=13, color=MUTED)

# Tech tags
for i, tag in enumerate(["Python", "FastAPI", "OpenAI"]):
    tx = card_l + 0.2 + i * 1.35
    add_rect(s5, tx, card_t + 2.45, 1.25, 0.3,
             fill_color=RGBColor(0x1C, 0x24, 0x38), line_color=RGBColor(0x33, 0x44, 0x55))
    add_text_box(s5, tag, tx + 0.1, card_t + 2.47, 1.05, 0.27,
                 font_size=10, color=ACCENT)

# Meta line
add_text_box(s5, "Updated 3 days ago  ·  💾 12 MB  ·  🗂 47 files",
             card_l + 0.2, card_t + 2.95, card_w - 0.4, 0.35,
             font_size=11, color=MUTED)

# Action buttons row
for i, label in enumerate(["▶ Backend", "▶ Frontend", "⚖ Compare", "📝 Notes"]):
    bx = card_l + 0.2 + i * 1.35
    add_rect(s5, bx, card_t + 3.5, 1.25, 0.3,
             fill_color=RGBColor(0x1C, 0x24, 0x38), line_color=RGBColor(0x33, 0x44, 0x55))
    add_text_box(s5, label, bx + 0.06, card_t + 3.52, 1.13, 0.28,
                 font_size=9, color=MUTED)

# Goals bar
add_text_box(s5, "🎯 Goals   2 / 3 done", card_l + 0.2, card_t + 4.0, 4.0, 0.3,
             font_size=11, color=MUTED)
add_rect(s5, card_l + 0.2, card_t + 4.38, 3.8 * (2/3), 0.12,
         fill_color=ACCENT2)
add_rect(s5, card_l + 0.2 + 3.8 * (2/3), card_t + 4.38, 3.8 * (1/3), 0.12,
         fill_color=RGBColor(0x33, 0x44, 0x55))

# Right-side callout list
callouts = [
    ("Project name + copy-path button", ACCENT),
    ("Git repo badge  (Git Repo / No Repo)", ACCENT2),
    ("Health ring  (0–100, colour-coded)", ACCENT2),
    ("Plain-English summary", WHITE),
    ("Tech-stack tags  (Python, React, …)", ACCENT),
    ("Disk size · file count · last-modified", MUTED),
    ("Quick-start  ▶ Backend / ▶ Frontend", MUTED),
    ("Compare · Notes · Goals  actions", MUTED),
]
for i, (text, col) in enumerate(callouts):
    add_text_box(s5, f"›  {text}", left=6.7, top=1.6 + i * 0.56,
                 width=6.2, height=0.5, font_size=15, color=col)

footer_label(s5, "Projects Landing  ·  What a Card Shows")
slide_number(s5, 5)


# ══════════════════════════════════════════════════════════════════════════════
# Slide 6 — Workflow
# ══════════════════════════════════════════════════════════════════════════════
s6 = prs.slides.add_slide(BLANK)
slide_bg(s6)
accent_bar(s6, color=ACCENT)

add_text_box(s6, "Workflow", left=0.6, top=0.6, width=12.0, height=0.7,
             font_size=36, bold=True, color=WHITE)

steps = [
    ("1", "Start the backend",
     "./scripts/run_backend.sh   (or run_both.sh for both at once)"),
    ("2", "Start the frontend",
     "./scripts/run_frontend.sh   → Vite prints the dev URL"),
    ("3", "Open the dashboard",
     "http://localhost:5177   in any browser"),
    ("4", "Browse cards",
     "Search · filter by stack · sort by health, freshness, or name"),
    ("5", "Drill down",
     "Compare two projects · view README search hits · export a snapshot"),
]

for i, (num, heading, detail) in enumerate(steps):
    tp = 1.5 + i * 1.05

    # Step circle
    add_rect(s6, 0.5, tp, 0.55, 0.55,
             fill_color=ACCENT, line_color=ACCENT)
    add_text_box(s6, num, 0.5, tp + 0.04, 0.55, 0.45,
                 font_size=16, bold=True, color=BG_DARK, align=PP_ALIGN.CENTER)

    # Heading
    add_text_box(s6, heading, 1.25, tp, 4.5, 0.42,
                 font_size=18, bold=True, color=WHITE)

    # Detail
    add_text_box(s6, detail, 1.25, tp + 0.42, 11.2, 0.38,
                 font_size=13, color=MUTED)

# Script sidebar
add_rect(s6, 9.3, 1.45, 3.7, 4.3, fill_color=CARD_BG,
         line_color=RGBColor(0x33, 0x44, 0x55))
add_text_box(s6, "scripts/", left=9.45, top=1.55, width=3.4, height=0.38,
             font_size=14, bold=True, color=ACCENT)
for j, sc in enumerate(["run_backend.sh", "run_frontend.sh",
                          "run_both.sh", "stop_both.sh",
                          "run_backend.bat", "run_frontend.bat",
                          "run_both.bat", "stop_both.bat"]):
    add_text_box(s6, sc, left=9.5, top=2.0 + j * 0.43, width=3.3, height=0.38,
                 font_size=12, color=MUTED if ".bat" in sc else WHITE)

footer_label(s6, "Projects Landing  ·  Workflow")
slide_number(s6, 6)


# ══════════════════════════════════════════════════════════════════════════════
# Slide 7 — Demo (card grid)
# ══════════════════════════════════════════════════════════════════════════════
s7 = prs.slides.add_slide(BLANK)
slide_bg(s7)
accent_bar(s7, color=ACCENT2)

add_text_box(s7, "Demo — Card Grid", left=0.6, top=0.6, width=9.0, height=0.7,
             font_size=36, bold=True, color=WHITE)

add_text_box(s7, "Real fable5 workspace   ·   projects vary in stack, git status, and health",
             left=0.6, top=1.25, width=12.0, height=0.4,
             font_size=14, color=MUTED)

# Mock grid of 8 project cards (4 × 2)
sample_projects = [
    ("projects_landing", "FastAPI · React", 88, True),
    ("slides2video",     "Python · FFmpeg", 92, True),
    ("stock-agents",     "LangGraph · OpenAI", 74, True),
    ("llm_toolkit",      "Python",           61, False),
    ("mockups/triptris", "React",            45, True),
    ("last_second_usage","Python",           80, True),
    ("data_pipeline",    "Python · Pandas",  33, False),
    ("scratch_pad",      "—",                12, False),
]

cols, rows = 4, 2
cw, ch = 3.0, 2.55
mx, my = 0.45, 1.8

for idx, (name, stack, score, has_git) in enumerate(sample_projects):
    col = idx % cols
    row = idx // cols
    lft = mx + col * (cw + 0.12)
    tp  = my + row * (ch + 0.12)

    hue = ACCENT2 if score >= 75 else (AMBER if score >= 50 else RGBColor(0xF8, 0x71, 0x71))

    add_rect(s7, lft, tp, cw, ch,
             fill_color=CARD_BG, line_color=hue)

    # Name
    add_text_box(s7, name.split("/")[-1], lft + 0.14, tp + 0.12, cw - 0.28, 0.38,
                 font_size=14, bold=True, color=WHITE)

    # Health score
    add_rect(s7, lft + cw - 0.58, tp + 0.1, 0.46, 0.38,
             fill_color=RGBColor(0x16, 0x30, 0x20) if score >= 75
             else RGBColor(0x30, 0x20, 0x0A) if score >= 50
             else RGBColor(0x30, 0x10, 0x10),
             line_color=hue)
    add_text_box(s7, str(score), lft + cw - 0.56, tp + 0.12, 0.42, 0.32,
                 font_size=11, bold=True, color=hue, align=PP_ALIGN.CENTER)

    # Git badge
    if has_git:
        add_rect(s7, lft + 0.14, tp + 0.58, 0.82, 0.24,
                 fill_color=RGBColor(0x16, 0x30, 0x20), line_color=ACCENT2)
        add_text_box(s7, "Git Repo", lft + 0.17, tp + 0.59, 0.76, 0.22,
                     font_size=8, color=ACCENT2)
    else:
        add_rect(s7, lft + 0.14, tp + 0.58, 0.82, 0.24,
                 fill_color=RGBColor(0x2A, 0x18, 0x18), line_color=MUTED)
        add_text_box(s7, "No Repo", lft + 0.17, tp + 0.59, 0.76, 0.22,
                     font_size=8, color=MUTED)

    # Stack tags
    add_text_box(s7, stack, lft + 0.14, tp + 0.96, cw - 0.28, 0.3,
                 font_size=10, color=ACCENT)

    # Fake summary line
    add_text_box(s7, f"Summary auto-generated by the backend scan.",
                 lft + 0.14, tp + 1.32, cw - 0.28, 0.5,
                 font_size=9, color=MUTED)

    # Action row placeholder
    add_rect(s7, lft + 0.14, tp + ch - 0.42, cw - 0.28, 0.25,
             fill_color=RGBColor(0x16, 0x20, 0x30))
    add_text_box(s7, "▶ Backend   ▶ Frontend   ⚖ Compare",
                 lft + 0.18, tp + ch - 0.41, cw - 0.36, 0.23,
                 font_size=7, color=MUTED)

footer_label(s7, "Projects Landing  ·  Demo")
slide_number(s7, 7)


# ══════════════════════════════════════════════════════════════════════════════
# Slide 8 — Closing / Roadmap
# ══════════════════════════════════════════════════════════════════════════════
s8 = prs.slides.add_slide(BLANK)
slide_bg(s8)
accent_bar(s8, color=ACCENT)

add_text_box(s8, "What's Next", left=0.6, top=0.6, width=12.0, height=0.7,
             font_size=36, bold=True, color=WHITE)

roadmap = [
    ("Richer metadata",
     "CI/CD status, open PR count, last-deploy timestamp — pulled from git hosting APIs"),
    ("Deeper search",
     "Fuzzy / multi-term search; token/keyword index over READMEs"),
    ("Custom grouping v2",
     "Compound rules (tag AND name), regex matching, drag-and-drop priority"),
    ("Shared persistence",
     "Move notes & milestones to a real DB so they sync across machines"),
    ("slides2video integration",
     "One click to narrate this deck — already a project in the workspace!"),
]

for i, (heading, detail) in enumerate(roadmap):
    tp = 1.55 + i * 0.98
    add_text_box(s8, heading, left=0.8, top=tp, width=3.8, height=0.42,
                 font_size=17, bold=True, color=ACCENT)
    add_text_box(s8, detail, left=4.7, top=tp + 0.02, width=8.1, height=0.42,
                 font_size=15, color=MUTED)
    # divider
    add_rect(s8, 0.6, tp + 0.52, 12.5, 0.01,
             fill_color=RGBColor(0x22, 0x30, 0x45))

# Bottom bar
add_rect(s8, 0, 6.55, 13.333, 0.95, fill_color=RGBColor(0x0A, 0x12, 0x22))
add_text_box(s8, "README.md  ·  /home/john/fable5/projects_landing",
             left=0.5, top=6.65, width=9.0, height=0.4,
             font_size=13, color=MUTED)
add_text_box(s8, "localhost:5177",
             left=10.3, top=6.65, width=2.6, height=0.4,
             font_size=16, bold=True, color=ACCENT2, align=PP_ALIGN.RIGHT)

slide_number(s8, 8)


# ── Save ───────────────────────────────────────────────────────────────────────
# Written next to this script (deck/), whatever the current directory is.
OUT = str(Path(__file__).resolve().parent / "projects_landing_deck.pptx")
prs.save(OUT)
print(f"Saved: {OUT}")
