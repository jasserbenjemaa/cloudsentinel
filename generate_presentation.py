"""Generate a sleek Dark-Slate & Alabaster PowerPoint presentation (.pptx) in English
for CloudSentinel (ISAMM 2026-2027), focused strictly on the multi-agent concurrency system
with zero code blocks and without the demo app slides.
"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION

# ---------------------------------------------------------------------
# Sleek Architectural Dark Slate + Crisp Alabaster Palette
# ---------------------------------------------------------------------
DARK_BG = RGBColor(11, 17, 32)       # #0B1120
DARK_CARD = RGBColor(17, 24, 39)     # #111827
DARK_BORDER = RGBColor(30, 41, 59)   # #1E293B
LIGHT_BG = RGBColor(248, 250, 252)   # #F8FAFC
WHITE = RGBColor(255, 255, 255)
BORDER_LIGHT = RGBColor(226, 232, 240)

TEXT_DARK = RGBColor(15, 23, 42)     # #0F172A
TEXT_MUTED = RGBColor(71, 85, 105)   # #475569
TEXT_LIGHT = RGBColor(241, 245, 249) # #F1F5F9
TEXT_SUB = RGBColor(148, 163, 184)   # #94A3B8

SKY = RGBColor(14, 165, 233)         # #0EA5E9
INDIGO = RGBColor(99, 102, 241)      # #6366F1
EMERALD = RGBColor(16, 185, 129)     # #10B981
ROSE = RGBColor(244, 63, 94)         # #F43F5E
AMBER = RGBColor(245, 158, 11)       # #F59E0B

FONT_MAIN = "Segoe UI"
FONT_MONO = "Consolas"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
TOTAL_SLIDES = 8


def set_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, x, y, w, h, fill_color, border_color=None, border_pt=1.0, rounded=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if border_color:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(border_pt)
    else:
        shape.line.fill.background()
    return shape


def add_text(
    slide, x, y, w, h, text, font_size=14, color=TEXT_DARK,
    bold=False, font_name=FONT_MAIN, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.text = text
    p.alignment = align
    p.font.name = font_name
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.color.rgb = color
    return tb


def add_bullets(slide, x, y, w, h, items, font_size=13.5, color=TEXT_DARK, space_after=10):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        r1 = p.add_run()
        r1.text = f"▸ {lead} "
        r1.font.name = FONT_MAIN
        r1.font.size = Pt(font_size)
        r1.font.bold = True
        r1.font.color.rgb = SKY if color == TEXT_LIGHT else INDIGO

        r2 = p.add_run()
        r2.text = body
        r2.font.name = FONT_MAIN
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = color
    return tb


def add_header(slide, tag, title, subtitle, dark=False, slide_num=None):
    bg_tag = DARK_CARD if dark else RGBColor(224, 242, 254)
    fg_tag = SKY if dark else RGBColor(3, 105, 161)
    border_tag = DARK_BORDER if dark else RGBColor(186, 230, 253)

    badge = add_rect(slide, 0.7, 0.42, 3.8, 0.34, bg_tag, border_tag, rounded=True)
    badge.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = badge.text_frame.paragraphs[0]
    p.text = tag.upper()
    p.alignment = PP_ALIGN.CENTER
    p.font.name = FONT_MONO
    p.font.size = Pt(9.5)
    p.font.bold = True
    p.font.color.rgb = fg_tag

    add_text(
        slide, 0.7, 0.85, 11.8, 0.55, title,
        font_size=26, color=WHITE if dark else TEXT_DARK, bold=True
    )
    add_text(
        slide, 0.7, 1.38, 11.8, 0.38, subtitle,
        font_size=13, color=TEXT_SUB if dark else TEXT_MUTED
    )

    if slide_num is not None:
        add_text(
            slide, 11.8, 7.05, 0.9, 0.3, f"{slide_num:02d} / {TOTAL_SLIDES:02d}",
            font_size=10, color=TEXT_SUB if dark else TEXT_MUTED,
            font_name=FONT_MONO, align=PP_ALIGN.RIGHT
        )
        add_text(
            slide, 0.7, 7.05, 8.5, 0.3,
            "ISAMM • Parallel & Distributed Systems (2026-2027) • CloudSentinel",
            font_size=9.5, color=TEXT_SUB if dark else TEXT_MUTED, font_name=FONT_MONO
        )


def build_presentation(output_path: str):
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]

    # =================================================================
    # SLIDE 1: TITLE SLIDE
    # =================================================================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, DARK_BG)

    add_rect(s1, 0.7, 0.65, 1.4, 0.07, SKY, rounded=False)
    add_text(
        s1, 0.7, 0.9, 11.8, 0.4,
        "HIGH INSTITUTE OF MULTIMEDIA ARTS OF MANOUBA (ISAMM) • UNIVERSITY OF MANOUBA",
        font_size=11, color=SKY, bold=True, font_name=FONT_MONO
    )

    add_text(s1, 0.7, 1.65, 11.8, 1.2, "CloudSentinel", font_size=54, color=WHITE, bold=True)
    add_text(
        s1, 0.7, 2.75, 11.2, 1.0,
        "Concurrent & Distributed Multi-Agent System\nfor Autonomous Cloud Incident Diagnosis",
        font_size=26, color=TEXT_LIGHT
    )

    pills = [
        ("3.81x", "Asyncio Speedup", SKY),
        ("4 Agents", "Concurrent Specialists", INDIGO),
        ("< 10 sec", "Post-Mortem Synthesis", EMERALD),
    ]
    for i, (val, lbl, col) in enumerate(pills):
        px = 0.7 + i * 3.15
        add_rect(s1, px, 4.35, 2.9, 1.1, DARK_CARD, DARK_BORDER)
        add_rect(s1, px, 4.35, 0.08, 1.1, col, rounded=False)
        add_text(s1, px + 0.25, 4.48, 2.4, 0.5, val, font_size=26, color=WHITE, bold=True, font_name=FONT_MONO)
        add_text(s1, px + 0.25, 4.98, 2.4, 0.35, lbl, font_size=12, color=TEXT_SUB)

    add_rect(s1, 0.7, 6.0, 11.9, 0.95, DARK_CARD, DARK_BORDER)
    add_text(s1, 0.95, 6.13, 3.8, 0.3, "COURSE", font_size=9.5, color=TEXT_SUB, font_name=FONT_MONO)
    add_text(s1, 0.95, 6.38, 4.3, 0.4, "Parallel & Distributed Systems (2026–2027)", font_size=12.5, color=WHITE, bold=True)

    add_text(s1, 5.5, 6.13, 3.2, 0.3, "INSTRUCTOR", font_size=9.5, color=TEXT_SUB, font_name=FONT_MONO)
    add_text(s1, 5.5, 6.38, 3.2, 0.4, "Dr. Ebdelli Mounira", font_size=12.5, color=WHITE, bold=True)

    add_text(s1, 9.0, 6.13, 3.3, 0.3, "STUDENT", font_size=9.5, color=TEXT_SUB, font_name=FONT_MONO)
    add_text(s1, 9.0, 6.38, 3.4, 0.4, "Jasser Ben Jomaa — Group 2", font_size=12.5, color=WHITE, bold=True)

    # =================================================================
    # SLIDE 2: PROBLEM STATEMENT & RELEVANCE
    # =================================================================
    s2 = prs.slides.add_slide(blank)
    set_bg(s2, LIGHT_BG)
    add_header(
        s2, "01 • Problem & Relevance",
        "Why Cloud Outages Demand Parallel Agent Diagnosis",
        "Criteria A & B.1: Addressing a real-world, high-impact SRE & DevOps bottleneck",
        dark=False, slide_num=2
    )

    add_rect(s2, 0.7, 2.0, 5.75, 4.75, WHITE, BORDER_LIGHT)
    add_rect(s2, 0.7, 2.0, 5.75, 0.1, ROSE, rounded=False)
    add_text(s2, 0.95, 2.25, 5.2, 0.4, "Manual / Sequential Triage (45+ min)", font_size=17, color=ROSE, bold=True)
    add_bullets(s2, 0.95, 2.8, 5.2, 3.6, [
        ("03:00 AM — Sev-1 Alert:", "Critical cloud services fail with cascading 500/504 errors."),
        ("Sequential Investigation:", "Engineers manually check metrics, logs, recent commits, and security alerts one after another."),
        ("Cumulative I/O Latency:", "Total resolution time equals the sum of every individual lookup."),
        ("Business Impact:", "Every minute of downtime leads to SLA violations and lost revenue."),
    ], font_size=13.5, color=TEXT_DARK, space_after=12)

    add_rect(s2, 6.85, 2.0, 5.75, 4.75, DARK_BG, DARK_BORDER)
    add_rect(s2, 6.85, 2.0, 5.75, 0.1, EMERALD, rounded=False)
    add_text(s2, 7.1, 2.25, 5.2, 0.4, "CloudSentinel Multi-Agent Swarm (< 10 sec)", font_size=17, color=EMERALD, bold=True)
    add_bullets(s2, 7.1, 2.8, 5.2, 3.6, [
        ("Autonomous Trigger:", "When an incident alert fires, 4 specialized AI agents launch simultaneously."),
        ("Specialized Roles:", "Infra/Metrics, Log/Trace, Security/DDoS, and Git/Deployment agents work in parallel."),
        ("Bounded Latency:", "Total time is bounded by the slowest agent, not the sum of all four."),
        ("Actionable Output:", "Delivers a unified root-cause post-mortem and rollback recommendation."),
    ], font_size=13.5, color=TEXT_LIGHT, space_after=12)

    # =================================================================
    # SLIDE 3: WHERE EACH CONCURRENCY TECHNIQUE IS USED
    # =================================================================
    s3 = prs.slides.add_slide(blank)
    set_bg(s3, LIGHT_BG)
    add_header(
        s3, "02 • Where Concurrency Is Used",
        "Where Asyncio, Threads, Processes & Messaging Operate",
        "Criterion B.2: Mapping each Python concurrency paradigm to its exact role in CloudSentinel",
        dark=False, slide_num=3
    )

    cards = [
        ("1. Asyncio — Agent Orchestration", "AsyncAgentOrchestrator", SKY,
         "Used in the core swarm coordinator to launch all 4 specialist agents simultaneously (Fan-Out) and merge their findings (Fan-In) with per-agent timeout isolation."),
        ("2. Multithreading — Network & API I/O", "ConcurrentToolExecutor", INDIGO,
         "Used to query external telemetry APIs (Prometheus, Loki, GitHub, WAF) in parallel and to offload blocking Gemini HTTP requests without stalling the async event loop."),
        ("3. Multiprocessing — CPU Log Math", "ParallelProcessor", EMERALD,
         "Used to distribute CPU-heavy log tokenization and 128-D L2 vector normalization across separate OS processes, bypassing Python's Global Interpreter Lock (GIL)."),
        ("4. Distributed Messaging — Alert Bus", "AsyncMessageBroker", AMBER,
         "Used to decouple alert producers from agent consumers via topic-based Pub/Sub queues, 3-attempt retries, and Dead Letter Queue (DLQ) quarantine."),
    ]

    for idx, (title, badge_txt, col, desc) in enumerate(cards):
        col_i = idx % 2
        row_i = idx // 2
        cx = 0.7 + col_i * 6.1
        cy = 2.0 + row_i * 2.45
        add_rect(s3, cx, cy, 5.8, 2.2, WHITE, BORDER_LIGHT)
        add_rect(s3, cx, cy, 0.1, 2.2, col, rounded=False)
        add_text(s3, cx + 0.3, cy + 0.22, 3.4, 0.4, title, font_size=15.5, color=TEXT_DARK, bold=True)

        pill = add_rect(s3, cx + 3.6, cy + 0.22, 2.0, 0.34, DARK_BG, rounded=True)
        pill.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = pill.text_frame.paragraphs[0]
        p.text = badge_txt
        p.alignment = PP_ALIGN.CENTER
        p.font.name = FONT_MONO
        p.font.size = Pt(9)
        p.font.bold = True
        p.font.color.rgb = col

        add_text(s3, cx + 0.3, cy + 0.8, 5.2, 1.2, desc, font_size=13, color=TEXT_MUTED)

    # =================================================================
    # SLIDE 4: ASYNC AGENT ORCHESTRATION & THREAD OFFLOADING
    # =================================================================
    s4 = prs.slides.add_slide(blank)
    set_bg(s4, DARK_BG)
    add_header(
        s4, "03 • Asyncio & Threads",
        "Where Asyncio & Worker Threads Power the Agent Swarm",
        "Criterion B.3: Combining non-blocking orchestration with thread-pooled network I/O",
        dark=True, slide_num=4
    )

    add_rect(s4, 0.7, 2.0, 6.1, 4.75, DARK_CARD, DARK_BORDER)
    add_text(s4, 0.95, 2.18, 5.6, 0.4, "Where Asyncio & Threads Run Together", font_size=17, color=SKY, bold=True)

    timeline_items = [
        ("1. Async Fan-Out", "AsyncAgentOrchestrator dispatches Infra, Log, Security & Git agents concurrently.", SKY),
        ("2. Thread Offload", "Each agent offloads blocking Gemini HTTP requests to worker threads.", INDIGO),
        ("3. Telemetry Pool", "ConcurrentToolExecutor fetches Prometheus, Loki, Git & WAF metrics in parallel.", ROSE),
        ("4. Fan-In Merge", "SynthesisAggregator computes dynamic confidence and builds the Post-Mortem.", EMERALD),
    ]
    for idx, (t_lbl, t_desc, t_col) in enumerate(timeline_items):
        ty = 2.8 + idx * 0.92
        p_box = add_rect(s4, 0.95, ty, 1.55, 0.65, t_col, rounded=True)
        p_box.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        pp = p_box.text_frame.paragraphs[0]
        pp.text = t_lbl
        pp.alignment = PP_ALIGN.CENTER
        pp.font.name = FONT_MONO
        pp.font.size = Pt(10.5)
        pp.font.bold = True
        pp.font.color.rgb = WHITE
        add_text(s4, 2.65, ty + 0.04, 3.9, 0.65, t_desc, font_size=12.5, color=TEXT_LIGHT)

    add_rect(s4, 7.1, 2.0, 5.5, 4.75, DARK_CARD, DARK_BORDER)
    add_text(s4, 7.35, 2.18, 5.0, 0.4, "Fault Tolerance & Reliability", font_size=17, color=EMERALD, bold=True)
    add_bullets(s4, 7.35, 2.8, 5.0, 3.7, [
        ("Partial Failure Isolation:", "Exception boundaries ensure one failing agent never crashes the rest of the swarm."),
        ("Multi-Key API Rotation:", "Round-robin distribution across 4 Gemini API keys with automatic failover on rate limits."),
        ("Graceful Degradation:", "Log-aware deterministic fallback guarantees 4/4 specialist coverage even offline."),
        ("Thread Offloading:", "Blocking HTTP calls are offloaded to worker threads to keep the event loop responsive."),
    ], font_size=13, color=TEXT_LIGHT, space_after=12)

    # =================================================================
    # SLIDE 5: CPU PARALLELISM & BYPASSING THE GIL
    # =================================================================
    s5 = prs.slides.add_slide(blank)
    set_bg(s5, LIGHT_BG)
    add_header(
        s5, "04 • CPU Parallelism & GIL",
        "Bypassing the Python GIL with ProcessPoolExecutor",
        "Criterion B.3: Architectural choice between Threads, Asyncio, and OS Processes",
        dark=False, slide_num=5
    )

    add_rect(s5, 0.7, 2.0, 5.75, 4.75, WHITE, BORDER_LIGHT)
    add_rect(s5, 0.7, 2.0, 5.75, 0.1, ROSE, rounded=False)
    add_text(s5, 0.95, 2.25, 5.2, 0.4, "The CPython GIL Bottleneck (CPU-Bound)", font_size=17, color=ROSE, bold=True)
    add_bullets(s5, 0.95, 2.8, 5.2, 3.7, [
        ("Single-Thread Execution:", "The Global Interpreter Lock allows only one thread to execute Python bytecode at a time."),
        ("I/O vs. CPU Workloads:", "Asyncio and threads excel at network waiting, but provide zero speedup for heavy math."),
        ("Large Log Processing:", "Tokenizing and vectorizing large incident log chunks would remain serial on one CPU core."),
    ], font_size=13.5, color=TEXT_DARK, space_after=14)

    add_rect(s5, 6.85, 2.0, 5.75, 4.75, DARK_BG, DARK_BORDER)
    add_rect(s5, 6.85, 2.0, 5.75, 0.1, SKY, rounded=False)
    add_text(s5, 7.1, 2.25, 5.2, 0.4, "True Multi-Core Process Parallelism", font_size=17, color=SKY, bold=True)
    add_bullets(s5, 7.1, 2.8, 5.2, 3.7, [
        ("Isolated OS Processes:", "Each worker runs in its own memory space with an independent Python interpreter and GIL."),
        ("Multi-Core Scaling:", "Log chunks are distributed simultaneously across physical CPU cores."),
        ("L2 Vector Normalization:", "Computes normalized error-cluster embeddings in parallel for fast fault clustering."),
        ("IPC Trade-Off:", "Empirically measures inter-process communication overhead versus computational gain."),
    ], font_size=13.5, color=TEXT_LIGHT, space_after=12)

    # =================================================================
    # SLIDE 6: DISTRIBUTED MESSAGING & DLQ
    # =================================================================
    s6 = prs.slides.add_slide(blank)
    set_bg(s6, LIGHT_BG)
    add_header(
        s6, "05 • Distributed Messaging",
        "Publish-Subscribe Pattern & Dead Letter Queue (DLQ)",
        "Criteria B.3 & B.5: Decoupled event routing and resilience against corrupted messages",
        dark=False, slide_num=6
    )

    flow = [
        ("1. Producer", "Emits structured incident\nalerts onto a topic.", SKY),
        ("2. Pub/Sub Broker", "Routes messages via\nasynchronous queues.", INDIGO),
        ("3. Async Consumer", "Processes alerts with\n3-attempt retry policy.", EMERALD),
        ("4. Dead Letter Queue", "Quarantines poison pills\nafter max retries.", ROSE),
    ]
    for i, (ftitle, fsub, fcol) in enumerate(flow):
        fx = 0.7 + i * 3.05
        add_rect(s6, fx, 2.05, 2.8, 1.65, WHITE, BORDER_LIGHT)
        add_rect(s6, fx, 2.05, 2.8, 0.1, fcol, rounded=False)
        add_text(s6, fx + 0.15, 2.3, 2.5, 0.4, ftitle, font_size=15, color=TEXT_DARK, bold=True, align=PP_ALIGN.CENTER)
        add_text(s6, fx + 0.15, 2.8, 2.5, 0.75, fsub, font_size=12.5, color=TEXT_MUTED, align=PP_ALIGN.CENTER)

    add_rect(s6, 0.7, 4.05, 11.9, 2.7, DARK_BG, DARK_BORDER)
    add_text(s6, 0.95, 4.25, 11.4, 0.4, "Why a Dead Letter Queue (DLQ) Is Essential", font_size=17, color=AMBER, bold=True)
    add_bullets(s6, 0.95, 4.8, 11.4, 1.8, [
        ("Preventing Head-of-Line Blocking:", "A malformed or flapping alert (poison pill) must never stall healthy alerts behind it."),
        ("Automated Quarantine:", "After 3 failed processing attempts, the broker isolates the message into the DLQ."),
        ("System Availability:", "Preserves uninterrupted diagnostic throughput even under noisy or corrupted telemetry."),
    ], font_size=13.5, color=TEXT_LIGHT, space_after=10)

    # =================================================================
    # SLIDE 7: EMPIRICAL BENCHMARKS & AMDAHL'S LAW
    # =================================================================
    s7 = prs.slides.add_slide(blank)
    set_bg(s7, LIGHT_BG)
    add_header(
        s7, "06 • Benchmarks & Validation",
        "Empirical Speedup & Amdahl's Law Verification",
        "Criteria B.3 & B.5: Measured Sequential vs. Concurrent execution & automated unit tests (6/6)",
        dark=False, slide_num=7
    )

    chart_data = CategoryChartData()
    chart_data.categories = ["Agents (Asyncio)", "Telemetry (Threads)", "Log Vectors (Processes)"]
    chart_data.add_series("Sequential (s)", (0.82, 0.60, 2.61))
    chart_data.add_series("Concurrent (s)", (0.21, 0.15, 1.80))

    chart_frame = s7.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED,
        Inches(0.7), Inches(2.0), Inches(6.2), Inches(4.75),
        chart_data
    )
    chart = chart_frame.chart
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.font.size = Pt(11)
    chart.has_title = True
    chart.chart_title.text_frame.text = "Execution Time: Sequential vs. Concurrent (s)"
    chart.chart_title.text_frame.paragraphs[0].font.size = Pt(13)
    chart.chart_title.text_frame.paragraphs[0].font.bold = True

    plot = chart.plots[0]
    plot.series[0].format.fill.solid()
    plot.series[0].format.fill.fore_color.rgb = ROSE
    plot.series[1].format.fill.solid()
    plot.series[1].format.fill.fore_color.rgb = EMERALD

    metrics = [
        ("Multi-Agent Swarm (Asyncio)", "0.82s → 0.21s", "Speedup: 3.81x • Efficiency: 95.4%", SKY),
        ("Telemetry Fetching (Threads)", "0.60s → 0.15s", "Speedup: 3.91x • Efficiency: 97.7%", EMERALD),
        ("Log Vectorization (Processes)", "2.61s → 1.80s", "Speedup: 1.45x • IPC overhead measured", AMBER),
    ]
    for i, (mtitle, mtime, mspd, mcol) in enumerate(metrics):
        my = 2.0 + i * 1.12
        add_rect(s7, 7.2, my, 5.4, 0.98, WHITE, BORDER_LIGHT)
        add_rect(s7, 7.2, my, 0.1, 0.98, mcol, rounded=False)
        add_text(s7, 7.45, my + 0.1, 3.1, 0.35, mtitle, font_size=13.5, color=TEXT_DARK, bold=True)
        add_text(s7, 10.55, my + 0.1, 1.9, 0.35, mtime, font_size=12, color=TEXT_MUTED, font_name=FONT_MONO, align=PP_ALIGN.RIGHT)
        add_text(s7, 7.45, my + 0.5, 4.9, 0.35, mspd, font_size=12.5, color=mcol, bold=True, font_name=FONT_MONO)

    add_rect(s7, 7.2, 5.4, 5.4, 1.35, DARK_BG, DARK_BORDER)
    add_text(s7, 7.45, 5.52, 4.9, 0.35, "Theoretical Validation (Amdahl's Law)", font_size=13, color=SKY, bold=True)
    add_text(s7, 7.45, 5.88, 4.9, 0.35, "S(p) = 1 / ((1 - f) + f / p)", font_size=13, color=WHITE, font_name=FONT_MONO, bold=True)
    add_text(s7, 7.45, 6.26, 4.9, 0.35, "✓ 6/6 Async Unit Tests Passing", font_size=11.5, color=EMERALD)

    # =================================================================
    # SLIDE 8: CONCLUSION & Q&A
    # =================================================================
    s8 = prs.slides.add_slide(blank)
    set_bg(s8, DARK_BG)
    add_header(
        s8, "07 • Conclusion & Q&A",
        "Key Contributions & Future Directions",
        "Criteria C.1 & C.3: Summary of achievements and open discussion",
        dark=True, slide_num=8
    )

    add_rect(s8, 0.7, 2.0, 5.8, 4.5, DARK_CARD, DARK_BORDER)
    add_text(s8, 0.95, 2.2, 5.3, 0.4, "Key Engineering Contributions", font_size=17, color=EMERALD, bold=True)
    add_bullets(s8, 0.95, 2.75, 5.3, 3.5, [
        ("Measured Speedup:", "Up to 3.81x (asyncio) and 3.91x (ThreadPool) over sequential execution."),
        ("Hybrid Concurrency:", "Cohesive integration of asyncio, multiprocessing, threads, and Pub/Sub."),
        ("Production Resilience:", "Multi-key API rotation, timeout isolation, DLQ, and smart local fallback."),
        ("Verified Correctness:", "Validated through empirical benchmarks and automated unit testing."),
    ], font_size=13.5, color=TEXT_LIGHT, space_after=12)

    add_rect(s8, 6.8, 2.0, 5.8, 4.5, DARK_CARD, DARK_BORDER)
    add_text(s8, 7.05, 2.2, 5.3, 0.4, "Future Evolution", font_size=17, color=SKY, bold=True)
    add_bullets(s8, 7.05, 2.75, 5.3, 3.5, [
        ("Multi-Node Distribution:", "Deploy specialist agents across distributed worker nodes via Redis Streams or RabbitMQ."),
        ("Autonomous Remediation:", "Trigger policy-approved rollbacks and scaling actions automatically."),
        ("Live Trace Correlation:", "Stream real-time OpenTelemetry spans directly into the specialist swarm."),
    ], font_size=13.5, color=TEXT_LIGHT, space_after=12)

    add_text(
        s8, 0.7, 6.6, 11.9, 0.4,
        "Thank you for your attention — Questions & Discussion.",
        font_size=14, color=SKY, bold=True, align=PP_ALIGN.CENTER
    )

    prs.save(output_path)
    print(f"Presentation saved successfully to: {output_path}")


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(__file__), "CloudSentinel_ISAMM_2026_2027.pptx")
    build_presentation(out)
