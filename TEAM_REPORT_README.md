# Team Report - Interactive Jupyter Notebook

**File:** `TEAM_REPORT.ipynb`
**Type:** Executable Jupyter Notebook
**Purpose:** Comprehensive analysis report for sharing with the team

## Overview

This interactive Jupyter notebook combines all findings from the Slack sessions analysis into a single, executable report that can be:
- ✅ Executed to regenerate all visualizations
- ✅ Exported to PDF for distribution
- ✅ Shared with stakeholders
- ✅ Modified and customized

## Features

### 📊 Complete Analysis Coverage
- **55 total cells** (23 markdown, 32 code)
- Data overview and metrics
- Agent performance analysis
- User behavior patterns
- Conversation topic modeling
- Function/tool usage analysis
- Text analysis and word clouds
- Temporal patterns
- Key insights and recommendations

### 🎨 Rich Visualizations
All 28 visualizations from the analysis embedded:
- Response time distributions
- Activity heatmaps
- Topic breakdowns
- User segmentation
- Function call patterns
- Word clouds
- Temporal trends

### 📈 Interactive Tables
- Data overview summary
- Response time metrics
- Topic breakdown
- Function usage statistics
- User segmentation

## How to Use

### Option 1: View in Jupyter Lab (Recommended)

```bash
# Navigate to project directory
cd /path/to/agent-observability-experiments

# Launch Jupyter Lab
jupyter lab TEAM_REPORT.ipynb
```

This opens the notebook in an interactive environment where you can:
- Execute cells individually
- Modify analysis parameters
- Add your own analysis
- Re-run entire notebook

### Option 2: View in Jupyter Notebook

```bash
jupyter notebook TEAM_REPORT.ipynb
```

### Option 3: View in VS Code
1. Open `TEAM_REPORT.ipynb` in VS Code
2. VS Code will automatically detect it as a notebook
3. Click "Run All" to execute

### Option 4: Convert to PDF

```bash
# Install nbconvert if not already installed
pip install nbconvert

# Convert to PDF
jupyter nbconvert --to pdf TEAM_REPORT.ipynb

# This creates: TEAM_REPORT.pdf
```

### Option 5: Convert to HTML

```bash
# Convert to standalone HTML
jupyter nbconvert --to html TEAM_REPORT.ipynb

# This creates: TEAM_REPORT.html (shareable via email/web)
```

### Option 6: Convert to Slides

```bash
# Convert to reveal.js slides for presentations
jupyter nbconvert --to slides TEAM_REPORT.ipynb

# This creates: TEAM_REPORT.slides.html
```

## Executing the Notebook

### First Time Setup

```bash
# Ensure all dependencies are installed
uv pip install pandas numpy matplotlib seaborn jupyter ipython

# Or use pip
pip install pandas numpy matplotlib seaborn jupyter ipython
```

### Run All Cells

In Jupyter Lab/Notebook:
1. Click **Kernel** → **Restart & Run All**
2. Wait for all cells to execute (~10-15 seconds)
3. All visualizations will be displayed inline

### Cell by Cell

- Click on a cell and press `Shift + Enter` to execute
- Review output before proceeding to next cell
- Modify code as needed for custom analysis

## What's Included

### Section 1: Executive Summary
- Key highlights and metrics
- High-level overview

### Section 2: Data Loading
- Load pre-computed metrics
- Display data overview table

### Section 3: Agent Performance
- Response time analysis
- Message patterns
- Message length comparison

### Section 4: User Behavior
- Activity heatmaps
- User segmentation
- Temporal patterns

### Section 5: Topic Analysis
- 5 topics identified via LDA
- Topic persistence analysis
- Topic transitions
- User journey mapping

### Section 6: Function Usage
- Function call distribution
- Coverage analysis
- Critical findings

### Section 7: Text Analysis
- User query word clouds
- Agent response patterns
- Common phrases (bigrams)

### Section 8: Temporal Patterns
- Weekly activity
- Topics over time
- Hourly distributions

### Section 9: Insights & Recommendations
- What's working well
- Critical issues
- High/medium priority recommendations

### Section 10: Methodology
- Data sources
- Analytical methods
- Tools used
- Reproducibility notes

## Customization

### Modify Visualizations

All charts can be customized by editing the code cells. For example:

```python
# Change figure size
plt.rcParams['figure.figsize'] = (14, 8)

# Change color palette
sns.set_palette("Set2")
```

### Add Your Own Analysis

Insert new code cells to add custom analysis:
- Click between existing cells
- Press `B` to create new cell below
- Press `M` to convert to markdown (for text)
- Press `Y` to convert to code (for Python)

### Filter Data

Modify loading cells to filter by date, user, or other criteria:

```python
# Example: Filter to specific date range
filtered_data = data[
    (data['date'] >= '2026-02-01') &
    (data['date'] <= '2026-02-14')
]
```

## Export Options

### PDF Export (Best for Distribution)

```bash
# High quality PDF
jupyter nbconvert --to pdf TEAM_REPORT.ipynb --no-input

# --no-input hides code cells, shows only output
```

### HTML Export (Best for Web/Email)

```bash
# Standalone HTML file
jupyter nbconvert --to html TEAM_REPORT.ipynb

# Opens in any browser
open TEAM_REPORT.html
```

### Presentation Export

```bash
# Create interactive slides
jupyter nbconvert --to slides TEAM_REPORT.ipynb --post serve

# Automatically opens in browser
```

### Markdown Export

```bash
# Convert to markdown (for documentation)
jupyter nbconvert --to markdown TEAM_REPORT.ipynb
```

## Sharing with Team

### Option A: Share Notebook File
1. Share `TEAM_REPORT.ipynb` directly
2. Recipients need Jupyter installed
3. They can execute and explore

### Option B: Share PDF
1. Export to PDF (see above)
2. Share PDF file
3. Static, non-interactive
4. Best for stakeholders who don't code

### Option C: Share HTML
1. Export to HTML
2. Share HTML file or host on web
3. Interactive but not executable
4. No installation needed

### Option D: Share via nbviewer
1. Upload notebook to GitHub
2. Share nbviewer link: `https://nbviewer.org/github/[user]/[repo]/blob/[branch]/TEAM_REPORT.ipynb`
3. Anyone can view in browser
4. No installation needed

### Option E: Share via Google Colab
1. Upload to Google Drive
2. Open with Google Colab
3. Share Colab link
4. Recipients can execute in browser
5. No local installation needed

## Troubleshooting

### Issue: Cells Don't Execute
**Solution:** Ensure kernel is running
- Click **Kernel** → **Restart**
- Try executing again

### Issue: Images Don't Display
**Solution:** Check image paths are correct
```python
# Use relative paths
display(Image('docs/figures/slack_sessions/chart.png'))
```

### Issue: Missing Dependencies
**Solution:** Install required packages
```bash
uv pip install pandas numpy matplotlib seaborn jupyter ipython
```

### Issue: PDF Export Fails
**Solution:** Install additional dependencies
```bash
# For PDF export
uv pip install nbconvert pandoc

# On Mac, may also need:
brew install pandoc
```

## Advanced Usage

### Add Interactive Widgets

```python
from ipywidgets import interact, widgets

@interact(user=widgets.Dropdown(options=user_list))
def show_user_stats(user):
    # Display stats for selected user
    pass
```

### Add Plotly for Interactive Charts

```python
import plotly.express as px

fig = px.bar(data, x='topic', y='count')
fig.show()
```

### Export Specific Sections

```python
# Export only cells with specific tags
jupyter nbconvert --to pdf TEAM_REPORT.ipynb --TagRemovePreprocessor.remove_cell_tags='{"exclude"}'
```

## File Structure

```
TEAM_REPORT.ipynb           # Main report notebook
├── docs/
│   ├── slack_sessions_metrics.json      # EDA metrics
│   ├── topic_analysis_results.json      # Topic metrics
│   └── figures/
│       ├── slack_sessions/              # EDA visualizations (21 charts)
│       └── topic_analysis/              # Topic visualizations (7 charts)
└── scripts/
    ├── eda_slack_sessions.py           # EDA analysis script
    └── topic_deep_dive.py              # Topic analysis script
```

## Maintenance

### Updating with New Data

1. Re-run analysis scripts:
   ```bash
   python scripts/eda_slack_sessions.py
   python scripts/topic_deep_dive.py
   ```

2. Open notebook and execute all cells:
   ```bash
   jupyter lab TEAM_REPORT.ipynb
   ```

3. Review updated results
4. Export to PDF if needed

### Version Control

```bash
# Clear output before committing (optional)
jupyter nbconvert --clear-output --inplace TEAM_REPORT.ipynb

# Commit
git add TEAM_REPORT.ipynb
git commit -m "Update team report"
```

## Best Practices

1. **Clear Outputs Before Sharing Code**
   - Reduces file size
   - Removes sensitive data in outputs

2. **Document Changes**
   - Add markdown cells explaining modifications
   - Keep original structure intact

3. **Test Before Sharing**
   - Run "Restart & Run All" to ensure it executes cleanly
   - Check all visualizations display correctly

4. **Use Relative Paths**
   - Makes notebook portable
   - Works regardless of installation location

## Support

For questions or issues:
- **Technical Details:** See `docs/slack_sessions_eda_report.md`
- **Topic Analysis:** See `docs/topic_deep_dive_report.md`
- **Analysis Index:** See `docs/ANALYSIS_INDEX.md`

---

**Created:** February 25, 2026
**Notebook Version:** 1.0
**Dependencies:** pandas, numpy, matplotlib, seaborn, jupyter, ipython
