#!/usr/bin/env python3
"""
Progress Report Plot Generator: Agentless vs Local Qwen vs SWErank Oracle.

Generates 4 publication-quality figures:
  1. figure1_paper_metrics_comparison (Bar chart of Agentless Paper metrics)
  2. figure2_localization_to_repair_funnel (Funnel from File FL -> Func FL -> Line FL -> Resolve)
  3. figure3_efficiency_tokens_latency (Tokens & Latency trade-offs)
  4. figure4_synergy_and_coverage (Venn/Overlap breakdown of unique resolved tasks)

Outputs:
  - High-res PNG & PDF (if matplotlib is installed)
  - Pure vector SVG files (always works, zero external dependencies)
"""

import os
import sys

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report_figures")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# -----------------------------------------------------------------------------
# Data from Experiments & Agentless Paper (Xia et al., 2024 Table 1)
# -----------------------------------------------------------------------------
DATA = {
    "Agentless (GPT-4o)": {
        "color": "#1f77b4",  # Blue (1st)
        "resolve_rate": 32.0,
        "file_fl": 69.7,
        "func_fl": 52.0,
        "line_fl": 35.3,
        "valid_diff": 70.0,
        "tokens_per_task": 78166,
        "cost_per_task": 0.70,
        "latency_s": 180.0,
        "resolved_count": 96,
        "total_tasks": 300,
    },
    "Agentless (Qwen 2.5 14B)": {
        "color": "#ff7f0e",  # Orange (2nd)
        "resolve_rate": 24.7,
        "file_fl": 52.3,
        "func_fl": 45.0,
        "line_fl": 34.7,
        "valid_diff": 61.7,
        "tokens_per_task": 18619,
        "cost_per_task": 0.00,
        "latency_s": 201.8,
        "resolved_count": 74,
        "total_tasks": 300,
    },
    "SWErank Oracle + Qwen 14B": {
        "color": "#2ca02c",  # Green (3rd)
        "resolve_rate": 38.7,
        "file_fl": 100.0,
        "func_fl": 100.0,
        "line_fl": 90.9,
        "valid_diff": 64.7,
        "tokens_per_task": 3500,
        "cost_per_task": 0.00,
        "latency_s": 64.0,
        "resolved_count": 116,
        "total_tasks": 300,
    },
    "SWERankEmbed-Large + SWERankLLM-Small": {
        "color": "#9467bd",  # Purple (4th)
        "resolve_rate": 32.5,
        "file_fl": 74.5,
        "func_fl": 79.2,
        "line_fl": 90.9,
        "valid_diff": 73.4,
        "tokens_per_task": 10696,
        "cost_per_task": 0.00,
        "latency_s": 42.3,
        "resolved_count": 89,
        "total_tasks": 274,
    },
}

SYNERGY_DATA = {
    "Both Resolved": 58,
    "SWErank Oracle Only": 58,
    "Agentless Qwen Only": 16,
    "Neither Resolved": 168,
    "Union Solved": 132,
    "Total": 300,
}


def generate_svg_figure1(include_oracle: bool = True):
    """Generates Figure 1: Paper Metrics Comparison Bar Chart in SVG."""
    width, height = 980, 470
    margin_l, margin_r, margin_t, margin_b = 80, 40, 35, 85
    plot_w = width - margin_l - margin_r
    plot_h = height - margin_t - margin_b

    metrics = [
        ("File\n(File@1)", "file_fl"),
        ("Function\n(Function@5)", "func_fl"),
        ("Line\n(Line Overlap)", "line_fl"),
        ("Resolve Rate\n(% Resolved)", "resolve_rate"),
    ]
    if include_oracle:
        models = list(DATA.keys())
        out_filename = "figure1_paper_metrics_comparison.svg"
        bar_w = 40
    else:
        models = [m for m in DATA.keys() if "Oracle" not in m]
        out_filename = "figure1_no_oracle.svg"
        bar_w = 46

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" style="background-color: #ffffff; font-family: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica, Arial, sans-serif;">'
    ]

    # Gridlines (0 to 100 in steps of 20)
    for y_val in range(0, 101, 20):
        y_pos = margin_t + plot_h - (y_val / 100.0) * plot_h
        svg.append(f'<line x1="{margin_l}" y1="{y_pos}" x2="{width - margin_r}" y2="{y_pos}" stroke="#e5e7eb" stroke-width="1" />')
        svg.append(f'<text x="{margin_l - 12}" y="{y_pos + 4}" text-anchor="end" font-size="12" fill="#6b7280">{y_val}%</text>')

    # Axes
    svg.append(f'<line x1="{margin_l}" y1="{margin_t + plot_h}" x2="{width - margin_r}" y2="{margin_t + plot_h}" stroke="#374151" stroke-width="2" />')
    svg.append(f'<line x1="{margin_l}" y1="{margin_t}" x2="{margin_l}" y2="{margin_t + plot_h}" stroke="#374151" stroke-width="2" />')

    # Bars
    group_w = plot_w / len(metrics)
    colors = [DATA[m]["color"] for m in models]
    bar_inner_w = bar_w - 6 if include_oracle else bar_w - 8

    for m_idx, (m_name, m_key) in enumerate(metrics):
        group_cx = margin_l + m_idx * group_w + group_w / 2
        parts = m_name.split("\n")
        if len(parts) == 2:
            svg.append(f'<text x="{group_cx}" y="{margin_t + plot_h + 20}" text-anchor="middle" font-size="13" font-weight="600" fill="#1f2937">{parts[0]}</text>')
            svg.append(f'<text x="{group_cx}" y="{margin_t + plot_h + 36}" text-anchor="middle" font-size="11" font-weight="500" fill="#6b7280">{parts[1]}</text>')
        else:
            svg.append(f'<text x="{group_cx}" y="{margin_t + plot_h + 28}" text-anchor="middle" font-size="13" font-weight="600" fill="#1f2937">{m_name}</text>')

        for b_idx, m_model in enumerate(models):
            val = DATA[m_model].get(m_key)
            bx = group_cx - (len(models) * bar_w) / 2 + b_idx * bar_w

            if val is not None and val > 0:
                bar_h = (val / 100.0) * plot_h
                by = margin_t + plot_h - bar_h
                svg.append(f'<rect x="{bx}" y="{by}" width="{bar_inner_w}" height="{bar_h}" fill="{colors[b_idx]}" rx="4" opacity="0.9" />')
                svg.append(f'<text x="{bx + bar_inner_w/2}" y="{by - 6}" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#374151">{val:.1f}%</text>')
            else:
                svg.append(f'<line x1="{bx + 6}" y1="{margin_t + plot_h}" x2="{bx + bar_inner_w - 6}" y2="{margin_t + plot_h}" stroke="#d1d5db" stroke-width="2" />')
                svg.append(f'<text x="{bx + bar_inner_w/2}" y="{margin_t + plot_h - 6}" text-anchor="middle" font-size="11" font-weight="500" fill="#9ca3af">—</text>')

    # Legend at bottom (dynamically spaced and centered)
    legend_y = height - 16
    item_widths = [16 + 8 + len(m) * 6.7 for m in models]
    gap = 26 if not include_oracle else 22
    total_legend_w = sum(item_widths) + gap * (len(models) - 1)
    cur_x = (width - total_legend_w) / 2
    for idx, m_model in enumerate(models):
        svg.append(f'<rect x="{cur_x:.1f}" y="{legend_y - 12}" width="16" height="16" fill="{colors[idx]}" rx="3" />')
        svg.append(f'<text x="{cur_x + 22:.1f}" y="{legend_y}" font-size="11.5" font-weight="500" fill="#374151">{m_model}</text>')
        cur_x += item_widths[idx] + gap

    svg.append('</svg>')
    out_path = os.path.join(OUTPUT_DIR, out_filename)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(svg))
    print(f"✓ Generated SVG: {out_path}")

    if not include_oracle:
        # Also write figure1_paper_metrics_no_oracle.svg for compatibility
        compat_path = os.path.join(OUTPUT_DIR, "figure1_paper_metrics_no_oracle.svg")
        with open(compat_path, "w", encoding="utf-8") as f:
            f.write("\n".join(svg))


def generate_svg_figure2():
    """Generates Figure 2: Localization to Repair Funnel in SVG."""
    width, height = 900, 500
    margin_l, margin_r, margin_t, margin_b = 90, 40, 70, 90
    plot_w = width - margin_l - margin_r
    plot_h = height - margin_t - margin_b

    stages = [
        ("1. File FL", "file_fl"),
        ("2. Function FL", "func_fl"),
        ("3. Line FL", "line_fl"),
        ("4. Valid Diff", "valid_diff"),
        ("5. Resolved", "resolve_rate"),
    ]
    models = [m for m in DATA.keys() if DATA[m].get("resolve_rate") is not None]

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" style="background-color: #ffffff; font-family: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica, Arial, sans-serif;">'
    ]

    svg.append(f'<text x="{width/2}" y="32" text-anchor="middle" font-size="20" font-weight="bold" fill="#111827">Figure 2: The Localization-to-Repair Conversion Funnel</text>')
    svg.append(f'<text x="{width/2}" y="52" text-anchor="middle" font-size="13" fill="#6b7280">Tracking pipeline attrition across File, Function, Line, Diff Generation, and Final Resolution</text>')

    # Gridlines
    for y_val in range(0, 101, 20):
        y_pos = margin_t + plot_h - (y_val / 100.0) * plot_h
        svg.append(f'<line x1="{margin_l}" y1="{y_pos}" x2="{width - margin_r}" y2="{y_pos}" stroke="#e5e7eb" stroke-width="1" />')
        svg.append(f'<text x="{margin_l - 12}" y="{y_pos + 4}" text-anchor="end" font-size="12" fill="#6b7280">{y_val}%</text>')

    # Lines & Dots
    step_x = plot_w / (len(stages) - 1)
    for m_idx, m_model in enumerate(models):
        pts = []
        color = DATA[m_model]["color"]
        for s_idx, (_, s_key) in enumerate(stages):
            val = DATA[m_model][s_key]
            px = margin_l + s_idx * step_x
            py = margin_t + plot_h - (val / 100.0) * plot_h
            pts.append((px, py, val))

        # Draw line path
        path_str = f"M {pts[0][0]} {pts[0][1]}"
        for pt in pts[1:]:
            path_str += f" L {pt[0]} {pt[1]}"
        svg.append(f'<path d="{path_str}" fill="none" stroke="{color}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" />')

        # Draw dots & labels
        for px, py, val in pts:
            svg.append(f'<circle cx="{px}" cy="{py}" r="6" fill="#ffffff" stroke="{color}" stroke-width="3" />')
            y_offset = -12 if m_idx != 1 else 16
            svg.append(f'<text x="{px}" y="{py + y_offset}" text-anchor="middle" font-size="11" font-weight="bold" fill="{color}">{val:.1f}%</text>')

    # X-labels
    for s_idx, (s_name, _) in enumerate(stages):
        px = margin_l + s_idx * step_x
        svg.append(f'<text x="{px}" y="{margin_t + plot_h + 28}" text-anchor="middle" font-size="13" font-weight="600" fill="#1f2937">{s_name}</text>')

    # Legend
    legend_y = height - 25
    legend_start_x = width / 2 - 320
    for idx, m_model in enumerate(models):
        lx = legend_start_x + idx * 220
        svg.append(f'<circle cx="{lx + 8}" cy="{legend_y - 4}" r="6" fill="{DATA[m_model]["color"]}" />')
        svg.append(f'<text x="{lx + 22}" y="{legend_y}" font-size="12" font-weight="500" fill="#374151">{m_model}</text>')

    svg.append('</svg>')
    out_path = os.path.join(OUTPUT_DIR, "figure2_localization_to_repair_funnel.svg")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(svg))
    print(f"✓ Generated SVG: {out_path}")


def generate_svg_figure3():
    """Generates Figure 3: Computational Efficiency & Token Consumption Comparison."""
    width, height = 900, 500
    margin_l, margin_r, margin_t, margin_b = 90, 40, 70, 90
    plot_w = width - margin_l - margin_r
    plot_h = height - margin_t - margin_b

    models = [m for m in DATA.keys() if DATA[m].get("tokens_per_task") is not None]

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" style="background-color: #ffffff; font-family: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica, Arial, sans-serif;">'
    ]

    svg.append(f'<text x="{width/2}" y="32" text-anchor="middle" font-size="20" font-weight="bold" fill="#111827">Figure 3: Efficiency &amp; Cost vs. Resolve Rate Trade-off</text>')
    svg.append(f'<text x="{width/2}" y="52" text-anchor="middle" font-size="13" fill="#6b7280">Comparing Average Tokens per Task, Task Latency, and Final Resolve Rate</text>')

    # Two panel plot: Left = Tokens per Task (Bar), Right = Latency vs Resolve (Scatter)
    panel_w = (plot_w - 60) / 2
    p1_l = margin_l
    p2_l = margin_l + panel_w + 60

    # Panel 1: Tokens consumed
    svg.append(f'<text x="{p1_l + panel_w/2}" y="{margin_t - 15}" text-anchor="middle" font-size="14" font-weight="bold" fill="#374151">Average Tokens per Task (Log Scale)</text>')
    max_tok = 90000
    for y_v, lbl in [(0, "0"), (20000, "20k"), (40000, "40k"), (60000, "60k"), (80000, "80k")]:
        yp = margin_t + plot_h - (y_v / max_tok) * plot_h
        svg.append(f'<line x1="{p1_l}" y1="{yp}" x2="{p1_l + panel_w}" y2="{yp}" stroke="#e5e7eb" stroke-width="1" />')
        svg.append(f'<text x="{p1_l - 10}" y="{yp + 4}" text-anchor="end" font-size="11" fill="#6b7280">{lbl}</text>')

    svg.append(f'<line x1="{p1_l}" y1="{margin_t + plot_h}" x2="{p1_l + panel_w}" y2="{margin_t + plot_h}" stroke="#374151" stroke-width="2" />')

    bar_bw = panel_w / len(models)
    for idx, m_model in enumerate(models):
        tok = DATA[m_model]["tokens_per_task"]
        bh = (tok / max_tok) * plot_h
        bx = p1_l + idx * bar_bw + 15
        by = margin_t + plot_h - bh
        svg.append(f'<rect x="{bx}" y="{by}" width="{bar_bw - 30}" height="{bh}" fill="{DATA[m_model]["color"]}" rx="4" />')
        svg.append(f'<text x="{bx + (bar_bw - 30)/2}" y="{by - 6}" text-anchor="middle" font-size="11" font-weight="bold" fill="#374151">{tok:,}</text>')
        # Label below
        short_name = m_model.split()[0] + (" (Oracle)" if "Oracle" in m_model else " (Paper)" if "Paper" in m_model else " (Qwen)")
        svg.append(f'<text x="{bx + (bar_bw - 30)/2}" y="{margin_t + plot_h + 20}" text-anchor="middle" font-size="11" fill="#4b5563">{short_name}</text>')

    # Panel 2: Latency (X) vs Resolve Rate (Y)
    svg.append(f'<text x="{p2_l + panel_w/2}" y="{margin_t - 15}" text-anchor="middle" font-size="14" font-weight="bold" fill="#374151">Latency (s) vs. Resolve Rate (%)</text>')
    for y_val in range(10, 51, 10):
        yp = margin_t + plot_h - ((y_val - 10) / 40.0) * plot_h
        svg.append(f'<line x1="{p2_l}" y1="{yp}" x2="{p2_l + panel_w}" y2="{yp}" stroke="#e5e7eb" stroke-width="1" />')
        svg.append(f'<text x="{p2_l - 10}" y="{yp + 4}" text-anchor="end" font-size="11" fill="#6b7280">{y_val}%</text>')

    svg.append(f'<line x1="{p2_l}" y1="{margin_t + plot_h}" x2="{p2_l + panel_w}" y2="{margin_t + plot_h}" stroke="#374151" stroke-width="2" />')

    for x_sec in [50, 100, 150, 200]:
        xp = p2_l + ((x_sec - 40) / 180.0) * panel_w
        svg.append(f'<line x1="{xp}" y1="{margin_t}" x2="{xp}" y2="{margin_t + plot_h}" stroke="#f3f4f6" stroke-width="1" />')
        svg.append(f'<text x="{xp}" y="{margin_t + plot_h + 20}" text-anchor="middle" font-size="11" fill="#6b7280">{x_sec}s</text>')

    # Scatter points
    for m_model in models:
        lat = DATA[m_model]["latency_s"]
        res = DATA[m_model]["resolve_rate"]
        color = DATA[m_model]["color"]

        xp = p2_l + ((lat - 40) / 180.0) * panel_w
        yp = margin_t + plot_h - ((res - 10) / 40.0) * plot_h

        svg.append(f'<circle cx="{xp}" cy="{yp}" r="10" fill="{color}" stroke="#ffffff" stroke-width="2" />')
        svg.append(f'<text x="{xp}" y="{yp - 14}" text-anchor="middle" font-size="12" font-weight="bold" fill="{color}">{res:.1f}%</text>')

    # Legend
    legend_y = height - 18
    legend_start_x = width / 2 - 320
    for idx, m_model in enumerate(models):
        lx = legend_start_x + idx * 220
        svg.append(f'<rect x="{lx}" y="{legend_y - 12}" width="14" height="14" fill="{DATA[m_model]["color"]}" rx="3" />')
        svg.append(f'<text x="{lx + 20}" y="{legend_y}" font-size="11" font-weight="500" fill="#374151">{m_model}</text>')

    svg.append('</svg>')
    out_path = os.path.join(OUTPUT_DIR, "figure3_efficiency_tokens_latency.svg")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(svg))
    print(f"✓ Generated SVG: {out_path}")


def generate_svg_figure4():
    """Generates Figure 4: Synergy & Venn Overlap Breakdown."""
    width, height = 900, 480
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" style="background-color: #ffffff; font-family: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica, Arial, sans-serif;">'
    ]

    svg.append(f'<text x="{width/2}" y="32" text-anchor="middle" font-size="20" font-weight="bold" fill="#111827">Figure 4: Synergy &amp; Solution Disjoint Analysis on SWE-bench Lite</text>')
    svg.append(f'<text x="{width/2}" y="52" text-anchor="middle" font-size="13" fill="#6b7280">Comparing Bug Coverage Overlap Between Local Agentless and SWErank Oracle (300 Tasks)</text>')

    # Left: Venn representation / Bar representation
    # Stacked summary bar
    bar_x = 120
    bar_y = 110
    bar_w = 660
    bar_h = 42

    total = 300
    w_both = (SYNERGY_DATA["Both Resolved"] / total) * bar_w
    w_oracle = (SYNERGY_DATA["SWErank Oracle Only"] / total) * bar_w
    w_agentless = (SYNERGY_DATA["Agentless Qwen Only"] / total) * bar_w
    w_neither = (SYNERGY_DATA["Neither Resolved"] / total) * bar_w

    # Rectangles
    cx = bar_x
    svg.append(f'<rect x="{cx}" y="{bar_y}" width="{w_both}" height="{bar_h}" fill="#2563eb" rx="4" />')
    svg.append(f'<text x="{cx + w_both/2}" y="{bar_y + 26}" text-anchor="middle" font-size="13" font-weight="bold" fill="#ffffff">Both ({SYNERGY_DATA["Both Resolved"]})</text>')
    cx += w_both

    svg.append(f'<rect x="{cx}" y="{bar_y}" width="{w_oracle}" height="{bar_h}" fill="#16a34a" />')
    svg.append(f'<text x="{cx + w_oracle/2}" y="{bar_y + 26}" text-anchor="middle" font-size="13" font-weight="bold" fill="#ffffff">Oracle Only ({SYNERGY_DATA["SWErank Oracle Only"]})</text>')
    cx += w_oracle

    svg.append(f'<rect x="{cx}" y="{bar_y}" width="{w_agentless}" height="{bar_h}" fill="#ea580c" />')
    svg.append(f'<text x="{cx + w_agentless/2}" y="{bar_y + 26}" text-anchor="middle" font-size="11" font-weight="bold" fill="#ffffff">Qwen ({SYNERGY_DATA["Agentless Qwen Only"]})</text>')
    cx += w_agentless

    svg.append(f'<rect x="{cx}" y="{bar_y}" width="{w_neither}" height="{bar_h}" fill="#9ca3af" rx="4" />')
    svg.append(f'<text x="{cx + w_neither/2}" y="{bar_y + 26}" text-anchor="middle" font-size="13" font-weight="bold" fill="#ffffff">Neither Resolved ({SYNERGY_DATA["Neither Resolved"]})</text>')

    # Callout Cards below
    cards = [
        ("Combined Solved Pool", f"{SYNERGY_DATA['Union Solved']} / 300 (44.0%)", "Union of problems solved by at least one method", "#1e3a8a", "#dbeafe"),
        ("Oracle Unique Fixes", f"{SYNERGY_DATA['SWErank Oracle Only']} tasks (19.3%)", "Bugs solved exclusively with perfect localization", "#14532d", "#dcfce7"),
        ("Agentless Unique Fixes", f"{SYNERGY_DATA['Agentless Qwen Only']} tasks (5.3%)", "Global constants & module-level edits outside functions", "#7c2d12", "#ffedd5"),
    ]

    card_y = 200
    card_w = 210
    card_gap = 18
    start_cx = (width - (3 * card_w + 2 * card_gap)) / 2

    for c_idx, (title, stat, desc, border_c, bg_c) in enumerate(cards):
        c_x = start_cx + c_idx * (card_w + card_gap)
        svg.append(f'<rect x="{c_x}" y="{card_y}" width="{card_w}" height="180" fill="{bg_c}" stroke="{border_c}" stroke-width="1.5" rx="8" />')
        svg.append(f'<text x="{c_x + card_w/2}" y="{card_y + 35}" text-anchor="middle" font-size="13" font-weight="bold" fill="{border_c}">{title}</text>')
        svg.append(f'<text x="{c_x + card_w/2}" y="{card_y + 80}" text-anchor="middle" font-size="20" font-weight="extrabold" fill="{border_c}">{stat}</text>')

        # Wrap description
        words = desc.split()
        line1 = " ".join(words[:4])
        line2 = " ".join(words[4:])
        svg.append(f'<text x="{c_x + card_w/2}" y="{card_y + 120}" text-anchor="middle" font-size="11" fill="#4b5563">{line1}</text>')
        if line2:
            svg.append(f'<text x="{c_x + card_w/2}" y="{card_y + 138}" text-anchor="middle" font-size="11" fill="#4b5563">{line2}</text>')

    svg.append('</svg>')
    out_path = os.path.join(OUTPUT_DIR, "figure4_synergy_and_coverage.svg")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(svg))
    print(f"✓ Generated SVG: {out_path}")


def try_generate_matplotlib_plots():
    """Generates PNG and PDF plots if matplotlib is available."""
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ImportError:
        print("\n[!] Note: 'matplotlib' is not installed in the current environment.")
        print("    SVG figures have been generated directly with zero dependencies in 'report_figures/'.")
        print("    You can run this script on any machine with matplotlib to also generate PNG/PDF figures.\n")
        return

    print("Generating Matplotlib PNG and PDF plots...")
    # Matplotlib generation code
    categories = ["File FL", "Function FL", "Line FL", "Resolve Rate"]
    models = [m for m in DATA.keys() if DATA[m].get("tokens_per_task") is not None]

    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(len(categories))
    width = 0.25

    for i, model in enumerate(models):
        vals = [DATA[model]["file_fl"], DATA[model]["func_fl"], DATA[model]["line_fl"], DATA[model]["resolve_rate"]]
        ax.bar(x + (i - 1) * width, vals, width, label=model, color=DATA[model]["color"])

    ax.set_ylabel("Accuracy / Rate (%)")
    ax.set_title("Figure 1: Benchmark Metrics Comparison on SWE-bench Lite")
    ax.set_xticks(x)
    ax.set_xticklabels(categories)
    ax.legend(loc="upper right")
    ax.set_ylim(0, 110)
    plt.tight_layout()
    fig.savefig(os.path.join(OUTPUT_DIR, "figure1_paper_metrics_comparison.png"), dpi=300)
    fig.savefig(os.path.join(OUTPUT_DIR, "figure1_paper_metrics_comparison.pdf"))
    plt.close()

    # Generate Figure 1 (No Oracle) in Matplotlib
    models_no_oracle = [m for m in DATA.keys() if "Oracle" not in m]
    fig_no, ax_no = plt.subplots(figsize=(10.5, 6))
    x_no = np.arange(len(categories))
    w_no = 0.24

    for i, model in enumerate(models_no_oracle):
        vals = [DATA[model]["file_fl"], DATA[model]["func_fl"], DATA[model]["line_fl"], DATA[model]["resolve_rate"]]
        bars = ax_no.bar(x_no + (i - 1) * w_no, vals, w_no, label=model, color=DATA[model]["color"], alpha=0.9, edgecolor="black", linewidth=0.5)
        for b in bars:
            h = b.get_height()
            if not np.isnan(h) and h > 0:
                ax_no.annotate(f"{h:.1f}%", xy=(b.get_x() + b.get_width() / 2, h), xytext=(0, 3), textcoords="offset points", ha="center", va="bottom", fontsize=10, fontweight="bold")

    ax_no.set_ylabel("Accuracy / Rate (%)")
    ax_no.set_title("Figure 1: Benchmark Metrics Comparison (Agentless vs SWERank Pipeline)", fontsize=13, fontweight="bold", pad=12)
    ax_no.set_xticks(x_no)
    ax_no.set_xticklabels(["File\n(File@1)", "Function\n(Function@5)", "Line\n(Line Overlap)", "Resolve Rate\n(% Resolved)"], fontweight="semibold")
    ax_no.legend(loc="upper right", frameon=True, facecolor="white", framealpha=0.9)
    ax_no.set_ylim(0, 110)
    plt.tight_layout()
    fig_no.savefig(os.path.join(OUTPUT_DIR, "figure1_no_oracle.png"), dpi=300)
    fig_no.savefig(os.path.join(OUTPUT_DIR, "figure1_no_oracle.pdf"))
    plt.close()
    print("✓ Saved Matplotlib PNG and PDF (with & without Oracle) to report_figures/")


def main():
    print("========================================================================")
    print(" 🎨 GENERATING PROGRESS REPORT FIGURES")
    print("========================================================================")
    generate_svg_figure1(include_oracle=True)
    generate_svg_figure1(include_oracle=False)
    generate_svg_figure2()
    generate_svg_figure3()
    generate_svg_figure4()
    try_generate_matplotlib_plots()
    print("========================================================================")
    print(f" All report figures generated successfully in: {OUTPUT_DIR}")
    print("========================================================================\n")


if __name__ == "__main__":
    main()

