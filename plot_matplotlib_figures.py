#!/usr/bin/env python3
"""
Publication-Quality Matplotlib Script for Progress Report Figures.

Generates 4 figures in high-res PNG (300 DPI) and PDF for LaTeX documents:
  - figure1_paper_metrics.png / .pdf
  - figure2_funnel_attrition.png / .pdf
  - figure3_efficiency_tradeoff.png / .pdf
  - figure4_synergy_breakdown.png / .pdf

Usage:
  pip install matplotlib numpy
  python3 plot_matplotlib_figures.py
"""

import os
import sys

try:
    import matplotlib.pyplot as plt
    import numpy as np
except ImportError:
    print("Error: 'matplotlib' and 'numpy' are required to run this script.")
    print("Install via: pip install matplotlib numpy")
    sys.exit(1)

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report_figures")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Visual styling
plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 11,
    "axes.labelsize": 12,
    "axes.titlesize": 14,
    "xtick.labelsize": 11,
    "ytick.labelsize": 11,
    "legend.fontsize": 11,
    "figure.titlesize": 16,
})

# -----------------------------------------------------------------------------
# Data Summary
# -----------------------------------------------------------------------------
MODELS = [
    "Agentless (GPT-4o)",
    "Agentless (Qwen 14B)",
    "SWErank Oracle + Qwen 14B",
    "SWERankEmbed-Large + SWERankLLM-Small",
]
COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c", "#9467bd"]

METRICS_DATA = {
    "File FL (%)": [69.7, 52.3, 100.0, 74.5],
    "Function FL (%)": [52.0, 45.0, 100.0, 79.2],
    "Line FL (%)": [35.3, 34.7, 90.9, 90.9],
    "Valid Diff (%)": [70.0, 61.7, 64.7, 73.4],
    "Resolve Rate (%)": [32.0, 24.7, 38.7, 32.5],
}


def plot_figure1_paper_metrics():
    """Figure 1: Core Agentless Paper Metrics Grouped Bar Chart."""
    fig, ax = plt.subplots(figsize=(12, 6.2))
    categories = [
        "File\n(File@1)",
        "Function\n(Function@5)",
        "Line\n(Line Overlap)",
        "Resolve Rate\n(% Resolved)",
    ]
    x = np.arange(len(categories))
    width = 0.19

    y_gpt = [69.7, 52.0, 35.3, 32.0]
    y_qwen = [52.3, 45.0, 34.7, 24.7]
    y_oracle = [100.0, 100.0, 90.9, 38.7]
    y_swerank = [74.5, 79.2, 90.9, 32.5]

    b1 = ax.bar(x - 1.5*width, y_gpt, width, label="Agentless (GPT-4o)", color=COLORS[0], alpha=0.9, edgecolor="black", linewidth=0.5)
    b2 = ax.bar(x - 0.5*width, y_qwen, width, label="Agentless (Qwen 2.5 14B)", color=COLORS[1], alpha=0.9, edgecolor="black", linewidth=0.5)
    b3 = ax.bar(x + 0.5*width, y_oracle, width, label="SWErank Oracle + Qwen 14B", color=COLORS[2], alpha=0.9, edgecolor="black", linewidth=0.5)
    b4 = ax.bar(x + 1.5*width, y_swerank, width, label="SWERankEmbed-Large + SWERankLLM-Small", color=COLORS[3], alpha=0.9, edgecolor="black", linewidth=0.5)
    # Value labels
    for bars in [b1, b2, b3, b4]:
        for bar in bars:
            height = bar.get_height()
            if not np.isnan(height) and height > 0:
                ax.annotate(f"{height:.1f}%",
                            xy=(bar.get_x() + bar.get_width() / 2, height),
                            xytext=(0, 3), textcoords="offset points",
                            ha="center", va="bottom", fontsize=9.5, fontweight="bold")
            elif np.isnan(height) or height == 0:
                ax.annotate("—",
                            xy=(bar.get_x() + bar.get_width() / 2, 0),
                            xytext=(0, 3), textcoords="offset points",
                            ha="center", va="bottom", fontsize=10, color="#9ca3af")

    ax.set_ylabel("Accuracy / Rate (%)")
    ax.set_xticks(x)
    ax.set_xticklabels(categories, fontweight="semibold")
    ax.set_ylim(0, 115)
    ax.legend(frameon=True, facecolor="white", framealpha=0.9, loc="upper right")
    plt.tight_layout()

    fig.savefig(os.path.join(OUTPUT_DIR, "figure1_paper_metrics.png"), dpi=300)
    fig.savefig(os.path.join(OUTPUT_DIR, "figure1_paper_metrics.pdf"))
    plt.close()
    print("✓ Figure 1 saved.")


def plot_figure1_no_oracle():
    """Figure 1 (No Oracle): 3-Model Comparison Grouped Bar Chart."""
    fig, ax = plt.subplots(figsize=(10.5, 6))
    categories = [
        "File\n(File@1)",
        "Function\n(Function@5)",
        "Line\n(Line Overlap)",
        "Resolve Rate\n(% Resolved)",
    ]
    x = np.arange(len(categories))
    width = 0.24

    y_gpt = [69.7, 52.0, 35.3, 32.0]
    y_qwen = [52.3, 45.0, 34.7, 24.7]
    y_swerank = [74.5, 79.2, 90.9, 32.5]

    colors = ["#1f77b4", "#ff7f0e", "#9467bd"]

    b1 = ax.bar(x - width, y_gpt, width, label="Agentless (GPT-4o)", color=colors[0], alpha=0.9, edgecolor="black", linewidth=0.5)
    b2 = ax.bar(x, y_qwen, width, label="Agentless (Qwen 2.5 14B)", color=colors[1], alpha=0.9, edgecolor="black", linewidth=0.5)
    b3 = ax.bar(x + width, y_swerank, width, label="SWERankEmbed-Large + SWERankLLM-Small", color=colors[2], alpha=0.9, edgecolor="black", linewidth=0.5)

    for bars in [b1, b2, b3]:
        for bar in bars:
            height = bar.get_height()
            if not np.isnan(height) and height > 0:
                ax.annotate(f"{height:.1f}%",
                            xy=(bar.get_x() + bar.get_width() / 2, height),
                            xytext=(0, 3), textcoords="offset points",
                            ha="center", va="bottom", fontsize=10, fontweight="bold")

    ax.set_ylabel("Accuracy / Rate (%)")
    ax.set_xticks(x)
    ax.set_xticklabels(categories, fontweight="semibold")
    ax.set_ylim(0, 110)
    ax.legend(frameon=True, facecolor="white", framealpha=0.9, loc="upper right")
    plt.tight_layout()

    fig.savefig(os.path.join(OUTPUT_DIR, "figure1_no_oracle.png"), dpi=300)
    fig.savefig(os.path.join(OUTPUT_DIR, "figure1_no_oracle.pdf"))
    plt.close()
    print("✓ Figure 1 (No Oracle) saved.")


def plot_figure2_funnel():
    """Figure 2: Pipeline Funnel from File FL to Final Resolve."""
    fig, ax = plt.subplots(figsize=(10, 5.5))
    stages = ["File FL", "Function FL", "Line FL", "Valid Diff", "Resolved"]
    x = np.arange(len(stages))

    y_gpt = [69.7, 52.0, 35.3, 70.0, 32.0]
    y_qwen = [63.7, 40.3, 34.7, 61.7, 24.7]
    y_oracle = [100.0, 100.0, 90.9, 64.7, 38.7]

    ax.plot(x, y_gpt, marker="o", markersize=8, linewidth=2.5, color=COLORS[0], label="Agentless (GPT-4o) [Paper]")
    ax.plot(x, y_qwen, marker="s", markersize=8, linewidth=2.5, color=COLORS[1], label="Agentless (Qwen 14B) [Local]")
    ax.plot(x, y_oracle, marker="^", markersize=9, linewidth=3.0, color=COLORS[2], label="SWErank Oracle + Qwen 14B [Ours]")

    for idx in range(len(stages)):
        ax.annotate(f"{y_gpt[idx]:.1f}%", (x[idx], y_gpt[idx]), textcoords="offset points", xytext=(0, 8), ha="center", fontweight="bold", color=COLORS[0])
        ax.annotate(f"{y_qwen[idx]:.1f}%", (x[idx], y_qwen[idx]), textcoords="offset points", xytext=(0, -15), ha="center", fontweight="bold", color=COLORS[1])
        ax.annotate(f"{y_oracle[idx]:.1f}%", (x[idx], y_oracle[idx]), textcoords="offset points", xytext=(0, 8), ha="center", fontweight="bold", color=COLORS[2])

    ax.set_ylabel("Success Rate (%)")
    ax.set_title("Figure 2: Pipeline Attrition Funnel (Localization to Resolution)", pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(stages, fontweight="semibold")
    ax.set_ylim(10, 115)
    ax.legend(frameon=True, facecolor="white", framealpha=0.9, loc="lower left")
    plt.tight_layout()

    fig.savefig(os.path.join(OUTPUT_DIR, "figure2_funnel_attrition.png"), dpi=300)
    fig.savefig(os.path.join(OUTPUT_DIR, "figure2_funnel_attrition.pdf"))
    plt.close()
    print("✓ Figure 2 saved.")


def plot_figure3_efficiency():
    """Figure 3: Efficiency & Cost Trade-off."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

    # Panel 1: Tokens Per Task
    labels = ["Agentless\n(GPT-4o)", "Agentless\n(Qwen 14B)", "SWErank Oracle\n+ Qwen 14B"]
    tokens = [78166, 18619, 3500]
    bars = ax1.bar(labels, tokens, color=COLORS, width=0.55, edgecolor="black", linewidth=0.5)
    for b in bars:
        h = b.get_height()
        ax1.annotate(f"{h:,}", xy=(b.get_x() + b.get_width() / 2, h), xytext=(0, 3),
                     textcoords="offset points", ha="center", va="bottom", fontweight="bold")
    ax1.set_ylabel("Tokens per Task")
    ax1.set_title("Average Tokens Consumed per Task", pad=12)
    ax1.set_ylim(0, 90000)

    # Panel 2: Latency vs Resolve Rate
    latencies = [180.0, 201.8, 64.0]
    resolve_rates = [32.0, 24.7, 38.7]
    for i in range(3):
        ax2.scatter(latencies[i], resolve_rates[i], s=250, color=COLORS[i], edgecolor="black", linewidth=1.5, zorder=5)
        ax2.annotate(labels[i].replace("\n", " "), (latencies[i], resolve_rates[i]),
                     xytext=(0, 12), textcoords="offset points", ha="center", fontweight="bold")

    ax2.set_xlabel("Average Task Latency (seconds)")
    ax2.set_ylabel("Final Resolve Rate (%)")
    ax2.set_title("Inference Latency vs. Final Resolve Rate", pad=12)
    ax2.set_xlim(40, 230)
    ax2.set_ylim(18, 44)

    plt.suptitle("Figure 3: Computational Efficiency & Cost Trade-offs", fontsize=15, y=1.02)
    plt.tight_layout()

    fig.savefig(os.path.join(OUTPUT_DIR, "figure3_efficiency_tradeoff.png"), dpi=300)
    fig.savefig(os.path.join(OUTPUT_DIR, "figure3_efficiency_tradeoff.pdf"))
    plt.close()
    print("✓ Figure 3 saved.")


def plot_figure4_synergy():
    """Figure 4: Synergy and Bug Coverage Distribution."""
    fig, ax = plt.subplots(figsize=(9, 4.5))

    categories = ["Neither\nResolved", "Agentless Only\n(Fixed)", "Both\nResolved", "SWErank Oracle Only\n(Fixed)"]
    counts = [168, 16, 58, 58]
    bar_colors = ["#9ca3af", "#ea580c", "#2563eb", "#16a34a"]

    bars = ax.barh(categories, counts, color=bar_colors, edgecolor="black", linewidth=0.6, height=0.55)
    for b in bars:
        w = b.get_width()
        pct = (w / 300.0) * 100
        ax.annotate(f"{w} tasks ({pct:.1f}%)", xy=(w + 2, b.get_y() + b.get_height() / 2),
                    va="center", ha="left", fontweight="bold", fontsize=11)

    ax.set_xlabel("Number of Tasks (out of 300 SWE-bench Lite)")
    ax.set_title("Figure 4: Solution Overlap & Synergy between Agentless and SWErank Oracle", pad=15)
    ax.set_xlim(0, 220)
    plt.tight_layout()

    fig.savefig(os.path.join(OUTPUT_DIR, "figure4_synergy_breakdown.png"), dpi=300)
    fig.savefig(os.path.join(OUTPUT_DIR, "figure4_synergy_breakdown.pdf"))
    plt.close()
    print("✓ Figure 4 saved.")


def main():
    print("========================================================================")
    print(" 📊 GENERATING MATPLOTLIB REPORT FIGURES (PNG & PDF)")
    print("========================================================================")
    plot_figure1_paper_metrics()
    plot_figure1_no_oracle()
    plot_figure2_funnel()
    plot_figure3_efficiency()
    plot_figure4_synergy()
    print("========================================================================")
    print(f" All publication figures generated successfully in: {OUTPUT_DIR}")
    print("========================================================================\n")


if __name__ == "__main__":
    main()

