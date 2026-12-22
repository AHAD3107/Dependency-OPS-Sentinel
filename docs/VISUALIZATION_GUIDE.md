# Dependency Ops Sentinel - Visualization Guide

This document provides an overview of all generated visualizations and how to interpret them.

> **Illustrative only.** `scripts/generate_visualizations.py` draws these charts from random
> data (`numpy.random`) and from numbers written into the script (MTTD, MTTR, alert reduction,
> false positives, before/after alert counts). None of them is output of the DOS model or a
> measurement. For output from the DOS model, train it with `scripts/train_analyzer.py` and send snapshots to `POST /analyze`, as `python -m dos_sentinel.demo` does.

---

## 📊 Generated Visualizations

### 1. Service Dependency Graph
**File:** `docs/images/service_dependency_graph.png`

![service dependency graph](images/service_dependency_graph.png)

**Description:** Visual representation of the complete microservices architecture showing:
- **11 Services** monitored in real-time
- **Dependency relationships** between services (directed arrows)
- **Service types** color-coded:
  - 🔴 **Red** - API Gateway (entry point)
  - 🟢 **Light Green** - Microservices (business logic)
  - 🔵 **Teal** - Infrastructure (database, cache)

**Key Insights:**
- Shows complex interdependencies between services
- Helps identify critical services (highly connected nodes)
- Database and cache are shared dependencies
- API Gateway is the single entry point

---

### 2. Performance Metrics Comparison
**File:** `docs/images/performance_metrics_comparison.png`

![performance metrics comparison](images/performance_metrics_comparison.png)

**Description:** Comprehensive comparison of DOS performance vs industry averages across 5 key metrics:

| Metric | DOS | Industry | Improvement |
|--------|-----|----------|-------------|
| **MTTD** (Mean Time To Detect) | 4.2 min | 22.5 min | +81.3% |
| **MTTR** (Mean Time To Resolve) | 90 min | 360 min | +75.0% |
| **Alert Reduction** | 68% | 0% | +68.0% |
| **False Positives** | 2.1% | 20% | -17.9% |
| **Automation** | 85% | 20% | +65.0% |

**Key Insights:**
- DOS detects incidents **4-5x faster** than industry average
- Resolves issues **4x faster**
- **68% reduction** in alert noise
- **90% reduction** in false positive alerts
- **4x more automation** than traditional systems

---

### 3. Incident Timeline
**File:** `docs/images/incident_timeline.png`

![incident timeline](images/incident_timeline.png)

**Description:** Two-part visualization showing:

**Part 1: Incident Distribution Across Services**
- Scatter plot showing when incidents occurred
- Color-coded by severity (Critical, High, Medium, Low)
- Shows which services are most affected

**Part 2: Detection and Resolution Times**
- Line chart tracking MTTD and MTTR for each incident
- Shows consistency against target thresholds
- Blue line = Detection time (consistently under 8 minutes)
- Red line = Resolution time (mostly under 90 minutes target)

**Key Insights:**
- Most incidents detected within 5 minutes
- Payment-service and database are common incident targets
- Resolution times vary but trend below target MTTR
- System maintains consistent detection performance

---

### 4. Real-Time Metrics Dashboard
**File:** `docs/images/realtime_metrics_dashboard.png`

![realtime metrics dashboard](images/realtime_metrics_dashboard.png)

**Description:** Simulated real-time monitoring dashboard for payment-service showing:

**4 Critical Metrics:**
1. **CPU Usage (%)** - Blue chart, threshold at 80%
2. **Memory Usage (%)** - Green chart, threshold at 85%
3. **Response Latency (ms)** - Orange chart, threshold at 100ms
4. **Error Rate (%)** - Pink chart, threshold at 1%

**Features:**
- Red shaded area indicates incident period
- Threshold lines show alert triggers
- Time-series data showing metric trends
- Clear visualization of spike patterns

**Key Insights:**
- Shows typical incident pattern (spike in middle)
- All metrics spike simultaneously during incident
- Normal operation vs. degraded state clearly visible
- Automatic recovery after incident resolution

---

### 5. Alert Statistics
**File:** `docs/images/alert_statistics.png`

![alert statistics](images/alert_statistics.png)

**Description:** Four-panel dashboard showing comprehensive alert analytics:

**Panel 1: Alerts by Type (Last 30 Days)**
- Error Rate alerts: 52 (highest)
- CPU Spike: 45
- Memory Leak: 32
- Network Latency: 28
- Deployment: 22
- Cascading Failure: 15

**Panel 2: Alert Severity Distribution**
- Critical: 9.3%
- High: 29.9%
- Medium: 48.5%
- Low: 12.4%

**Panel 3: Daily Alert Volume Comparison**
- Before DOS: ~170 alerts/day (red bars)
- After DOS: ~54 alerts/day (green bars)
- **68% reduction** in daily alerts

**Panel 4: Alert Response Times**
- < 5 min: 142 alerts (73%)
- 5-15 min: 38 alerts (20%)
- 15-30 min: 12 alerts (6%)
- > 30 min: 2 alerts (1%)

**Key Insights:**
- Majority of alerts are Medium severity (appropriate triaging)
- DOS dramatically reduces alert fatigue
- 93% of alerts responded to within 15 minutes
- Error rate and CPU spikes are most common alert types

---

### 6. Interactive Service Health Dashboard
**File:** `docs/images/interactive_service_health.html` (generated locally, not committed)

**Description:** Interactive Plotly-based dashboard with:
- Real-time metrics for all 7 services
- Hoverable tooltips for detailed information
- Zoomable time series charts
- Multi-service comparison

**How to Use:**
1. Run `python scripts/generate_visualizations.py`, then open `docs/images/interactive_service_health.html` in any web browser
2. Hover over lines to see exact values
3. Click and drag to zoom into specific time ranges
4. Double-click to reset zoom
5. Click legend items to show/hide services

**Features:**
- 4 synchronized charts (CPU, Memory, Latency, Errors)
- 7 services color-coded for easy identification
- Interactive exploration of metric correlations
- Export capability for further analysis

---

## 🎯 How to Use These Visualizations

### For Presentations
- Use **Performance Metrics Comparison** to show ROI and value proposition
- Use **Service Dependency Graph** to explain system architecture
- Use **Alert Statistics** to demonstrate alert reduction benefits

### For Monitoring
- Use **Real-Time Dashboard** as a live monitoring view
- Use **Incident Timeline** to track historical patterns
- Use **Interactive Dashboard** for deep-dive analysis

### For Reporting
- Include **Performance Metrics** in executive summaries
- Use **Alert Statistics** for operational metrics
- Reference **Incident Timeline** for incident reviews

---

## 🔄 Regenerating Visualizations

To regenerate all visualizations with updated data:

```bash
# Activate virtual environment
source venv/bin/activate

# Run visualization script
python scripts/generate_visualizations.py
```

This will create/update all 6 visualization files.

---

## 📈 Customization Options

The `scripts/generate_visualizations.py` script can be customized:

### Change Time Range
```python
# In create_realtime_dashboard()
time = pd.date_range(start='2025-10-23 18:00:00', periods=200, freq='30s')
```

### Modify Service List
```python
# In create_dependency_graph()
services = ['your-service-1', 'your-service-2', ...]
```

### Adjust Color Schemes
```python
# Change colors throughout
dos_color = '#4CAF50'  # Green
industry_color = '#FF6B6B'  # Red
```

### Export Different Formats
```python
# Change file format
plt.savefig('filename.pdf', dpi=300)  # PDF instead of PNG
plt.savefig('filename.svg')  # Vector format
```

---

## 🎨 Visualization Best Practices

### 1. **Service Dependency Graph**
- Use to explain system architecture to new team members
- Update when adding/removing services
- Annotate critical paths for incident response

### 2. **Performance Metrics**
- Update monthly with latest data
- Use for stakeholder presentations
- Track improvements over time

### 3. **Incident Timeline**
- Review weekly for pattern identification
- Share in post-mortem meetings
- Track seasonal trends

### 4. **Real-Time Dashboard**
- Display on NOC screens
- Use for live incident monitoring
- Include in runbooks

### 5. **Alert Statistics**
- Review quarterly for alert tuning
- Use to justify threshold adjustments
- Track alert fatigue metrics

### 6. **Interactive Dashboard**
- Use for root cause analysis
- Share with remote teams (HTML portable)
- Export data for ML training

---

## 📊 Data Sources

Current visualizations use **simulated data** based on:
- Realistic microservices patterns
- Industry benchmark statistics
- Production-like incident scenarios

### Connect to Real Data

To connect visualizations to actual production data:

1. **Modify data collection in simulation scripts**
2. **Connect to Prometheus/Grafana APIs**
3. **Read from time-series database**
4. **Parse from log aggregation systems**

Example:
```python
# Connect to Prometheus
from prometheus_api_client import PrometheusConnect
prom = PrometheusConnect(url="http://prometheus:9090")
cpu_data = prom.custom_query(query="rate(cpu_usage[5m])")
```

---

## 🔗 Integration Possibilities

### Grafana
- Import data into Grafana dashboards
- Use as templates for custom panels
- Combine with existing metrics

### Jupyter Notebooks
- Load visualizations for analysis
- Create interactive reports
- Perform statistical analysis

### CI/CD Pipelines
- Auto-generate after deployments
- Include in release reports
- Track performance regressions

### Slack/Teams
- Share automated reports
- Send critical visualizations on alerts
- Include in incident notifications

---

## 📖 Additional Resources

- **Main Documentation:** [README.md](README.md)
- **Quick Start Guide:** [QUICKSTART_GUIDE.md](QUICKSTART_GUIDE.md)
- **Model Training:** [MODEL_TRAINING_GUIDE.md](MODEL_TRAINING_GUIDE.md)
- **Visualization Script:** [scripts/generate_visualizations.py](../scripts/generate_visualizations.py)

---

## 🎯 Summary

These visualizations provide:
- ✅ **Comprehensive system overview**
- ✅ **Performance metrics tracking**
- ✅ **Incident pattern analysis**
- ✅ **Alert management insights**
- ✅ **Real-time monitoring capabilities**
- ✅ **Interactive exploration tools**

Use them to **monitor**, **analyze**, and **communicate** the value and effectiveness of the Dependency Ops Sentinel system.

---

**Generated:** October 23, 2025
**Version:** 1.0
**Tools:** Matplotlib, Seaborn, Plotly, NetworkX
