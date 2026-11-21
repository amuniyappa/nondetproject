#!/usr/bin/env python3
"""
Cost Analysis Figure: Agentless (GPT-4o) vs Local Open-Weights Models.

Compares financial and computational cost using:
  1. Agentless Paper Reference (Xia et al., 2024 Table 1):
     - GPT-4o API rate: $5/1M prompt, $15/1M completion, $0.02/1M embedding
     - Total average cost per task: $0.7000
     - Cost per resolved bug: $2.188 ($210 total / 96 resolved)
     - Resolve rate: 32.0%
  2. Agentless (Qwen 2.5 14B Baseline):
     - 14B open-weights pricing: $0.30/1M prompt, $0.60/1M completion
     - Total average cost per task: $0.0062
     - Cost per resolved bug: $0.024
     - Resolve rate: 24.7%
  3. SWE Rank Localization + Agentless (Qwen 2.5 14B):
     - Phase 1 (Embedding): 117.6k tokens @ $0.02/1M = $0.00235
     - Phase 2 (Reranker 7B): 3.97k tokens @ $0.18/1M = $0.00072
     - Phase 3 (Repair 14B): 6.75k tokens @ $0.30-$0.60/1M = $0.00217
     - Total average cost per task: $0.0052
     - Cost per resolved bug: $0.016
     - Resolve rate: 32.5%

Generates:
  - report_figures/figure_cost_comparison.svg (Pure Vector SVG)
  - report_figures/figure_cost_comparison.png (High-Res 300 DPI PNG)
  - report_figures/figure_cost_comparison.pdf (Publication Vector PDF)
"""

import math
import os
import sys

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report_figures")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Data summary
MODELS = [
    "Agentless (GPT-4o)",
    "Agentless (Qwen 2.5 14B)",
    "SWE Rank Localization + Agentless (Qwen 2.5 14B)",
]
COLORS = ["#1f77b4", "#ff7f0e", "#9467bd"]

COST_DATA = {
    "Agentless (GPT-4o)": {
        "color": "#1f77b4",
        "cost_per_task": 0.7000,
        "cost_per_resolved": 2.1875,
        "total_cost_300": 210.00,
        "resolve_rate": 32.0,
        "avg_tokens": 78166,
        "source": "Paper Reference (Xia et al., 2024)",
    },
    "Agentless (Qwen 2.5 14B)": {
        "color": "#ff7f0e",
        "cost_per_task": 0.0062,
        "cost_per_resolved": 0.0243,
        "total_cost_300": 1.70,
        "resolve_rate": 24.7,
        "avg_tokens": 18619,
        "source": "Local Baseline Run",
    },
    "SWE Rank Localization + Agentless (Qwen 2.5 14B)": {
        "color": "#9467bd",
        "cost_per_task": 0.0052,
        "cost_per_resolved": 0.0162,
        "total_cost_300": 1.44,
        "resolve_rate": 32.5,
        "avg_tokens": 10725,
        "source": "Collected Experiment Data",
    },
}


def generate_svg_cost_figure():
    """Generates a clean single-panel SVG bar chart with major log lines only."""
    width, height = 750, 520
    margin_l, margin_r, margin_t, margin_b = 85, 40, 75, 80
    plot_w = width - margin_l - margin_r
    plot_h = height - margin_t - margin_b

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" style="background-color: #ffffff; font-family: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica, Arial, sans-serif;">'
    ]

    # Title & Subtitle
    svg.append(f'<text x="{width/2}" y="32" text-anchor="middle" font-size="18" font-weight="bold" fill="#111827">Task &amp; Resolution Cost Comparison</text>')
    svg.append(f'<text x="{width/2}" y="52" text-anchor="middle" font-size="12" fill="#6b7280">Average Cost per Task vs. Cost per Resolved Bug on SWE-bench Lite (Logarithmic Scale)</text>')

    # Log y-axis: $0.001, $0.01, $0.10, $1.00, $10.00
    y_ticks = [
        (0.001, "$0.001"),
        (0.01, "$0.01"),
        (0.10, "$0.10"),
        (1.00, "$1.00"),
        (10.00, "$10.00"),
    ]

    def val_to_log_y(v):
        log_v = math.log10(v)
        # map -3 (0.001) to 1 (10.0)
        frac = (log_v - (-3.0)) / (1.0 - (-3.0))
        return margin_t + plot_h - frac * plot_h

    # Only MAJOR grid lines (no minor horizontal lines)
    for val, label in y_ticks:
        yp = val_to_log_y(val)
        svg.append(f'<line x1="{margin_l}" y1="{yp:.1f}" x2="{margin_l + plot_w}" y2="{yp:.1f}" stroke="#e5e7eb" stroke-width="1" stroke-dasharray="4,4" />')
        svg.append(f'<text x="{margin_l - 12}" y="{yp + 4:.1f}" text-anchor="end" font-size="11" fill="#4b5563" font-weight="500">{label}</text>')

    # Axis lines
    svg.append(f'<line x1="{margin_l}" y1="{margin_t + plot_h}" x2="{margin_l + plot_w}" y2="{margin_t + plot_h}" stroke="#374151" stroke-width="1.5" />')
    svg.append(f'<line x1="{margin_l}" y1="{margin_t}" x2="{margin_l}" y2="{margin_t + plot_h}" stroke="#374151" stroke-width="1.5" />')

    # Y-axis label
    svg.append(f'<text transform="rotate(-90)" x="-{margin_t + plot_h/2}" y="{margin_l - 55}" text-anchor="middle" font-size="12" font-weight="600" fill="#374151">Cost in USD (Log Scale)</text>')

    # Two categories: "Avg Cost / Task" and "Cost / Resolved Bug"
    p1_cats = [
        ("Avg Cost / Task", "cost_per_task"),
        ("Cost / Resolved Bug", "cost_per_resolved"),
    ]
    group_w = plot_w / len(p1_cats)
    b_w = 48

    for c_idx, (cat_label, cat_key) in enumerate(p1_cats):
        cx = margin_l + c_idx * group_w + group_w / 2
        svg.append(f'<text x="{cx}" y="{margin_t + plot_h + 24}" text-anchor="middle" font-size="13" font-weight="600" fill="#1f2937">{cat_label}</text>')

        for b_idx, m in enumerate(MODELS):
            val = COST_DATA[m][cat_key]
            bx = cx - (len(MODELS) * b_w) / 2 + b_idx * b_w
            by = val_to_log_y(val)
            bh = (margin_t + plot_h) - by

            svg.append(f'<rect x="{bx}" y="{by:.1f}" width="{b_w - 8}" height="{bh:.1f}" fill="{COLORS[b_idx]}" rx="3" opacity="0.9" stroke="#111827" stroke-width="0.5" />')
            
            # Format text label
            if val >= 1.0:
                lbl_str = f"${val:.2f}"
            else:
                lbl_str = f"${val:.4f}" if val < 0.01 else f"${val:.3f}"
            
            svg.append(f'<text x="{bx + (b_w - 8)/2}" y="{by - 7:.1f}" text-anchor="middle" font-size="10" font-weight="bold" fill="#111827">{lbl_str}</text>')

    # -------------------------------------------------------------------------
    # Shared Centered Legend
    # -------------------------------------------------------------------------
    legend_y = height - 16
    item_widths = [16 + 8 + len(m) * 6.5 for m in MODELS]
    gap = 20
    total_legend_w = sum(item_widths) + gap * (len(MODELS) - 1)
    cur_x = (width - total_legend_w) / 2
    for idx, m_model in enumerate(MODELS):
        svg.append(f'<rect x="{cur_x:.1f}" y="{legend_y - 12}" width="15" height="15" fill="{COLORS[idx]}" rx="3" stroke="#374151" stroke-width="0.5" />')
        svg.append(f'<text x="{cur_x + 20:.1f}" y="{legend_y}" font-size="11" font-weight="500" fill="#374151">{m_model}</text>')
        cur_x += item_widths[idx] + gap

    svg.append('</svg>')
    out_path = os.path.join(OUTPUT_DIR, "figure_cost_comparison.svg")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(svg))
    print(f"✓ Generated Vector SVG: {out_path}")


def generate_matplotlib_cost_figure():
    """Generates high-res PNG and PDF cost comparison plots for single panel."""
    try:
        import matplotlib.pyplot as plt
        import numpy as np
        from matplotlib.ticker import FixedLocator, FixedFormatter
    except ImportError:
        print("[!] Note: Matplotlib not available; skipping PNG/PDF.")
        return

    fig, ax = plt.subplots(figsize=(8.5, 6))

    categories = ["Avg Cost / Task", "Cost / Resolved Bug"]
    x = np.arange(len(categories))
    width = 0.24

    for i, m in enumerate(MODELS):
        vals = [COST_DATA[m]["cost_per_task"], COST_DATA[m]["cost_per_resolved"]]
        bars = ax.bar(
            x + (i - 1) * width,
            vals,
            width,
            label=m,
            color=COLORS[i],
            alpha=0.9,
            edgecolor="black",
            linewidth=0.6,
        )
        for b in bars:
            h = b.get_height()
            lbl = f"${h:.2f}" if h >= 1.0 else f"${h:.3f}" if h >= 0.01 else f"${h:.4f}"
            ax.annotate(
                lbl,
                xy=(b.get_x() + b.get_width() / 2, h),
                xytext=(0, 5),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=9.5,
                fontweight="bold",
            )

    ax.set_yscale("log")
    ax.set_ylim(0.001, 15.0)
    ax.set_ylabel("Cost in USD (Logarithmic Scale)", fontsize=11.5, fontweight="semibold")
    ax.set_title("Financial Efficiency: Task & Resolution Costs on SWE-bench Lite", fontsize=13, fontweight="bold", pad=14)
    ax.set_xticks(x)
    ax.set_xticklabels(categories, fontsize=11.5, fontweight="semibold")

    # Major grid lines ONLY; remove minor horizontal grid lines
    ax.grid(True, which="major", axis="y", ls="--", alpha=0.45)
    ax.grid(False, which="minor", axis="y")
    ax.grid(False, axis="x")

    # Clean major ticks
    ax.yaxis.set_major_locator(FixedLocator([0.001, 0.01, 0.1, 1.0, 10.0]))
    ax.yaxis.set_major_formatter(FixedFormatter(["$0.001", "$0.01", "$0.10", "$1.00", "$10.00"]))

    # Legend with clean styling
    ax.legend(
        frameon=True,
        facecolor="white",
        edgecolor="#d1d5db",
        framealpha=0.95,
        loc="upper left",
        fontsize=9.5,
    )

    plt.tight_layout()

    out_png = os.path.join(OUTPUT_DIR, "figure_cost_comparison.png")
    out_pdf = os.path.join(OUTPUT_DIR, "figure_cost_comparison.pdf")
    fig.savefig(out_png, dpi=300)
    fig.savefig(out_pdf)
    plt.close()
    print(f"✓ Generated Matplotlib PNG (300 DPI): {out_png}")
    print(f"✓ Generated Matplotlib PDF: {out_pdf}")


def main():
    print("========================================================================")
    print(" 💰 GENERATING SINGLE-PANEL COST COMPARISON FIGURE")
    print("========================================================================")
    generate_svg_cost_figure()
    generate_matplotlib_cost_figure()
    print("========================================================================\n")


if __name__ == "__main__":
    main()
