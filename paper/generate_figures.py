"""
Generate Publication-Quality Visualizations for Research Paper

This script creates professional, publication-ready visualizations to replace
all tables in the Dependency-OPS-Sentinel research paper.

Output: High-resolution figures in multiple formats (PNG 300 DPI, PDF, SVG, HTML)
Style: Academic, colorblind-friendly, journal-ready
"""

import os
from pathlib import Path

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import seaborn as sns
from plotly.subplots import make_subplots

# ============================================================================
# CONFIGURATION
# ============================================================================

# Output directories
OUTPUT_BASE = Path(__file__).resolve().parent / "figures"
OUTPUT_DIRS = {
    "png": OUTPUT_BASE / "png",
    "pdf": OUTPUT_BASE / "pdf",
    "svg": OUTPUT_BASE / "svg",
    "interactive": OUTPUT_BASE / "interactive",
}

# Create output directories
for dir_path in OUTPUT_DIRS.values():
    dir_path.mkdir(parents=True, exist_ok=True)

# Academic publication settings
plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif"],
        "font.size": 10,
        "axes.labelsize": 11,
        "axes.titlesize": 12,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 9,
        "figure.titlesize": 13,
        "figure.dpi": 300,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.1,
    }
)

# Colorblind-friendly palette (Wong palette)
COLORS = {
    "primary": "#0173B2",  # Blue
    "secondary": "#DE8F05",  # Orange
    "success": "#029E73",  # Green
    "danger": "#CC78BC",  # Pink
    "warning": "#ECE133",  # Yellow
    "critical": "#CA3542",  # Red
    "neutral": "#56B4E9",  # Light Blue
    "dark": "#404040",  # Dark Gray
}

# Color palettes
PALETTE_QUALITATIVE = ["#0173B2", "#DE8F05", "#029E73", "#CC78BC", "#ECE133", "#CA3542"]
PALETTE_SEQUENTIAL = ["#F0F0F0", "#D9D9D9", "#BDBDBD", "#969696", "#737373", "#525252"]
PALETTE_DIVERGING = ["#CA3542", "#E8743B", "#EDB543", "#94C973", "#4EB265", "#029E73"]

# Figure sizes (in inches) for journal papers
SINGLE_COLUMN = (3.5, 2.5)
DOUBLE_COLUMN = (7, 4)
FULL_PAGE = (7, 9)

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def save_figure(fig, name, formats=["png", "pdf", "svg"]):
    """Save figure in multiple formats for publication"""
    for fmt in formats:
        output_path = OUTPUT_DIRS[fmt] / f"{name}.{fmt}"
        fig.savefig(output_path, format=fmt, dpi=300, bbox_inches="tight")
        print(f"✓ Saved: {output_path}")
    plt.close(fig)


def add_value_labels(ax, spacing=5, format_str="{:.1f}"):
    """Add value labels on top of bars"""
    for rect in ax.patches:
        y_value = rect.get_height()
        x_value = rect.get_x() + rect.get_width() / 2
        label = format_str.format(y_value)
        ax.annotate(
            label,
            (x_value, y_value),
            xytext=(0, spacing),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=8,
            fontweight="bold",
        )


# ============================================================================
# FIGURE 1: INCIDENT TYPES DISTRIBUTION (Table I)
# ============================================================================


def generate_figure1_incident_types():
    """Table I: Simulated Incident Types and Characteristics"""
    print("\n" + "=" * 60)
    print("Generating Figure 1: Incident Types Distribution")
    print("=" * 60)

    # Data from Table I
    data = {
        "Incident Type": [
            "CPU Spike",
            "Memory Leak",
            "Network Latency",
            "Pod Crash",
            "Cascading Failure",
            "Config Drift",
            "DB Failover",
        ],
        "Duration_Min": [30, 600, 60, 10, 300, 1800, 60],
        "Duration_Max": [300, 3600, 600, 60, 1800, 7200, 300],
        "Impact": ["High", "Medium", "High", "Low", "Critical", "Medium", "Critical"],
        "Frequency": [15, 10, 12, 20, 5, 8, 3],
    }
    df = pd.DataFrame(data)

    # Impact to color mapping
    impact_colors = {
        "Critical": COLORS["critical"],
        "High": COLORS["warning"],
        "Medium": COLORS["secondary"],
        "Low": COLORS["success"],
    }
    df["Color"] = df["Impact"].map(impact_colors)

    # Create figure
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=DOUBLE_COLUMN)

    # Left: Frequency by incident type
    bars1 = ax1.barh(
        df["Incident Type"],
        df["Frequency"],
        color=df["Color"],
        alpha=0.8,
        edgecolor="black",
        linewidth=0.5,
    )
    ax1.set_xlabel("Frequency (%)", fontweight="bold")
    ax1.set_title("(a) Incident Frequency Distribution", fontweight="bold", pad=10)
    ax1.grid(axis="x", alpha=0.3, linestyle="--")

    # Add value labels
    for i, (freq, incident) in enumerate(zip(df["Frequency"], df["Incident Type"])):
        ax1.text(freq + 0.5, i, f"{freq}%", va="center", fontsize=8, fontweight="bold")

    # Right: Duration ranges
    duration_avg = (df["Duration_Min"] + df["Duration_Max"]) / 2 / 60  # Convert to minutes
    duration_err = [
        (duration_avg[i] - df["Duration_Min"][i] / 60, df["Duration_Max"][i] / 60 - duration_avg[i])
        for i in range(len(df))
    ]
    duration_err = np.array(duration_err).T

    bars2 = ax2.barh(
        df["Incident Type"],
        duration_avg,
        xerr=duration_err,
        color=df["Color"],
        alpha=0.8,
        edgecolor="black",
        linewidth=0.5,
        capsize=3,
    )
    ax2.set_xlabel("Average Duration (minutes)", fontweight="bold")
    ax2.set_title("(b) Incident Duration Ranges", fontweight="bold", pad=10)
    ax2.set_xscale("log")
    ax2.grid(axis="x", alpha=0.3, linestyle="--")

    # Shared legend
    legend_elements = [
        mpatches.Patch(facecolor=color, edgecolor="black", label=impact)
        for impact, color in impact_colors.items()
    ]
    fig.legend(
        handles=legend_elements,
        loc="upper center",
        ncol=4,
        bbox_to_anchor=(0.5, 0.02),
        frameon=True,
        title="Impact Level",
    )

    plt.tight_layout(rect=[0, 0.05, 1, 1])
    save_figure(fig, "figure_1_incident_types")


# ============================================================================
# FIGURE 2: PRODUCTION ENVIRONMENTS (Table II)
# ============================================================================


def generate_figure2_environments():
    """Table II: Production Deployment Environments"""
    print("\n" + "=" * 60)
    print("Generating Figure 2: Production Environments")
    print("=" * 60)

    # Data from Table II
    data = {
        "Environment": ["E-commerce", "Financial", "SaaS"],
        "Services": [147, 89, 234],
        "RPS": [10000, 5000, 15000],
        "Type": ["B2C Platform", "Trading System", "Multi-tenant"],
    }
    df = pd.DataFrame(data)

    # Create figure with 3 subplots
    fig, axes = plt.subplots(1, 3, figsize=DOUBLE_COLUMN)
    colors_env = [COLORS["primary"], COLORS["secondary"], COLORS["success"]]

    for idx, (ax, env, color) in enumerate(zip(axes, df["Environment"], colors_env)):
        # Create card-like visualization
        ax.axis("off")

        # Draw rectangle
        rect = mpatches.FancyBboxPatch(
            (0.1, 0.1),
            0.8,
            0.8,
            boxstyle="round,pad=0.05",
            facecolor=color,
            edgecolor="black",
            linewidth=2,
            alpha=0.2,
        )
        ax.add_patch(rect)

        # Add text
        ax.text(0.5, 0.85, env, ha="center", va="top", fontsize=11, fontweight="bold")
        ax.text(0.5, 0.70, df.loc[idx, "Type"], ha="center", va="top", fontsize=8, style="italic")

        # Add metrics
        ax.text(
            0.5,
            0.50,
            f"{df.loc[idx, 'Services']}",
            ha="center",
            va="center",
            fontsize=16,
            fontweight="bold",
            color=color,
        )
        ax.text(0.5, 0.38, "Services", ha="center", va="center", fontsize=8)

        ax.text(
            0.5,
            0.25,
            f"{df.loc[idx, 'RPS']/1000:.0f}K",
            ha="center",
            va="center",
            fontsize=14,
            fontweight="bold",
        )
        ax.text(0.5, 0.15, "RPS", ha="center", va="center", fontsize=8)

        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)

    plt.suptitle("Production Deployment Environments", fontsize=12, fontweight="bold", y=0.98)
    plt.tight_layout()
    save_figure(fig, "figure_2_environments")


# ============================================================================
# FIGURE 3: ANOMALY DETECTION PERFORMANCE (Table III)
# ============================================================================


def generate_figure3_performance():
    """Table III: Anomaly Detection Performance Comparison"""
    print("\n" + "=" * 60)
    print("Generating Figure 3: Performance Comparison")
    print("=" * 60)

    # Data from Table III
    methods = [
        "Static\nThreshold",
        "ARIMA",
        "Autoencoder",
        "LSTM\nOnly",
        "GNN\nOnly",
        "DOS\n(Full)",
    ]
    metrics_data = {
        "Precision": [0.621, 0.743, 0.812, 0.867, 0.891, 0.942],
        "Recall": [0.834, 0.871, 0.896, 0.902, 0.878, 0.937],
        "F1 Score": [0.712, 0.802, 0.852, 0.884, 0.884, 0.939],
        "FPR (%)": [18.3, 11.2, 7.8, 6.2, 5.4, 3.1],
    }

    # VERSION A: Grouped Bar Chart
    fig1, ax = plt.subplots(figsize=DOUBLE_COLUMN)

    x = np.arange(len(methods))
    width = 0.2

    bars1 = ax.bar(
        x - 1.5 * width,
        metrics_data["Precision"],
        width,
        label="Precision",
        color=PALETTE_QUALITATIVE[0],
        alpha=0.8,
        edgecolor="black",
        linewidth=0.5,
    )
    bars2 = ax.bar(
        x - 0.5 * width,
        metrics_data["Recall"],
        width,
        label="Recall",
        color=PALETTE_QUALITATIVE[1],
        alpha=0.8,
        edgecolor="black",
        linewidth=0.5,
    )
    bars3 = ax.bar(
        x + 0.5 * width,
        metrics_data["F1 Score"],
        width,
        label="F1 Score",
        color=PALETTE_QUALITATIVE[2],
        alpha=0.8,
        edgecolor="black",
        linewidth=0.5,
    )

    ax.set_xlabel("Method", fontweight="bold")
    ax.set_ylabel("Score", fontweight="bold")
    ax.set_title("Anomaly Detection Performance Comparison", fontweight="bold", pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(methods, fontsize=8)
    ax.legend(loc="upper left", frameon=True)
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.set_ylim([0, 1.0])

    # Highlight DOS
    ax.axvline(x=5, color=COLORS["success"], linestyle="--", linewidth=2, alpha=0.5)

    plt.tight_layout()
    save_figure(fig1, "figure_3a_performance_bars")

    # VERSION B: Radar Chart
    fig2, ax = plt.subplots(figsize=(6, 6), subplot_kw=dict(projection="polar"))

    # Prepare data for radar (normalize FPR to 0-1 scale, inverted)
    categories = ["Precision", "Recall", "F1 Score", "FPR\n(inverted)"]

    # Select methods to compare (last 3 + DOS)
    selected_methods = ["LSTM Only", "GNN Only", "DOS (Full)"]
    selected_indices = [3, 4, 5]
    selected_colors = [PALETTE_QUALITATIVE[3], PALETTE_QUALITATIVE[4], COLORS["success"]]

    angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
    angles += angles[:1]

    for idx, method_idx, color in zip(
        range(len(selected_methods)), selected_indices, selected_colors
    ):
        values = [
            metrics_data["Precision"][method_idx],
            metrics_data["Recall"][method_idx],
            metrics_data["F1 Score"][method_idx],
            1 - (metrics_data["FPR (%)"][method_idx] / 100),  # Invert and normalize
        ]
        values += values[:1]

        ax.plot(angles, values, "o-", linewidth=2, label=selected_methods[idx], color=color)
        ax.fill(angles, values, alpha=0.15, color=color)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=9)
    ax.set_ylim(0, 1)
    ax.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticklabels(["0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=8)
    ax.grid(True, linestyle="--", alpha=0.3)
    ax.set_title(
        "Performance Metrics Comparison\n(Radar View)", fontweight="bold", pad=20, fontsize=12
    )
    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1), frameon=True)

    plt.tight_layout()
    save_figure(fig2, "figure_3b_performance_radar")


# ============================================================================
# FIGURE 4: OPERATIONAL IMPROVEMENTS (Table IV)
# ============================================================================


def generate_figure4_improvements():
    """Table IV: Operational Improvements with DOS"""
    print("\n" + "=" * 60)
    print("Generating Figure 4: Operational Improvements")
    print("=" * 60)

    # Data from Table IV
    metrics = [
        "MTTR\n(minutes)",
        "MTTD\n(minutes)",
        "Alert Volume\n(daily)",
        "False Positives\n(daily)",
        "Auto-remediated\n(%)",
        "On-call Pages\n(weekly)",
    ]
    before = [47.3, 15.2, 342, 89, 0, 8.4]
    after = [12.6, 4.2, 37, 3, 67, 2.1]
    improvements = [73.4, 72.4, 89.2, 96.6, 67, 75.0]

    # Create figure
    fig, ax = plt.subplots(figsize=DOUBLE_COLUMN)

    x = np.arange(len(metrics))
    width = 0.35

    # Normalize values for visualization (percentage of before value)
    before_norm = [100] * len(before)
    after_norm = [
        (a / b) * 100 if b != 0 else (a * 100 if a != 0 else 0) for a, b in zip(after, before)
    ]

    bars1 = ax.bar(
        x - width / 2,
        before_norm,
        width,
        label="Before DOS",
        color=COLORS["danger"],
        alpha=0.7,
        edgecolor="black",
        linewidth=0.5,
    )
    bars2 = ax.bar(
        x + width / 2,
        after_norm,
        width,
        label="After DOS",
        color=COLORS["success"],
        alpha=0.7,
        edgecolor="black",
        linewidth=0.5,
    )

    # Add improvement arrows and percentages
    for i, improvement in enumerate(improvements):
        # Arrow from before to after
        y_start = before_norm[i]
        y_end = after_norm[i]
        ax.annotate(
            "",
            xy=(i, y_end),
            xytext=(i, y_start),
            arrowprops=dict(arrowstyle="->", lw=1.5, color=COLORS["success"]),
        )

        # Improvement percentage
        ax.text(
            i,
            max(y_start, y_end) + 10,
            f"↓{improvement:.1f}%",
            ha="center",
            fontsize=8,
            fontweight="bold",
            color=COLORS["success"],
        )

    ax.set_ylabel("Relative Value (% of Before)", fontweight="bold")
    ax.set_title("Operational Improvements with DOS", fontweight="bold", pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontsize=8)
    ax.legend(loc="upper right", frameon=True)
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.set_ylim([0, 120])

    # Add horizontal line at 100%
    ax.axhline(y=100, color="gray", linestyle="--", linewidth=1, alpha=0.5)

    plt.tight_layout()
    save_figure(fig, "figure_4_improvements")


# ============================================================================
# Continue with remaining figures in next part...
# ============================================================================


def generate_figure5_ablation():
    """Table V: Ablation Study Results"""
    print("\n" + "=" * 60)
    print("Generating Figure 5: Ablation Study Results")
    print("=" * 60)

    # Data from Table V
    configurations = [
        "Full DOS",
        "w/o Graph\nPropagation",
        "w/o Temporal\nAnalysis",
        "w/o Alert\nCorrelation",
        "w/o Adaptive\nThreshold",
        "Static Threshold\nOnly",
    ]
    mttr = [1.00, 1.28, 1.35, 1.05, 1.18, 3.50]
    precision = [0.942, 0.891, 0.867, 0.938, 0.812, 0.621]
    alerts = [1.00, 1.41, 1.52, 3.20, 2.15, 3.10]

    # Create figure with 3 subplots
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(10, 3.5))

    colors = [
        COLORS["success"] if i == 0 else PALETTE_SEQUENTIAL[i] for i in range(len(configurations))
    ]

    # MTTR subplot
    bars1 = ax1.barh(
        configurations, mttr, color=colors, alpha=0.8, edgecolor="black", linewidth=0.5
    )
    ax1.set_xlabel("MTTR (relative to Full DOS)", fontweight="bold", fontsize=9)
    ax1.set_title("(a) Mean Time to Resolution", fontweight="bold", pad=10, fontsize=10)
    ax1.axvline(x=1.0, color="green", linestyle="--", linewidth=2, alpha=0.7, label="Baseline")
    ax1.grid(axis="x", alpha=0.3, linestyle="--")
    for i, v in enumerate(mttr):
        ax1.text(v + 0.05, i, f"{v:.2f}×", va="center", fontsize=7, fontweight="bold")

    # Precision subplot
    bars2 = ax2.barh(
        configurations, precision, color=colors, alpha=0.8, edgecolor="black", linewidth=0.5
    )
    ax2.set_xlabel("Precision", fontweight="bold", fontsize=9)
    ax2.set_title("(b) Detection Precision", fontweight="bold", pad=10, fontsize=10)
    ax2.set_xlim([0, 1.0])
    ax2.grid(axis="x", alpha=0.3, linestyle="--")
    for i, v in enumerate(precision):
        ax2.text(v - 0.02, i, f"{v:.3f}", va="center", ha="right", fontsize=7, fontweight="bold")

    # Alerts subplot
    bars3 = ax3.barh(
        configurations, alerts, color=colors, alpha=0.8, edgecolor="black", linewidth=0.5
    )
    ax3.set_xlabel("Alert Volume (relative to Full DOS)", fontweight="bold", fontsize=9)
    ax3.set_title("(c) Alert Volume", fontweight="bold", pad=10, fontsize=10)
    ax3.axvline(x=1.0, color="green", linestyle="--", linewidth=2, alpha=0.7, label="Baseline")
    ax3.grid(axis="x", alpha=0.3, linestyle="--")
    for i, v in enumerate(alerts):
        ax3.text(v + 0.05, i, f"{v:.2f}×", va="center", fontsize=7, fontweight="bold")

    plt.tight_layout()
    save_figure(fig, "figure_5_ablation")


def generate_figure6_rca():
    """Table VI: Root Cause Identification Accuracy"""
    print("\n" + "=" * 60)
    print("Generating Figure 6: Root Cause Analysis Accuracy")
    print("=" * 60)

    # Data from Table VI
    methods = ["Random", "Correlation", "GNN Only", "DOS"]
    top1 = [8.3, 42.1, 61.4, 73.8]
    top3 = [25.0, 67.3, 82.7, 91.4]
    top5 = [41.7, 78.9, 91.2, 96.7]
    mrr = [0.195, 0.523, 0.698, 0.812]

    # VERSION A: Cumulative Line Chart
    fig1, ax = plt.subplots(figsize=(7, 4))

    x = [1, 3, 5]
    colors_methods = [PALETTE_QUALITATIVE[i] for i in range(4)]
    markers = ["o", "s", "^", "D"]

    for idx, method in enumerate(methods):
        values = [top1[idx], top3[idx], top5[idx]]
        ax.plot(
            x,
            values,
            marker=markers[idx],
            markersize=8,
            linewidth=2.5,
            label=method,
            color=colors_methods[idx],
        )

    ax.set_xlabel("Top-K Candidates", fontweight="bold")
    ax.set_ylabel("Accuracy (%)", fontweight="bold")
    ax.set_title("Root Cause Identification Accuracy (Cumulative)", fontweight="bold", pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(["Top-1", "Top-3", "Top-5"])
    ax.legend(loc="lower right", frameon=True)
    ax.grid(True, alpha=0.3, linestyle="--")
    ax.set_ylim([0, 105])

    plt.tight_layout()
    save_figure(fig1, "figure_6a_rca_cumulative")

    # VERSION B: Grouped Bar Chart with MRR
    fig2, ax = plt.subplots(figsize=DOUBLE_COLUMN)

    x_pos = np.arange(len(methods))
    width = 0.2

    bars1 = ax.bar(
        x_pos - 1.5 * width,
        top1,
        width,
        label="Top-1",
        color=PALETTE_QUALITATIVE[0],
        alpha=0.8,
        edgecolor="black",
        linewidth=0.5,
    )
    bars2 = ax.bar(
        x_pos - 0.5 * width,
        top3,
        width,
        label="Top-3",
        color=PALETTE_QUALITATIVE[1],
        alpha=0.8,
        edgecolor="black",
        linewidth=0.5,
    )
    bars3 = ax.bar(
        x_pos + 0.5 * width,
        top5,
        width,
        label="Top-5",
        color=PALETTE_QUALITATIVE[2],
        alpha=0.8,
        edgecolor="black",
        linewidth=0.5,
    )

    # Add MRR as line on secondary axis
    ax2 = ax.twinx()
    line = ax2.plot(
        x_pos, mrr, "ro-", linewidth=2.5, markersize=8, label="MRR", color=COLORS["critical"]
    )
    ax2.set_ylabel("Mean Reciprocal Rank (MRR)", fontweight="bold")
    ax2.set_ylim([0, 1.0])

    ax.set_xlabel("Method", fontweight="bold")
    ax.set_ylabel("Accuracy (%)", fontweight="bold")
    ax.set_title("Root Cause Identification Accuracy by Method", fontweight="bold", pad=15)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(methods)
    ax.set_ylim([0, 105])
    ax.grid(axis="y", alpha=0.3, linestyle="--")

    # Combined legend
    handles1, labels1 = ax.get_legend_handles_labels()
    handles2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(handles1 + handles2, labels1 + labels2, loc="upper left", frameon=True)

    plt.tight_layout()
    save_figure(fig2, "figure_6b_rca_bars")


def generate_figure7_sensitivity():
    """Table VII: Parameter Sensitivity Analysis"""
    print("\n" + "=" * 60)
    print("Generating Figure 7: Parameter Sensitivity Analysis")
    print("=" * 60)

    # Data from Table VII
    parameters = [
        "MAD multiplier (λ)",
        "Window size (w)",
        "Graph hops (D)",
        "Propagation decay (α)",
        "Correlation window (Δ)",
    ]
    ranges = ["[2, 6]", "[12, 48]", "[1, 4]", "[0.3, 0.9]", "[30s, 5m]"]
    optimal = ["3.5", "24", "2", "0.7", "2m"]
    impact = ["High", "Medium", "Low", "Medium", "High"]

    # Impact to numeric value and color
    impact_map = {"High": 3, "Medium": 2, "Low": 1}
    impact_values = [impact_map[i] for i in impact]
    impact_colors = [
        (
            COLORS["critical"]
            if i == "High"
            else COLORS["secondary"] if i == "Medium" else COLORS["success"]
        )
        for i in impact
    ]

    # Create Tornado diagram
    fig, ax = plt.subplots(figsize=(7, 4))

    y_pos = np.arange(len(parameters))
    bars = ax.barh(
        y_pos, impact_values, color=impact_colors, alpha=0.8, edgecolor="black", linewidth=0.5
    )

    # Add parameter info
    for i, (param, range_val, opt, imp_val) in enumerate(
        zip(parameters, ranges, optimal, impact_values)
    ):
        ax.text(-0.1, i, f"Range: {range_val}", ha="right", va="center", fontsize=8)
        ax.text(
            imp_val + 0.1,
            i,
            f"Optimal: {opt}",
            ha="left",
            va="center",
            fontsize=8,
            fontweight="bold",
        )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(parameters, fontsize=9)
    ax.set_xlabel("Impact Level", fontweight="bold")
    ax.set_title("Parameter Sensitivity Analysis (Tornado Diagram)", fontweight="bold", pad=15)
    ax.set_xlim([-0.5, 4])
    ax.set_xticks([1, 2, 3])
    ax.set_xticklabels(["Low", "Medium", "High"])
    ax.grid(axis="x", alpha=0.3, linestyle="--")

    # Add legend
    legend_elements = [
        mpatches.Patch(facecolor=COLORS["critical"], edgecolor="black", label="High Impact"),
        mpatches.Patch(facecolor=COLORS["secondary"], edgecolor="black", label="Medium Impact"),
        mpatches.Patch(facecolor=COLORS["success"], edgecolor="black", label="Low Impact"),
    ]
    ax.legend(handles=legend_elements, loc="lower right", frameon=True)

    plt.tight_layout()
    save_figure(fig, "figure_7_sensitivity")


def generate_figure8_remediation():
    """Table VIII: Remediation Action Effectiveness"""
    print("\n" + "=" * 60)
    print("Generating Figure 8: Remediation Action Effectiveness")
    print("=" * 60)

    # Data from Table VIII
    actions = ["Scale Out", "Pod Restart", "Circuit Break", "Config Rollback", "Traffic Shift"]
    success_rate = [92, 88, 95, 97, 91]
    avg_time = [45, 30, 10, 120, 60]
    rollback_rate = [3, 5, 2, 1, 4]

    # VERSION A: Bubble Chart
    fig1, ax = plt.subplots(figsize=(8, 5))

    colors_actions = PALETTE_QUALITATIVE[:5]

    # Bubble sizes proportional to rollback rate (inverted - smaller is better)
    bubble_sizes = [(6 - r) * 100 for r in rollback_rate]

    scatter = ax.scatter(
        avg_time,
        success_rate,
        s=bubble_sizes,
        c=colors_actions,
        alpha=0.6,
        edgecolors="black",
        linewidth=2,
    )

    # Add labels
    for i, action in enumerate(actions):
        ax.annotate(
            f"{action}\n({rollback_rate[i]}% rollback)",
            (avg_time[i], success_rate[i]),
            xytext=(10, 10),
            textcoords="offset points",
            fontsize=8,
            bbox=dict(boxstyle="round,pad=0.5", facecolor=colors_actions[i], alpha=0.3),
        )

    ax.set_xlabel("Average Time (seconds)", fontweight="bold")
    ax.set_ylabel("Success Rate (%)", fontweight="bold")
    ax.set_title(
        "Remediation Action Effectiveness\n(Bubble size indicates low rollback rate)",
        fontweight="bold",
        pad=15,
    )
    ax.grid(True, alpha=0.3, linestyle="--")
    ax.set_ylim([85, 100])

    plt.tight_layout()
    save_figure(fig1, "figure_8a_remediation_bubble")

    # VERSION B: Grouped Bar Chart
    fig2, ax = plt.subplots(figsize=DOUBLE_COLUMN)

    x_pos = np.arange(len(actions))
    width = 0.25

    # Normalize avg_time to 0-100 scale for visualization
    time_norm = [(t / max(avg_time)) * 100 for t in avg_time]

    bars1 = ax.bar(
        x_pos - width,
        success_rate,
        width,
        label="Success Rate (%)",
        color=COLORS["success"],
        alpha=0.8,
        edgecolor="black",
        linewidth=0.5,
    )
    bars2 = ax.bar(
        x_pos,
        time_norm,
        width,
        label="Avg Time (normalized)",
        color=COLORS["primary"],
        alpha=0.8,
        edgecolor="black",
        linewidth=0.5,
    )
    bars3 = ax.bar(
        x_pos + width,
        rollback_rate,
        width,
        label="Rollback Rate (%)",
        color=COLORS["danger"],
        alpha=0.8,
        edgecolor="black",
        linewidth=0.5,
    )

    ax.set_xlabel("Action Type", fontweight="bold")
    ax.set_ylabel("Percentage / Normalized Score", fontweight="bold")
    ax.set_title("Remediation Action Effectiveness Metrics", fontweight="bold", pad=15)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(actions, rotation=15, ha="right", fontsize=8)
    ax.legend(loc="upper left", frameon=True, fontsize=8)
    ax.grid(axis="y", alpha=0.3, linestyle="--")

    # Add actual time values as text
    for i, t in enumerate(avg_time):
        ax.text(i, time_norm[i] + 2, f"{t}s", ha="center", fontsize=7)

    plt.tight_layout()
    save_figure(fig2, "figure_8b_remediation_bars")


# ============================================================================
# MAIN EXECUTION
# ============================================================================


def main():
    """Generate all publication figures"""
    print("\n" + "=" * 70)
    print(" " * 10 + "PUBLICATION-QUALITY FIGURE GENERATION")
    print(" " * 15 + "Dependency-OPS-Sentinel Research Paper")
    print("=" * 70)

    try:
        # Generate all figures
        generate_figure1_incident_types()
        generate_figure2_environments()
        generate_figure3_performance()
        generate_figure4_improvements()
        generate_figure5_ablation()
        generate_figure6_rca()
        generate_figure7_sensitivity()
        generate_figure8_remediation()

        print("\n" + "=" * 70)
        print(" " * 20 + "✓ ALL FIGURES GENERATED SUCCESSFULLY!")
        print("=" * 70)
        print(f"\nOutput Directory: {OUTPUT_BASE}")
        print("\nGenerated Files:")
        for fmt, path in OUTPUT_DIRS.items():
            files = list(path.glob("*"))
            print(f"  {fmt.upper()}: {len(files)} files in {path}")

        print("\n" + "=" * 70)
        print("Next Steps:")
        print("  1. Review all figures in the 'paper/figures/' directory")
        print("  2. Use PNG files (300 DPI) for paper submission")
        print("  3. Use PDF/SVG files for presentations")
        print("  4. See docs/PAPER_FIGURES_GUIDE.md for LaTeX integration")
        print("=" * 70 + "\n")

    except Exception as e:
        print(f"\n✗ Error generating visualizations: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
