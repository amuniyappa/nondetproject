#!/usr/bin/env python3
"""
Generate UT Austin / Cockrell School of Engineering themed Matplotlib charts
for the 12-minute class presentation.

UT Palette (from template theme1.xml):
  - Burnt Orange (dk2): #BF5700  -> SWERank + Agentless (Qwen 2.5 14B)
  - Charcoal (dk1):     #333F48  -> Agentless (Qwen 2.5 14B Local)
  - Deep UT Teal (ac4): #005F86  -> Agentless (GPT-4o Cloud)
  - Olive Green (ac3):  #789D2A  -> Oracle Upper Bound (Qwen 2.5 14B)
  - Warm Amber (ac1):   #F8971F  -> Highlight / Phase 2
  - Slate Gray (ac6):   #9CADB7  -> Gridlines / neutral
"""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator, FixedFormatter

OUT_DIR = "/home/qazer/NonDetSWProject/presentation_assets"
os.makedirs(OUT_DIR, exist_ok=True)

# UT Austin Official Brand Colors
UT_ORANGE = "#BF5700"
UT_AMBER = "#F8971F"
UT_CHARCOAL = "#333F48"
UT_TEAL = "#005F86"
UT_OLIVE = "#789D2A"
UT_SLATE = "#9CADB7"

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Helvetica"]
plt.rcParams["axes.edgecolor"] = UT_CHARCOAL
plt.rcParams["axes.linewidth"] = 1.2


def style_axes(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(UT_CHARCOAL)
    ax.spines["bottom"].set_color(UT_CHARCOAL)
    ax.tick_params(colors=UT_CHARCOAL, labelsize=11.5)


def make_rq1_chart():
    """RQ1: Agentless (GPT-4o Cloud) vs Agentless (Qwen 2.5 14B Local)."""
    metrics = ["File Localization\n(File@1)", "Function Localization\n(Function@5)", "End-to-End\nResolve Rate"]
    gpt4o = [69.7, 52.0, 32.0]
    qwen14b = [52.3, 45.0, 24.7]

    x = np.arange(len(metrics))
    w = 0.32

    fig, ax = plt.subplots(figsize=(8.8, 5.2), dpi=300)
    b1 = ax.bar(x - w/2, gpt4o, w, label="Agentless (GPT-4o Cloud)", color=UT_TEAL, edgecolor=UT_CHARCOAL, linewidth=0.8)
    b2 = ax.bar(x + w/2, qwen14b, w, label="Agentless (Qwen 2.5 14B Local)", color=UT_CHARCOAL, edgecolor=UT_CHARCOAL, linewidth=0.8)

    for b, col in [(b1, UT_TEAL), (b2, UT_CHARCOAL)]:
        for bar in b:
            h = bar.get_height()
            ax.annotate(f"{h:.1f}%", xy=(bar.get_x() + bar.get_width()/2, h),
                        xytext=(0, 5), textcoords="offset points",
                        ha="center", va="bottom", fontsize=12, fontweight="bold", color=col)

    # Annotate exact drops cleanly
    drops = [("-17.4%", 0, 69.7), ("-7.0%", 1, 52.0), ("-7.3%", 2, 32.0)]
    for d_lbl, xi, top_h in drops:
        ax.annotate(d_lbl, xy=(xi + w/2, qwen14b[xi] + 5.5), xytext=(xi + w/2, top_h + 6.5),
                    ha="center", fontsize=10.5, fontweight="bold", color=UT_ORANGE,
                    bbox=dict(boxstyle="round,pad=0.22", fc="#FFF4EB", ec=UT_ORANGE, lw=1.0))

    ax.set_ylim(0, 88)
    ax.set_ylabel("Percentage (%)", fontsize=12.5, fontweight="bold", color=UT_CHARCOAL)
    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontsize=12, fontweight="bold", color=UT_CHARCOAL)
    ax.yaxis.set_major_locator(FixedLocator([0, 20, 40, 60, 80]))
    ax.yaxis.set_major_formatter(FixedFormatter(["0%", "20%", "40%", "60%", "80%"]))
    ax.grid(True, axis="y", linestyle="--", color=UT_SLATE, alpha=0.45)
    ax.set_axisbelow(True)
    style_axes(ax)

    ax.legend(frameon=True, facecolor="white", edgecolor=UT_SLATE, loc="upper right", fontsize=11)
    plt.tight_layout()
    out = os.path.join(OUT_DIR, "pres_rq1_baseline.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print(f"Saved {out}")


def make_rq2_chart():
    """RQ2: File@1, Function@5, and Resolve Rate across GPT-4o, Qwen Baseline, SWERank, and Oracle."""
    metrics = ["File Localization\n(File@1)", "Function Localization\n(Function@5)", "End-to-End\nResolve Rate"]

    series = [
        ("Agentless (GPT-4o Cloud)", [69.7, 52.0, 32.0], UT_TEAL, None),
        ("Agentless (Qwen 2.5 14B)", [52.3, 45.0, 24.7], UT_CHARCOAL, None),
        ("SWERank + Agentless (Qwen 14B)", [74.5, 79.2, 32.5], UT_ORANGE, None),
        ("Oracle + Agentless (Qwen 14B)", [100.0, 100.0, 38.7], UT_OLIVE, "//"),
    ]

    x = np.arange(len(metrics))
    w = 0.20

    fig, ax = plt.subplots(figsize=(10.6, 5.4), dpi=300)
    offsets = [-1.58 * w, -0.53 * w, 0.53 * w, 1.58 * w]

    for idx, (label, vals, col, hatch) in enumerate(series):
        bars = ax.bar(
            x + offsets[idx], vals, w * 0.94,
            label=label, color=col, edgecolor=UT_CHARCOAL, linewidth=0.8,
            hatch=hatch, alpha=0.95 if hatch is None else 0.85
        )
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.1f}%", xy=(bar.get_x() + bar.get_width()/2, h),
                        xytext=(0, 4), textcoords="offset points",
                        ha="center", va="bottom", fontsize=9.2, fontweight="bold",
                        color=UT_ORANGE if col == UT_ORANGE else UT_CHARCOAL)

    ax.set_ylim(0, 114)
    ax.set_ylabel("Percentage (%)", fontsize=12.5, fontweight="bold", color=UT_CHARCOAL)
    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontsize=12, fontweight="bold", color=UT_CHARCOAL)
    ax.yaxis.set_major_locator(FixedLocator([0, 20, 40, 60, 80, 100]))
    ax.yaxis.set_major_formatter(FixedFormatter(["0%", "20%", "40%", "60%", "80%", "100%"]))
    ax.grid(True, axis="y", linestyle="--", color=UT_SLATE, alpha=0.45)
    ax.set_axisbelow(True)
    style_axes(ax)

    ax.legend(
        frameon=True, facecolor="white", edgecolor=UT_SLATE,
        loc="upper center", bbox_to_anchor=(0.5, 1.13), ncol=2, fontsize=10.5
    )
    plt.tight_layout()
    out = os.path.join(OUT_DIR, "pres_rq2_swerank_results.png")
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {out}")


def make_rq3_cost_and_latency_chart():
    """RQ3: Panel A = Log-Scale Cost Comparison (major lines only), Panel B = Wall-Clock Latency."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 5.2), dpi=300)

    # Panel A: Cost (Log scale, major lines only)
    models = [
        "Agentless (GPT-4o)",
        "Agentless (Qwen 2.5 14B)",
        "SWERank + Agentless (Qwen 14B)",
    ]
    colors = [UT_TEAL, UT_CHARCOAL, UT_ORANGE]
    cost_task = [0.7000, 0.0062, 0.0052]
    cost_res = [2.1875, 0.0243, 0.0162]

    cats = ["Avg Cost / Task", "Cost / Resolved Bug"]
    x = np.arange(len(cats))
    w = 0.24

    for i in range(3):
        vals = [cost_task[i], cost_res[i]]
        bars = ax1.bar(x + (i - 1) * w, vals, w, label=models[i], color=colors[i], edgecolor=UT_CHARCOAL, linewidth=0.7)
        for b in bars:
            h = b.get_height()
            lbl = f"${h:.2f}" if h >= 1.0 else f"${h:.3f}" if h >= 0.01 else f"${h:.4f}"
            ax1.annotate(lbl, xy=(b.get_x() + b.get_width()/2, h), xytext=(0, 4),
                         textcoords="offset points", ha="center", va="bottom",
                         fontsize=9.5, fontweight="bold", color=colors[i] if i == 2 else UT_CHARCOAL)

    ax1.set_yscale("log")
    ax1.set_ylim(0.001, 15.0)
    ax1.set_ylabel("API-Equivalent Cost (USD, Log Scale)", fontsize=11, fontweight="bold", color=UT_CHARCOAL)
    ax1.set_title("Token-Equivalent Cost Comparison", fontsize=12.5, fontweight="bold", color=UT_CHARCOAL, pad=10)
    ax1.set_xticks(x)
    ax1.set_xticklabels(cats, fontsize=11, fontweight="bold", color=UT_CHARCOAL)
    ax1.yaxis.set_major_locator(FixedLocator([0.001, 0.01, 0.1, 1.0, 10.0]))
    ax1.yaxis.set_major_formatter(FixedFormatter(["$0.001", "$0.01", "$0.10", "$1.00", "$10.00"]))
    ax1.grid(True, which="major", axis="y", linestyle="--", color=UT_SLATE, alpha=0.45)
    ax1.grid(False, which="minor", axis="y")
    ax1.grid(False, axis="x")
    ax1.set_axisbelow(True)
    style_axes(ax1)
    ax1.legend(frameon=True, facecolor="white", edgecolor=UT_SLATE, loc="upper left", fontsize=8.8)

    # Panel B: Inference Latency (Local Runs Comparison)
    lat_labels = [
        "Agentless\n(Qwen 14B)",
        "SWERank\n(Cached Embed)",
        "SWERank\n(Cold Embed)",
    ]
    # Exact measured latencies from live_metrics.json:
    # Agentless Qwen 2.5 14B: Loc=134.3s, Repair=67.5s, Total=201.8s
    # SWERank Cached (P2 1.9s + P3 40.4s): Total=42.3s
    # SWERank Cold (P1 35.5s + P2 1.9s + P3 40.4s): Loc=37.4s, Repair=40.4s, Total=77.8s
    loc_times = [134.3, 1.9, 37.4]
    rep_times = [67.5, 40.4, 40.4]
    x2 = np.arange(len(lat_labels))
    w2 = 0.42

    ax2.bar(x2, loc_times, w2, label="Localization (FL / Embed+Rerank)", color=UT_AMBER, edgecolor=UT_CHARCOAL, linewidth=0.7)
    ax2.bar(x2, rep_times, w2, bottom=loc_times, label="Patch Repair (Qwen 2.5 14B)", color=UT_CHARCOAL, edgecolor=UT_CHARCOAL, linewidth=0.7)

    totals = [l + r for l, r in zip(loc_times, rep_times)]
    for xi, tot in enumerate(totals):
        ax2.annotate(f"{tot:.1f}s", xy=(xi, tot), xytext=(0, 5),
                     textcoords="offset points", ha="center", va="bottom",
                     fontsize=11, fontweight="bold", color=UT_ORANGE if xi == 1 else UT_CHARCOAL)

    ax2.annotate("4.8× Faster", xy=(1, 61), xytext=(1, 130),
                 ha="center", fontsize=11, fontweight="bold", color=UT_ORANGE,
                 arrowprops=dict(arrowstyle="->", color=UT_ORANGE, lw=1.8),
                 bbox=dict(boxstyle="round,pad=0.3", fc="#FFF4EB", ec=UT_ORANGE, lw=1.2))

    ax2.set_ylim(0, 240)
    ax2.set_ylabel("Avg Wall-Clock Time per Task (Seconds)", fontsize=11, fontweight="bold", color=UT_CHARCOAL)
    ax2.set_title("Local Execution Latency (16 GB VRAM)", fontsize=12.5, fontweight="bold", color=UT_CHARCOAL, pad=10)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(lat_labels, fontsize=10.5, fontweight="bold", color=UT_CHARCOAL)
    ax2.grid(True, axis="y", linestyle="--", color=UT_SLATE, alpha=0.45)
    ax2.set_axisbelow(True)
    style_axes(ax2)
    ax2.legend(frameon=True, facecolor="white", edgecolor=UT_SLATE, loc="upper right", fontsize=8.8)

    plt.tight_layout()
    out = os.path.join(OUT_DIR, "pres_rq3_cost_latency.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print(f"Saved {out}")


if __name__ == "__main__":
    make_rq1_chart()
    make_rq2_chart()
    make_rq3_cost_and_latency_chart()
