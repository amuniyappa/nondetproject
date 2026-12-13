#!/usr/bin/env python3
"""
Generate crisp publication-grade PDF + PNG preview figures for the ACM sigconf paper
in paperfiles/overleaf_project/figures/.
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
from matplotlib.ticker import FixedLocator, FixedFormatter

OUT_DIR = "/home/qazer/NonDetSWProject/paperfiles/overleaf_project/figures"
os.makedirs(OUT_DIR, exist_ok=True)

# Clean academic palette (distinct, colorblind-safe, high-contrast in B&W print)
C_TEAL = "#005F86"      # Agentless (GPT-4o)
C_CHARCOAL = "#333F48"  # Agentless (Qwen 14B)
C_ORANGE = "#BF5700"    # SWERank + Agentless (Ours)
C_OLIVE = "#6B8E23"     # Oracle Upper Bound
C_AMBER = "#E08E26"     # mini-swe-agent / accent
C_SLATE = "#9CADB7"

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Helvetica"]
plt.rcParams["axes.linewidth"] = 1.0


def make_fig1_architecture():
    """Two-row horizontal pipeline diagram contrasting Agentless FL vs SWERank + Agentless."""
    fig, ax = plt.subplots(figsize=(10.5, 3.8), dpi=300)
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 3.8)
    ax.axis("off")

    def draw_box(x, y, w, h, title, body, fc, ec, title_c="#111827", lw=1.3):
        rect = patches.FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.06,rounding_size=0.1",
            facecolor=fc, edgecolor=ec, linewidth=lw
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 0.24, title, ha="center", va="top",
                fontsize=9.2, fontweight="bold", color=title_c)
        ax.text(x + w / 2, y + h / 2 - 0.14, body, ha="center", va="center",
                fontsize=7.9, color="#1F2937", linespacing=1.25)

    def draw_arrow(x1, y1, x2, y2, col="#4B5563"):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25",
                                    color=col, lw=1.5))

    # Row 1 Label: Standard Agentless
    ax.text(0.1, 3.48, "(a) Standard Agentless Baseline (Skeleton Heuristic)",
            fontsize=9.5, fontweight="bold", color=C_CHARCOAL)
    draw_box(0.15, 2.15, 2.05, 1.12, "1. File Guessing", "Prompts LLM with\nrepo tree paths only\n(no function bodies)", "#F3F4F6", C_CHARCOAL)
    draw_arrow(2.26, 2.71, 2.66, 2.71, C_CHARCOAL)
    draw_box(2.72, 2.15, 2.15, 1.12, "2. Skeletonization", "Strips function bodies\nto '...' via libcst;\nTop-3 file cutoff", "#FEE2E2", "#B91C1C", "#991B1B")
    draw_arrow(4.93, 2.71, 5.33, 2.71, C_CHARCOAL)
    draw_box(5.39, 2.15, 2.25, 1.12, "3. Line Localization", "Samples suspicious\nline intervals from\nsurviving skeletons", "#F3F4F6", C_CHARCOAL)
    draw_arrow(7.70, 2.71, 8.10, 2.71, C_CHARCOAL)
    draw_box(8.16, 2.15, 2.18, 1.12, "4. Repair (Qwen 14B)", "Search/Replace diff;\nFile@1: 52.3%\nResolve: 24.7%", "#E5E7EB", C_CHARCOAL)

    # Row 2 Label: Our SWERank + Agentless Pipeline
    ax.text(0.1, 1.62, "(b) Proposed Local Pipeline (SWERank Retrieve-and-Rerank + Agentless Repair)",
            fontsize=9.5, fontweight="bold", color=C_ORANGE)
    draw_box(0.15, 0.25, 2.35, 1.15, "Phase 1: Dense Retrieval", "SWERankEmbed-Large (7B Q8)\nFull-body function index;\ncosine search (File@5: 93.1%)", "#E0F2FE", C_TEAL, C_TEAL)
    draw_arrow(2.56, 0.82, 2.96, 0.82, C_ORANGE)
    draw_box(3.02, 0.25, 2.55, 1.15, "Phase 2: Listwise Rerank", "SweRankLLM-Small (7B Q8)\nCross-attention over Top-20 bodies\n(+9.5% Func@1; 1.9s latency)", "#FFF4EB", C_ORANGE, C_ORANGE)
    draw_arrow(5.63, 0.82, 6.03, 0.82, C_ORANGE)
    draw_box(6.09, 0.25, 2.00, 1.15, "Targeted Context", "Exact Top-K full\nimplementations passed\ndirectly to repair", "#F3F4F6", C_CHARCOAL, C_CHARCOAL)
    draw_arrow(8.15, 0.82, 8.55, 0.82, C_ORANGE)
    draw_box(8.61, 0.25, 1.75, 1.15, "Phase 3: Repair", "Qwen 2.5 14B\nFile@1: 74.5%\nResolve: 32.5%", "#ECFDF5", "#047857", "#065F46")

    plt.tight_layout(pad=0.2)
    fig.savefig(os.path.join(OUT_DIR, "fig1_architecture.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT_DIR, "fig1_architecture.png"), dpi=220, bbox_inches="tight")
    plt.close(fig)


def make_fig2_main_results():
    """Grouped bar chart of File@1, Function@5, Resolve Rate across all 4 systems."""
    metrics = ["File@1\nLocalization", "Function@5\nLocalization", "End-to-End\nResolve Rate"]
    series = [
        ("Agentless (GPT-4o)", [69.7, 52.0, 32.0], C_TEAL, None),
        ("Agentless (Qwen 14B)", [52.3, 45.0, 24.7], C_CHARCOAL, None),
        ("SWERank + Agentless (Qwen 14B)", [74.5, 79.2, 32.5], C_ORANGE, None),
        ("Oracle + Agentless (Qwen 14B)", [100.0, 100.0, 38.7], C_OLIVE, "//"),
    ]

    x = np.arange(len(metrics))
    w = 0.20
    offsets = [-1.58 * w, -0.53 * w, 0.53 * w, 1.58 * w]

    fig, ax = plt.subplots(figsize=(7.6, 3.8), dpi=300)
    for idx, (lbl, vals, col, hatch) in enumerate(series):
        bars = ax.bar(x + offsets[idx], vals, w * 0.94, label=lbl, color=col,
                      edgecolor="#111827", linewidth=0.6, hatch=hatch, alpha=0.92)
        for b in bars:
            h = b.get_height()
            ax.annotate(f"{h:.1f}%", xy=(b.get_x() + b.get_width()/2, h),
                        xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                        fontsize=8.2, fontweight="bold", color=C_ORANGE if col == C_ORANGE else "#111827")

    ax.set_ylim(0, 114)
    ax.set_ylabel("Percentage (%)", fontsize=10, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontsize=9.8, fontweight="bold")
    ax.yaxis.set_major_locator(FixedLocator([0, 20, 40, 60, 80, 100]))
    ax.yaxis.set_major_formatter(FixedFormatter(["0%", "20%", "40%", "60%", "80%", "100%"]))
    ax.grid(True, axis="y", ls="--", color=C_SLATE, alpha=0.45)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=True, facecolor="white", edgecolor=C_SLATE, loc="upper center",
              bbox_to_anchor=(0.5, 1.18), ncol=2, fontsize=8.5)

    plt.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "fig2_results.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT_DIR, "fig2_results.png"), dpi=220, bbox_inches="tight")
    plt.close(fig)


def make_fig3_efficiency():
    """Panel A: API-Equivalent Cost; Panel B: Local Latency incl. mini-swe-agent."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.75), dpi=300)

    # Panel A: Log Cost
    cats = ["Avg Cost / Task", "Cost / Resolved Bug"]
    models = ["Agentless (GPT-4o)", "Agentless (Qwen 14B)", "SWERank + Qwen 14B"]
    colors = [C_TEAL, C_CHARCOAL, C_ORANGE]
    c_task = [0.7000, 0.0062, 0.0052]
    c_res = [2.1875, 0.0243, 0.0162]
    x = np.arange(len(cats))
    w = 0.24

    for i in range(3):
        vals = [c_task[i], c_res[i]]
        bars = ax1.bar(x + (i - 1) * w, vals, w, label=models[i], color=colors[i],
                       edgecolor="#111827", linewidth=0.6)
        for b in bars:
            h = b.get_height()
            lbl = f"${h:.2f}" if h >= 1.0 else f"${h:.3f}" if h >= 0.01 else f"${h:.4f}"
            ax1.annotate(lbl, xy=(b.get_x() + b.get_width()/2, h), xytext=(0, 3),
                         textcoords="offset points", ha="center", va="bottom",
                         fontsize=8.0, fontweight="bold", color=colors[i] if i == 2 else "#111827")

    ax1.set_yscale("log")
    ax1.set_ylim(0.001, 15.0)
    ax1.set_ylabel("API-Equiv. Cost (USD, Log)", fontsize=9.5, fontweight="bold")
    ax1.set_title("(a) Token-Equivalent Cost", fontsize=10.5, fontweight="bold", pad=8)
    ax1.set_xticks(x)
    ax1.set_xticklabels(cats, fontsize=9.2, fontweight="bold")
    ax1.yaxis.set_major_locator(FixedLocator([0.001, 0.01, 0.1, 1.0, 10.0]))
    ax1.yaxis.set_major_formatter(FixedFormatter(["$0.001", "$0.01", "$0.10", "$1.00", "$10.00"]))
    ax1.grid(True, which="major", axis="y", ls="--", color=C_SLATE, alpha=0.45)
    ax1.grid(False, which="minor", axis="y")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(frameon=True, facecolor="white", edgecolor=C_SLATE, loc="upper left", fontsize=7.6)

    # Panel B: Wall-Clock Latency across Local Paradigms (including mini-swe-agent 30-task pilot!)
    p_labels = ["mini-swe-agent\n(Qwen 14B)", "Agentless\n(Qwen 14B)", "SWERank Cold\n(Embed+Rerank)", "SWERank Cached\n(Rerank+Repair)"]
    lat_vals = [448.4, 201.8, 77.8, 42.3]
    lat_cols = [C_AMBER, C_CHARCOAL, C_TEAL, C_ORANGE]
    tok_notes = ["239.8k tok\n(13.3% pilot)", "18.6k tok\n(46.7% pilot)", "128.3k tok\n(incl. embed)", "10.7k tok\n(100% pilot)"]
    x2 = np.arange(len(p_labels))

    bars2 = ax2.bar(x2, lat_vals, 0.52, color=lat_cols, edgecolor="#111827", linewidth=0.6)
    for xi, b in enumerate(bars2):
        h = b.get_height()
        ax2.annotate(f"{h:.1f}s\n{tok_notes[xi]}", xy=(b.get_x() + b.get_width()/2, h),
                     xytext=(0, 4), textcoords="offset points", ha="center", va="bottom",
                     fontsize=7.3, fontweight="bold", color=C_ORANGE if xi == 3 else "#111827")

    ax2.set_ylim(0, 560)
    ax2.set_ylabel("Avg Wall-Clock Time / Task (s)", fontsize=9.5, fontweight="bold")
    ax2.set_title("(b) Local Runtime & Token Footprint", fontsize=10.5, fontweight="bold", pad=8)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(p_labels, fontsize=8.0, fontweight="bold")
    ax2.grid(True, axis="y", ls="--", color=C_SLATE, alpha=0.45)
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    plt.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "fig3_efficiency.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT_DIR, "fig3_efficiency.png"), dpi=220, bbox_inches="tight")
    plt.close(fig)


def make_fig4_miniswe_pilot():
    """Two-panel chart for the 30-task Docker pilot: Resolution & Exit Breakdown."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.8, 3.2), dpi=300)

    # Panel (a): Resolution on 30 SWERank-solved tasks
    systems = ["SWERank +\nAgentless", "Agentless\nBaseline", "mini-swe-agent\n(Docker)"]
    rates = [100.0, 46.7, 13.3]
    counts = ["30/30", "14/30", "4/30"]
    cols = [C_ORANGE, C_CHARCOAL, C_AMBER]
    x = np.arange(len(systems))

    bars = ax1.bar(x, rates, 0.52, color=cols, edgecolor="#111827", linewidth=0.6)
    for xi, b in enumerate(bars):
        h = b.get_height()
        ax1.annotate(f"{h:.1f}%\n({counts[xi]})", xy=(b.get_x() + b.get_width()/2, h),
                     xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                     fontsize=8.2, fontweight="bold", color=C_ORANGE if xi == 0 else "#111827")

    ax1.set_ylim(0, 122)
    ax1.set_ylabel("Resolve Rate (%)", fontsize=9.5, fontweight="bold")
    ax1.set_title("(a) 30 SWERank-Solved Tasks", fontsize=10.2, fontweight="bold", pad=8)
    ax1.set_xticks(x)
    ax1.set_xticklabels(systems, fontsize=8.3, fontweight="bold")
    ax1.yaxis.set_major_locator(FixedLocator([0, 25, 50, 75, 100]))
    ax1.yaxis.set_major_formatter(FixedFormatter(["0%", "25%", "50%", "75%", "100%"]))
    ax1.grid(True, axis="y", ls="--", color=C_SLATE, alpha=0.45)
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # Panel (b): mini-swe-agent Outcome Breakdown (N=30)
    outcomes = [
        "Resolved\n(Valid & Hunk)",
        "LimitsExceeded\n(50 turns)",
        "Submitted\n(Wrong/Empty)",
        "TimeExceeded\n(600s cap)",
    ]
    o_vals = [4, 4, 5, 17]
    o_pcts = [13.3, 13.3, 16.7, 56.7]
    o_cols = ["#047857", C_CHARCOAL, C_AMBER, "#B91C1C"]
    y = np.arange(len(outcomes))

    bars2 = ax2.barh(y, o_pcts, 0.56, color=o_cols, edgecolor="#111827", linewidth=0.6)
    for yi, b in enumerate(bars2):
        w_val = b.get_width()
        ax2.annotate(f" {o_vals[yi]} ({w_val:.1f}%)", xy=(w_val, b.get_y() + b.get_height()/2),
                     va="center", ha="left", fontsize=8.4, fontweight="bold", color="#111827")

    ax2.set_xlim(0, 74)
    ax2.set_xlabel("Share of 30 Tasks (%)", fontsize=9.5, fontweight="bold")
    ax2.set_title("(b) mini-swe-agent Outcomes", fontsize=10.2, fontweight="bold", pad=8)
    ax2.set_yticks(y)
    ax2.set_yticklabels(outcomes, fontsize=8.1, fontweight="bold")
    ax2.grid(True, axis="x", ls="--", color=C_SLATE, alpha=0.45)
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    plt.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "fig4_miniswe_pilot.pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(OUT_DIR, "fig4_miniswe_pilot.png"), dpi=220, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    make_fig1_architecture()
    make_fig2_main_results()
    make_fig3_efficiency()
    make_fig4_miniswe_pilot()
    print("✓ Generated all 4 paper figures (PDF + PNG)!")
