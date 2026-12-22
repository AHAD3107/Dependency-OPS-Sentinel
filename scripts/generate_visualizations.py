"""
Generate visualizations for Dependency Ops Sentinel (DOS)

This script creates various graphs and charts to visualize:
- Service dependency graph
- System performance metrics
- Incident timeline
- Alert statistics
- Service health dashboard

ILLUSTRATIVE ONLY: none of these charts come from the DOS model. The time series and
incidents are drawn with `numpy.random`, and the comparison numbers (MTTD, MTTR, alert
reduction, false positives, before/after alert counts) are values written into this
script, not measurements.
For output from the DOS model, train it with `scripts/train_analyzer.py` and send
snapshots to `POST /analyze`, as `python -m dos_sentinel.demo` does.
"""

import json
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import seaborn as sns
from plotly.subplots import make_subplots

# Figures are written to docs/images/ so the documentation picks up regenerated versions
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "docs" / "images"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Set style
sns.set_style("whitegrid")
plt.rcParams["figure.figsize"] = (14, 8)
plt.rcParams["font.size"] = 10


# =============================
# 1. SERVICE DEPENDENCY GRAPH
# =============================
def create_dependency_graph():
    """Create and visualize the service dependency graph"""
    print("Creating service dependency graph...")

    # Create directed graph
    G = nx.DiGraph()

    # Define services
    services = [
        "api-gateway",
        "user-service",
        "product-service",
        "order-service",
        "payment-service",
        "inventory-service",
        "notification-service",
        "analytics-service",
        "search-service",
        "database",
        "cache",
    ]

    # Add nodes
    for service in services:
        G.add_node(service)

    # Define dependencies (edges)
    dependencies = [
        ("api-gateway", "user-service"),
        ("api-gateway", "product-service"),
        ("api-gateway", "order-service"),
        ("api-gateway", "search-service"),
        ("api-gateway", "cache"),
        ("user-service", "database"),
        ("user-service", "cache"),
        ("product-service", "database"),
        ("product-service", "cache"),
        ("product-service", "inventory-service"),
        ("order-service", "user-service"),
        ("order-service", "product-service"),
        ("order-service", "payment-service"),
        ("order-service", "inventory-service"),
        ("order-service", "notification-service"),
        ("order-service", "database"),
        ("payment-service", "database"),
        ("payment-service", "notification-service"),
        ("inventory-service", "database"),
        ("notification-service", "analytics-service"),
        ("search-service", "database"),
        ("search-service", "cache"),
        ("analytics-service", "database"),
    ]

    # Add edges
    G.add_edges_from(dependencies)

    # Create figure
    fig, ax = plt.subplots(1, 1, figsize=(16, 12))

    # Define node colors based on type
    node_colors = []
    for node in G.nodes():
        if node == "api-gateway":
            node_colors.append("#FF6B6B")  # Red for gateway
        elif node in ["database", "cache"]:
            node_colors.append("#4ECDC4")  # Teal for infrastructure
        elif "service" in node:
            node_colors.append("#95E1D3")  # Light green for services
        else:
            node_colors.append("#F8B500")  # Yellow for others

    # Calculate layout
    pos = nx.spring_layout(G, k=2, iterations=50, seed=42)

    # Draw network
    nx.draw_networkx_nodes(G, pos, node_color=node_colors, node_size=3000, alpha=0.9, ax=ax)
    nx.draw_networkx_labels(G, pos, font_size=9, font_weight="bold", ax=ax)
    nx.draw_networkx_edges(
        G,
        pos,
        edge_color="gray",
        arrows=True,
        arrowsize=20,
        arrowstyle="->",
        width=2,
        alpha=0.6,
        ax=ax,
    )

    # Add legend
    legend_elements = [
        mpatches.Patch(color="#FF6B6B", label="API Gateway"),
        mpatches.Patch(color="#95E1D3", label="Microservices"),
        mpatches.Patch(color="#4ECDC4", label="Infrastructure"),
    ]
    ax.legend(handles=legend_elements, loc="upper left", fontsize=12)

    ax.set_title(
        "Dependency Ops Sentinel - Service Dependency Graph\n11 Services with Real-time Monitoring",
        fontsize=16,
        fontweight="bold",
        pad=20,
    )
    ax.axis("off")

    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "service_dependency_graph.png", dpi=300, bbox_inches="tight")
    print("✓ Saved: service_dependency_graph.png")
    plt.close()


# =============================
# 2. PERFORMANCE METRICS
# =============================
def create_performance_metrics():
    """Create performance comparison charts"""
    print("Creating performance metrics visualization...")

    # Data
    metrics = [
        "MTTD\n(min)",
        "MTTR\n(min)",
        "Alert\nReduction\n(%)",
        "False\nPositives\n(%)",
        "Automation\n(%)",
    ]
    dos_values = [4.2, 90, 68, 2.1, 85]
    industry_values = [22.5, 360, 0, 20, 20]  # Industry averages

    # Create subplots
    fig, axes = plt.subplots(2, 3, figsize=(18, 10))
    fig.suptitle(
        "DOS Performance Metrics vs Industry Average", fontsize=18, fontweight="bold", y=0.98
    )

    # Flatten axes for easier iteration
    axes = axes.flatten()

    # Colors
    dos_color = "#4CAF50"
    industry_color = "#FF6B6B"

    # Plot each metric
    for i, (metric, dos_val, ind_val) in enumerate(zip(metrics, dos_values, industry_values)):
        ax = axes[i]

        # Create bars
        bars = ax.bar(
            ["DOS", "Industry\nAverage"],
            [dos_val, ind_val],
            color=[dos_color, industry_color],
            alpha=0.8,
            width=0.6,
        )

        # Add value labels on bars
        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                height,
                f"{height:.1f}",
                ha="center",
                va="bottom",
                fontweight="bold",
                fontsize=11,
            )

        # Calculate improvement
        if i < 2:  # Lower is better for MTTD and MTTR
            improvement = ((ind_val - dos_val) / ind_val) * 100
        else:
            improvement = dos_val - ind_val

        ax.set_title(f"{metric}\n{improvement:+.1f}% improvement", fontsize=12, fontweight="bold")
        ax.set_ylabel("Value", fontsize=10)
        ax.grid(axis="y", alpha=0.3)

    # Hide the last subplot (we only have 5 metrics)
    axes[5].axis("off")

    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "performance_metrics_comparison.png", dpi=300, bbox_inches="tight")
    print("✓ Saved: performance_metrics_comparison.png")
    plt.close()


# =============================
# 3. INCIDENT TIMELINE
# =============================
def create_incident_timeline():
    """Create incident timeline visualization"""
    print("Creating incident timeline...")

    # Simulate incident data
    np.random.seed(42)
    start_time = datetime.now() - timedelta(days=7)

    incidents = []
    incident_types = [
        "CPU Spike",
        "Memory Leak",
        "Network Latency",
        "Error Rate",
        "Cascading Failure",
        "Deployment Issue",
    ]
    services = ["api-gateway", "payment-service", "order-service", "user-service", "database"]
    severities = ["Critical", "High", "Medium", "Low"]

    # Generate 20 incidents over 7 days
    for i in range(20):
        incident_time = start_time + timedelta(
            days=np.random.randint(0, 7),
            hours=np.random.randint(0, 24),
            minutes=np.random.randint(0, 60),
        )

        incidents.append(
            {
                "time": incident_time,
                "type": np.random.choice(incident_types),
                "service": np.random.choice(services),
                "severity": np.random.choice(severities, p=[0.1, 0.3, 0.4, 0.2]),
                "duration": np.random.randint(5, 120),  # minutes
                "detected_in": np.random.uniform(2, 8),  # minutes
                "resolved_in": np.random.uniform(30, 150),  # minutes
            }
        )

    incidents.sort(key=lambda x: x["time"])

    # Create figure
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 10))
    fig.suptitle("Incident Timeline - Last 7 Days", fontsize=16, fontweight="bold")

    # Plot 1: Incident occurrence
    colors = {"Critical": "#D32F2F", "High": "#FF6B6B", "Medium": "#FFA726", "Low": "#66BB6A"}

    for incident in incidents:
        color = colors[incident["severity"]]
        ax1.scatter(
            incident["time"],
            incident["service"],
            c=color,
            s=200,
            alpha=0.7,
            edgecolors="black",
            linewidth=1,
        )

    ax1.set_ylabel("Service", fontsize=12, fontweight="bold")
    ax1.set_xlabel("Time", fontsize=12, fontweight="bold")
    ax1.set_title("Incident Distribution Across Services", fontsize=13, pad=10)
    ax1.grid(True, alpha=0.3)

    # Create legend
    legend_elements = [
        mpatches.Patch(color=color, label=severity) for severity, color in colors.items()
    ]
    ax1.legend(handles=legend_elements, loc="upper right", title="Severity")

    # Plot 2: Detection and Resolution times
    detection_times = [inc["detected_in"] for inc in incidents]
    resolution_times = [inc["resolved_in"] for inc in incidents]
    incident_numbers = list(range(1, len(incidents) + 1))

    ax2.plot(
        incident_numbers,
        detection_times,
        "o-",
        label="Detection Time",
        color="#2196F3",
        linewidth=2,
        markersize=6,
    )
    ax2.plot(
        incident_numbers,
        resolution_times,
        "s-",
        label="Resolution Time",
        color="#FF6B6B",
        linewidth=2,
        markersize=6,
    )
    ax2.axhline(y=4.2, color="#4CAF50", linestyle="--", linewidth=2, label="Target MTTD (4.2 min)")
    ax2.axhline(y=90, color="#FFA726", linestyle="--", linewidth=2, label="Target MTTR (90 min)")

    ax2.set_xlabel("Incident Number", fontsize=12, fontweight="bold")
    ax2.set_ylabel("Time (minutes)", fontsize=12, fontweight="bold")
    ax2.set_title("Detection and Resolution Times", fontsize=13, pad=10)
    ax2.legend(loc="upper right")
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "incident_timeline.png", dpi=300, bbox_inches="tight")
    print("✓ Saved: incident_timeline.png")
    plt.close()


# =============================
# 4. REAL-TIME METRICS DASHBOARD
# =============================
def create_realtime_dashboard():
    """Create simulated real-time metrics dashboard"""
    print("Creating real-time metrics dashboard...")

    # Generate time series data
    np.random.seed(42)
    time_points = 100
    time = pd.date_range(start="2025-10-23 18:00:00", periods=time_points, freq="30s")

    # Generate realistic metrics
    cpu_base = 35
    mem_base = 45
    latency_base = 50
    error_base = 0.5

    # Simulate spike at 40% mark
    spike_start = 40
    spike_end = 55

    cpu_usage = np.random.normal(cpu_base, 5, time_points)
    cpu_usage[spike_start:spike_end] = np.random.normal(85, 3, spike_end - spike_start)

    memory_usage = np.random.normal(mem_base, 3, time_points)
    memory_usage[spike_start:spike_end] = np.random.normal(75, 2, spike_end - spike_start)

    latency = np.random.normal(latency_base, 10, time_points)
    latency[spike_start:spike_end] = np.random.normal(200, 20, spike_end - spike_start)

    error_rate = np.random.normal(error_base, 0.2, time_points)
    error_rate[spike_start:spike_end] = np.random.normal(5, 0.5, spike_end - spike_start)
    error_rate = np.maximum(error_rate, 0)  # Ensure no negative values

    # Create dashboard
    fig, axes = plt.subplots(2, 2, figsize=(16, 10))
    fig.suptitle(
        "Real-Time Service Metrics Dashboard - payment-service", fontsize=16, fontweight="bold"
    )

    # CPU Usage
    ax = axes[0, 0]
    ax.plot(time, cpu_usage, color="#2196F3", linewidth=2)
    ax.fill_between(time, cpu_usage, alpha=0.3, color="#2196F3")
    ax.axhline(y=80, color="#FF6B6B", linestyle="--", linewidth=2, label="Threshold (80%)")
    ax.axvspan(time[spike_start], time[spike_end - 1], alpha=0.2, color="red", label="Incident")
    ax.set_title("CPU Usage (%)", fontsize=13, fontweight="bold")
    ax.set_ylabel("Percentage", fontsize=11)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left")

    # Memory Usage
    ax = axes[0, 1]
    ax.plot(time, memory_usage, color="#4CAF50", linewidth=2)
    ax.fill_between(time, memory_usage, alpha=0.3, color="#4CAF50")
    ax.axhline(y=85, color="#FF6B6B", linestyle="--", linewidth=2, label="Threshold (85%)")
    ax.axvspan(time[spike_start], time[spike_end - 1], alpha=0.2, color="red")
    ax.set_title("Memory Usage (%)", fontsize=13, fontweight="bold")
    ax.set_ylabel("Percentage", fontsize=11)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left")

    # Latency
    ax = axes[1, 0]
    ax.plot(time, latency, color="#FF9800", linewidth=2)
    ax.fill_between(time, latency, alpha=0.3, color="#FF9800")
    ax.axhline(y=100, color="#FF6B6B", linestyle="--", linewidth=2, label="Threshold (100ms)")
    ax.axvspan(time[spike_start], time[spike_end - 1], alpha=0.2, color="red")
    ax.set_title("Response Latency (ms)", fontsize=13, fontweight="bold")
    ax.set_ylabel("Milliseconds", fontsize=11)
    ax.set_xlabel("Time", fontsize=11)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left")

    # Error Rate
    ax = axes[1, 1]
    ax.plot(time, error_rate, color="#E91E63", linewidth=2)
    ax.fill_between(time, error_rate, alpha=0.3, color="#E91E63")
    ax.axhline(y=1, color="#FF6B6B", linestyle="--", linewidth=2, label="Threshold (1%)")
    ax.axvspan(time[spike_start], time[spike_end - 1], alpha=0.2, color="red")
    ax.set_title("Error Rate (%)", fontsize=13, fontweight="bold")
    ax.set_ylabel("Percentage", fontsize=11)
    ax.set_xlabel("Time", fontsize=11)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left")

    # Rotate x-axis labels
    for ax in axes.flatten():
        ax.tick_params(axis="x", rotation=45)

    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "realtime_metrics_dashboard.png", dpi=300, bbox_inches="tight")
    print("✓ Saved: realtime_metrics_dashboard.png")
    plt.close()


# =============================
# 5. ALERT STATISTICS
# =============================
def create_alert_statistics():
    """Create alert statistics visualization"""
    print("Creating alert statistics...")

    fig, axes = plt.subplots(2, 2, figsize=(16, 10))
    fig.suptitle("Alert Management Statistics", fontsize=16, fontweight="bold")

    # 1. Alerts by Type
    ax = axes[0, 0]
    alert_types = [
        "CPU Spike",
        "Memory\nLeak",
        "Network\nLatency",
        "Error Rate",
        "Cascading\nFailure",
        "Deployment",
    ]
    alert_counts = [45, 32, 28, 52, 15, 22]
    colors_bar = ["#2196F3", "#4CAF50", "#FF9800", "#E91E63", "#9C27B0", "#00BCD4"]

    bars = ax.bar(alert_types, alert_counts, color=colors_bar, alpha=0.8)
    ax.set_title("Alerts by Type (Last 30 Days)", fontsize=13, fontweight="bold")
    ax.set_ylabel("Count", fontsize=11)
    ax.grid(axis="y", alpha=0.3)

    # Add value labels
    for bar in bars:
        height = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            height,
            f"{int(height)}",
            ha="center",
            va="bottom",
            fontweight="bold",
        )

    # 2. Alert Severity Distribution
    ax = axes[0, 1]
    severities = ["Critical", "High", "Medium", "Low"]
    severity_counts = [18, 58, 94, 24]
    colors_pie = ["#D32F2F", "#FF6B6B", "#FFA726", "#66BB6A"]

    wedges, texts, autotexts = ax.pie(
        severity_counts, labels=severities, colors=colors_pie, autopct="%1.1f%%", startangle=90
    )
    for autotext in autotexts:
        autotext.set_color("white")
        autotext.set_fontweight("bold")
        autotext.set_fontsize(11)
    ax.set_title("Alert Severity Distribution", fontsize=13, fontweight="bold")

    # 3. Alert Volume Over Time
    ax = axes[1, 0]
    days = pd.date_range(start="2025-10-16", end="2025-10-23", freq="D")
    before_dos = [165, 178, 155, 192, 171, 188, 168, 175]
    after_dos = [52, 48, 61, 55, 49, 58, 51, 54]

    x = np.arange(len(days))
    width = 0.35

    bars1 = ax.bar(
        x - width / 2,
        before_dos[: len(days)],
        width,
        label="Before DOS",
        color="#FF6B6B",
        alpha=0.8,
    )
    bars2 = ax.bar(
        x + width / 2, after_dos[: len(days)], width, label="After DOS", color="#4CAF50", alpha=0.8
    )

    ax.set_title("Daily Alert Volume Comparison", fontsize=13, fontweight="bold")
    ax.set_ylabel("Alert Count", fontsize=11)
    ax.set_xlabel("Date", fontsize=11)
    ax.set_xticks(x)
    ax.set_xticklabels([d.strftime("%m/%d") for d in days], rotation=45)
    ax.legend()
    ax.grid(axis="y", alpha=0.3)

    # 4. Alert Response Times
    ax = axes[1, 1]
    response_categories = ["< 5 min", "5-15 min", "15-30 min", "> 30 min"]
    response_counts = [142, 38, 12, 2]
    colors_response = ["#4CAF50", "#8BC34A", "#FFA726", "#FF6B6B"]

    bars = ax.barh(response_categories, response_counts, color=colors_response, alpha=0.8)
    ax.set_title("Alert Response Times", fontsize=13, fontweight="bold")
    ax.set_xlabel("Count", fontsize=11)
    ax.grid(axis="x", alpha=0.3)

    # Add value labels
    for bar in bars:
        width = bar.get_width()
        ax.text(
            width,
            bar.get_y() + bar.get_height() / 2.0,
            f"{int(width)}",
            ha="left",
            va="center",
            fontweight="bold",
            fontsize=11,
        )

    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "alert_statistics.png", dpi=300, bbox_inches="tight")
    print("✓ Saved: alert_statistics.png")
    plt.close()


# =============================
# 6. INTERACTIVE PLOTLY CHART
# =============================
def create_interactive_chart():
    """Create interactive service health chart using Plotly"""
    print("Creating interactive service health chart...")

    # Generate data
    services = [
        "api-gateway",
        "user-service",
        "product-service",
        "order-service",
        "payment-service",
        "inventory-service",
        "notification-service",
    ]
    time_points = 50
    timestamps = pd.date_range(start="2025-10-23 18:00:00", periods=time_points, freq="1min")

    # Create figure with subplots
    fig = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=(
            "CPU Usage Across Services",
            "Memory Usage Across Services",
            "Request Latency",
            "Error Rates",
        ),
        specs=[
            [{"type": "scatter"}, {"type": "scatter"}],
            [{"type": "scatter"}, {"type": "scatter"}],
        ],
    )

    # Generate and plot data for each service
    colors = ["#2196F3", "#4CAF50", "#FF9800", "#E91E63", "#9C27B0", "#00BCD4", "#FF6B6B"]

    for i, service in enumerate(services):
        # CPU data
        cpu = np.random.normal(35 + i * 3, 5, time_points)
        fig.add_trace(
            go.Scatter(
                x=timestamps, y=cpu, name=service, line=dict(color=colors[i], width=2), mode="lines"
            ),
            row=1,
            col=1,
        )

        # Memory data
        memory = np.random.normal(45 + i * 2, 3, time_points)
        fig.add_trace(
            go.Scatter(
                x=timestamps,
                y=memory,
                name=service,
                line=dict(color=colors[i], width=2),
                mode="lines",
                showlegend=False,
            ),
            row=1,
            col=2,
        )

        # Latency data
        latency = np.random.normal(50 + i * 10, 10, time_points)
        fig.add_trace(
            go.Scatter(
                x=timestamps,
                y=latency,
                name=service,
                line=dict(color=colors[i], width=2),
                mode="lines",
                showlegend=False,
            ),
            row=2,
            col=1,
        )

        # Error rate data
        errors = np.random.exponential(0.5 + i * 0.1, time_points)
        fig.add_trace(
            go.Scatter(
                x=timestamps,
                y=errors,
                name=service,
                line=dict(color=colors[i], width=2),
                mode="lines",
                showlegend=False,
            ),
            row=2,
            col=2,
        )

    # Update layout
    fig.update_layout(
        title_text="Interactive Service Health Dashboard",
        title_font_size=20,
        height=800,
        showlegend=True,
        hovermode="x unified",
    )

    # Update axes
    fig.update_xaxes(title_text="Time", row=2, col=1)
    fig.update_xaxes(title_text="Time", row=2, col=2)
    fig.update_yaxes(title_text="CPU (%)", row=1, col=1)
    fig.update_yaxes(title_text="Memory (%)", row=1, col=2)
    fig.update_yaxes(title_text="Latency (ms)", row=2, col=1)
    fig.update_yaxes(title_text="Error Rate (%)", row=2, col=2)

    # Save as HTML
    fig.write_html(OUTPUT_DIR / "interactive_service_health.html")
    print("✓ Saved: interactive_service_health.html")


# =============================
# MAIN EXECUTION
# =============================
def main():
    """Main function to generate all visualizations"""
    print("\n" + "=" * 60)
    print("  DEPENDENCY OPS SENTINEL - VISUALIZATION GENERATOR")
    print("  Illustrative only: random and hard-coded data, not DOS model output.")
    print("=" * 60 + "\n")

    try:
        create_dependency_graph()
        create_performance_metrics()
        create_incident_timeline()
        create_realtime_dashboard()
        create_alert_statistics()
        create_interactive_chart()

        print("\n" + "=" * 60)
        print("  ✓ ALL VISUALIZATIONS GENERATED SUCCESSFULLY!")
        print("=" * 60)
        print(f"\nGenerated files in {OUTPUT_DIR}:")
        print("  1. service_dependency_graph.png")
        print("  2. performance_metrics_comparison.png")
        print("  3. incident_timeline.png")
        print("  4. realtime_metrics_dashboard.png")
        print("  5. alert_statistics.png")
        print("  6. interactive_service_health.html (open in browser)")
        print("\n")

    except Exception as e:
        print(f"\n✗ Error generating visualizations: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
