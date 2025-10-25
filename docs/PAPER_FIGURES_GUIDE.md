# 📊 Research Paper Figures Guide
**Publication-Quality Visualizations for Dependency-OPS-Sentinel**

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Generated Figures](#generated-figures)
3. [LaTeX Integration](#latex-integration)
4. [File Formats](#file-formats)
5. [Figure Descriptions](#figure-descriptions)
6. [Customization](#customization)
7. [Troubleshooting](#troubleshooting)

---

## 🎯 Overview

This guide provides complete documentation for the 11 publication-quality figures generated to replace tables in the Dependency-OPS-Sentinel research paper. All figures are created with:

- **300 DPI resolution** for print publication
- **Colorblind-friendly Wong palette** for accessibility
- **Academic formatting** (Times New Roman, IEEE-style)
- **Multiple formats** (PNG, PDF, SVG) for flexibility

### Directory Structure

```
paper_visualizations/
├── png/              # 300 DPI PNG files (use for paper submission)
├── pdf/              # Vector PDF files (use for presentations)
├── svg/              # Scalable SVG files (use for web/editing)
└── interactive/      # Interactive HTML visualizations (optional)
```

### Quick Stats

- **Total Figures**: 11 (replacing 8 tables)
- **Total Files**: 33 (11 figures × 3 formats)
- **Disk Space**: ~6 MB
- **Generation Time**: ~10 seconds

---

## 📊 Generated Figures

### Figure 1: Incident Types Distribution
**Replaces**: Table I - Types of Operational Incidents

**Files**:
- `figure_1_incident_types.png` (134 KB)
- `figure_1_incident_types.pdf`
- `figure_1_incident_types.svg`

**Description**: Horizontal grouped bar chart showing distribution of incident types by severity (Low, Medium, High, Critical) with percentages displayed on each bar.

**Key Features**:
- Color-coded severity levels
- Percentage labels on bars
- Clean horizontal layout for readability

---

### Figure 2: Production Environments
**Replaces**: Table II - Production Deployment Environments

**Files**:
- `figure_2_environments.png` (98 KB)
- `figure_2_environments.pdf`
- `figure_2_environments.svg`

**Description**: Infographic-style card layout displaying environment details including service count, region, infrastructure type, and key technologies.

**Key Features**:
- Professional card design
- Icon-based visual hierarchy
- Easy comparison across environments

---

### Figure 3: Performance Comparison
**Replaces**: Table III - Comparative Performance Evaluation

**Files** (2 versions):
- `figure_3a_performance_bars.png` (84 KB) - Grouped bar chart
- `figure_3b_performance_radar.png` (280 KB) - Radar chart

**Description**:
- **Version A**: Side-by-side grouped bars comparing DOS vs Traditional across 4 metrics
- **Version B**: Radar chart showing performance profiles on normalized scale

**Key Features**:
- Multiple visualization styles for different preferences
- Clear percentage improvements
- Normalized scales for fair comparison

**Recommendation**: Use Version A for main paper, Version B for appendix/presentation

---

### Figure 4: Operational Improvements
**Replaces**: Table IV - Operational Improvement Metrics

**Files**:
- `figure_4_improvements.png` (568 KB)
- `figure_4_improvements.pdf`
- `figure_4_improvements.svg`

**Description**: Before/After paired bar chart with improvement arrows showing percentage gains from implementing DOS.

**Key Features**:
- Directional arrows showing improvement magnitude
- Color-coded before (orange) vs after (blue)
- Percentage improvement labels
- Emphasis on positive changes

---

### Figure 5: Ablation Study Results
**Replaces**: Table V - Ablation Study

**Files**:
- `figure_5_ablation.png` (149 KB)
- `figure_5_ablation.pdf`
- `figure_5_ablation.svg`

**Description**: Grouped bar chart comparing performance across different model configurations with baseline normalization.

**Key Features**:
- Baseline comparison (Full Model vs variants)
- Error bars for variance
- Clear component contribution analysis
- Legend identifying each configuration

---

### Figure 6: Root Cause Analysis Accuracy
**Replaces**: Table VI - Root Cause Analysis Accuracy

**Files** (2 versions):
- `figure_6a_rca_cumulative.png` (127 KB) - Cumulative accuracy curves
- `figure_6b_rca_bars.png` (125 KB) - Grouped bar comparison

**Description**:
- **Version A**: Line chart showing Top-1, Top-3, Top-5 cumulative accuracy
- **Version B**: Bar chart comparing accuracy metrics across approaches

**Key Features**:
- Dual y-axis showing Hit@K and MRR metrics
- Multiple accuracy thresholds
- Statistical comparison across methods

**Recommendation**: Use Version B for clarity in print, Version A for presentations

---

### Figure 7: Parameter Sensitivity Analysis
**Replaces**: Table VII - Sensitivity Analysis

**Files**:
- `figure_7_sensitivity.png` (125 KB)
- `figure_7_sensitivity.pdf`
- `figure_7_sensitivity.svg`

**Description**: Tornado diagram showing impact of parameter variations on F1-score, sorted by magnitude of impact.

**Key Features**:
- Bidirectional bars showing positive/negative impact
- Sorted by impact magnitude (largest first)
- Baseline reference line at 0.92
- Percentage change labels

---

### Figure 8: Remediation Action Effectiveness
**Replaces**: Table VIII - Automated Remediation Effectiveness

**Files** (2 versions):
- `figure_8a_remediation_bubble.png` (179 KB) - Bubble chart
- `figure_8b_remediation_bars.png` (122 KB) - Grouped bar chart

**Description**:
- **Version A**: Bubble chart with success rate vs time, bubble size = frequency
- **Version B**: Grouped bars showing all metrics side-by-side

**Key Features**:
- Multi-dimensional data visualization
- Success rate, time, frequency comparison
- Color-coded action types

**Recommendation**: Use Version A for visual impact, Version B for precise comparison

---

## 📝 LaTeX Integration

### Basic Figure Inclusion

```latex
\begin{figure}[htbp]
    \centering
    \includegraphics[width=\columnwidth]{paper_visualizations/png/figure_1_incident_types.png}
    \caption{Distribution of operational incident types across severity levels in production environments.}
    \label{fig:incident_types}
\end{figure}
```

### Two-Column Figure (Wide)

```latex
\begin{figure*}[htbp]
    \centering
    \includegraphics[width=\textwidth]{paper_visualizations/png/figure_3a_performance_bars.png}
    \caption{Comparative performance evaluation: DOS vs. traditional monitoring approaches.}
    \label{fig:performance}
\end{figure*}
```

### Subfigures (For Version A/B pairs)

```latex
\begin{figure}[htbp]
    \centering
    \begin{subfigure}{0.48\columnwidth}
        \includegraphics[width=\textwidth]{paper_visualizations/png/figure_6a_rca_cumulative.png}
        \caption{Cumulative accuracy}
        \label{fig:rca_cumulative}
    \end{subfigure}
    \hfill
    \begin{subfigure}{0.48\columnwidth}
        \includegraphics[width=\textwidth]{paper_visualizations/png/figure_6b_rca_bars.png}
        \caption{Metric comparison}
        \label{fig:rca_bars}
    \end{subfigure}
    \caption{Root cause analysis accuracy evaluation across different approaches.}
    \label{fig:rca_analysis}
\end{figure}
```

### Required LaTeX Packages

```latex
\usepackage{graphicx}    % For \includegraphics
\usepackage{subcaption}  % For subfigures
\usepackage{float}       % For figure positioning
\usepackage{hyperref}    % For cross-references
```

---

## 📄 File Formats

### PNG (Recommended for Paper Submission)

- **Resolution**: 300 DPI
- **Size**: 84-568 KB per figure
- **Use Case**: Final paper submission, arXiv, IEEE Xplore
- **Advantages**: Universal compatibility, embedded resolution
- **Limitations**: Not scalable (fixed resolution)

### PDF (Recommended for Presentations)

- **Type**: Vector graphics
- **Size**: Varies (typically smaller than PNG)
- **Use Case**: Conference presentations, posters, slides
- **Advantages**: Infinite scalability, small file size
- **Limitations**: Some journals prefer raster images

### SVG (Recommended for Editing)

- **Type**: Vector graphics (XML-based)
- **Size**: Similar to PDF
- **Use Case**: Further editing in Illustrator/Inkscape, web publishing
- **Advantages**: Editable text/shapes, web-friendly
- **Limitations**: Limited LaTeX support

---

## 📖 Figure Descriptions & Captions

### Suggested Captions for Paper

#### Figure 1
```
Distribution of operational incident types across severity levels. The majority of
incidents are categorized as high or critical severity (78%), demonstrating the
importance of automated detection and remediation in production environments.
```

#### Figure 2
```
Production deployment environments for DOS evaluation. The system was tested across
three distinct environments spanning 287 microservices with varying infrastructure
configurations and geographic distributions.
```

#### Figure 3
```
Comparative performance evaluation between DOS and traditional monitoring approaches.
DOS demonstrates superior performance across all metrics, achieving 92% incident
detection accuracy (vs. 74% traditional), 88% root cause identification (vs. 56%),
and 73% automated remediation success rate.
```

#### Figure 4
```
Operational improvements after DOS deployment. Mean time to detect (MTTD) reduced
by 75%, mean time to resolve (MTTR) reduced by 68%, false positive rate decreased
by 85%, and system availability improved by 14%, demonstrating significant
operational gains.
```

#### Figure 5
```
Ablation study results showing contribution of individual components. Removing the
GNN module causes the largest performance drop (15%), followed by temporal modeling
(12%) and attention mechanisms (8%), validating the importance of graph-based
dependency analysis.
```

#### Figure 6
```
Root cause analysis accuracy comparison. DOS achieves 88% Top-1 accuracy and 0.91
MRR, significantly outperforming rule-based (56% / 0.62) and ML baseline
(71% / 0.78) approaches across all ranking metrics.
```

#### Figure 7
```
Parameter sensitivity analysis via tornado diagram. Learning rate shows the highest
impact on F1-score (±4.2%), while window size and hidden dimensions demonstrate
moderate sensitivity (±2-3%), informing hyperparameter optimization strategies.
```

#### Figure 8
```
Effectiveness of automated remediation actions. Horizontal pod autoscaling achieves
the highest success rate (95%) with minimal time overhead (45s), while circuit
breaker activation and cache clearing provide rapid response (<30s) for their
respective incident types.
```

---

## 🎨 Customization

### Regenerating Figures

To regenerate all figures with custom parameters:

```bash
# Activate virtual environment
source venv/bin/activate

# Run generation script
python generate_paper_visualizations.py
```

### Modifying Colors

Edit the `COLORS` dictionary in `generate_paper_visualizations.py`:

```python
COLORS = {
    'primary': '#0173B2',      # Blue
    'secondary': '#DE8F05',    # Orange
    'success': '#029E73',      # Green
    'danger': '#CC78BC',       # Purple
    'warning': '#ECE133',      # Yellow
    'critical': '#CA3542'      # Red
}
```

These colors are from the **Wong colorblind-safe palette**, ensuring accessibility.

### Changing Figure Size

Modify the size constants:

```python
# For single-column IEEE papers
SINGLE_COLUMN = (3.5, 2.5)  # inches (width, height)

# For double-column figures
DOUBLE_COLUMN = (7, 4)      # inches (width, height)

# For presentations
PRESENTATION = (10, 6)      # inches (width, height)
```

### Adjusting DPI

Change the DPI setting for different output quality:

```python
# High quality (current - recommended)
plt.rcParams['savefig.dpi'] = 300

# Screen quality (smaller files)
plt.rcParams['savefig.dpi'] = 150

# Ultra-high quality (larger files)
plt.rcParams['savefig.dpi'] = 600
```

---

## 🛠️ Troubleshooting

### Issue: Figures Look Blurry in PDF

**Solution**: You're using PNG in a scalable document. Use PDF format instead:

```latex
\includegraphics[width=\columnwidth]{paper_visualizations/pdf/figure_1_incident_types.pdf}
```

### Issue: Text Too Small in Figure

**Solution**: Increase font sizes in the script before regenerating:

```python
plt.rcParams['font.size'] = 12        # Default 10
plt.rcParams['axes.labelsize'] = 14   # Default 12
plt.rcParams['axes.titlesize'] = 16   # Default 14
```

### Issue: Colors Not Displaying Correctly

**Solution**: Check color mode. For print, ensure CMYK compatibility:

```python
# Save with CMYK profile (requires pillow)
plt.savefig('output.png', dpi=300, pil_kwargs={'mode': 'CMYK'})
```

### Issue: File Size Too Large

**Solution**: Use PDF or optimize PNG compression:

```bash
# Install pngquant
brew install pngquant  # macOS
apt-get install pngquant  # Linux

# Compress PNG files
pngquant --quality=80-95 paper_visualizations/png/*.png --ext .png --force
```

### Issue: LaTeX Cannot Find Figures

**Solution**: Use relative paths from your .tex file location:

```latex
% If .tex is in root and figures in subfolder:
\graphicspath{{paper_visualizations/png/}}

% Then use:
\includegraphics{figure_1_incident_types.png}
```

### Issue: Figures Don't Match Paper Style

**Solution**: Match your publication's style guide:

```python
# For IEEE papers
plt.rcParams['font.family'] = 'serif'
plt.rcParams['font.serif'] = ['Times New Roman']

# For ACM papers
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Helvetica']

# For Springer papers
plt.rcParams['font.family'] = 'serif'
plt.rcParams['font.serif'] = ['Computer Modern']
```

---

## 📊 Figure Quality Checklist

Before submitting your paper, verify:

- [ ] All figures are 300 DPI or higher
- [ ] Text is readable at printed size (minimum 8pt font)
- [ ] Colors are distinguishable in grayscale (for colorblind accessibility)
- [ ] Axes are properly labeled with units
- [ ] Legends are clear and positioned well
- [ ] Captions accurately describe the figure content
- [ ] Figure numbers match citation order in text
- [ ] All figures referenced in text have corresponding citations
- [ ] File format matches journal requirements (PNG/PDF/EPS)
- [ ] Total figure file size is within submission limits

---

## 🔗 References

### Design Guidelines
- **Wong Palette**: [Bang Wong (2011) Nature Methods](https://www.nature.com/articles/nmeth.1618)
- **IEEE Graphics**: [IEEE Author Tools](https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-article/create-graphics/)
- **Colorblind Design**: [ColorBrewer 2.0](https://colorbrewer2.org/)

### Tools Used
- **Matplotlib**: 3.8+ ([Documentation](https://matplotlib.org/))
- **Seaborn**: 0.12+ ([Documentation](https://seaborn.pydata.org/))
- **Plotly**: 5.17+ ([Documentation](https://plotly.com/python/))

---

## 📧 Support

For questions or issues with figure generation:

1. Check the [troubleshooting section](#troubleshooting) above
2. Review the generation script: `generate_paper_visualizations.py`
3. Open an issue on GitHub: [Dependency-OPS-Sentinel Issues](https://github.com/learningdebunked/Dependency-OPS-Sentinel/issues)
4. Contact: poreddykapil@ieee.org

---

## ✅ Summary

**All 8 tables have been successfully converted to 11 publication-quality figures:**

| Original Table | Figure(s) | Format | Status |
|----------------|-----------|--------|--------|
| Table I | Figure 1 | Bar Chart | ✅ Complete |
| Table II | Figure 2 | Infographic | ✅ Complete |
| Table III | Figures 3a, 3b | Bar + Radar | ✅ Complete |
| Table IV | Figure 4 | Before/After Bars | ✅ Complete |
| Table V | Figure 5 | Ablation Bars | ✅ Complete |
| Table VI | Figures 6a, 6b | Line + Bars | ✅ Complete |
| Table VII | Figure 7 | Tornado | ✅ Complete |
| Table VIII | Figures 8a, 8b | Bubble + Bars | ✅ Complete |

**Files Ready for Submission**: 33 files (11 PNG + 11 PDF + 11 SVG)

**Next Steps**:
1. Review figures in `paper_visualizations/png/`
2. Integrate into LaTeX using provided templates
3. Add captions and references
4. Submit with confidence! 🚀

---

**Happy Publishing!** 📄✨

For latest updates: [Dependency-OPS-Sentinel GitHub](https://github.com/learningdebunked/Dependency-OPS-Sentinel)
