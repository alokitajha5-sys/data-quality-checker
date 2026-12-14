# data-quality-checker

A small utility for finding common quality problems in long-format panel data (unit × time).

## What it checks

1. **Implausible zeros** — values that are zero where zero shouldn't happen (rainfall, population, etc.). Flags units whose zero count and share are both well above the panel baseline, so localised sensor failures stand out but columns where zero is normal are ignored.
2. **Year-on-year jumps** — within-unit changes between consecutive periods that exceed a multiple of the unit's own typical variation. Threshold uses the median absolute change at the unit level, so it's robust to outliers in level and sensitive to sudden breaks (sensor failure, boundary change, data-entry error).
3. **Gap patterns** — for each unit, which periods are missing and whether missingness is *start-loaded*, *end-loaded* or *sporadic*. The pattern matters: start-loaded is often a coverage issue, end-loaded a reporting lag, sporadic a reliability problem.

## Why this exists

I kept writing versions of these three checks every time I started a new panel-data project — DHS harmonisation across rounds, climate reanalysis fields, agricultural production series. This bundles them into one small, transparent tool with sensible defaults, so the first pass on any new dataset is one call instead of three ad-hoc scripts.

## Install

```bash
pip install -r requirements.txt
```

Depends on `pandas`, `numpy`, and `tabulate` (for markdown reports).

## Usage

```python
import pandas as pd
from checker import QualityChecker

df = pd.read_csv('your_panel.csv')

qc = QualityChecker(df, unit='district_id', time='year')
report = qc.run_all(
    columns=['rainfall_mm', 'ndvi', 'population'],
    zero_implausible=['rainfall_mm', 'population'],
)

print(report.summary())
report.to_markdown('reports/quality.md')
```

Every individual check also returns a plain `DataFrame`, so you can filter, join, or feed it into a larger QA pipeline:

```python
jumps = qc.check_year_on_year_jumps(['rainfall_mm'], jump_multiplier=8.0)
gaps = qc.summarise_gaps()
```

## Example

The repo includes a synthetic panel (20 districts × 15 years) with three planted issues:

- District **D003** has zero rainfall for 2012–2015 (sensor failure)
- District **D007** has an implausible population jump in 2017 (boundary change)
- Districts **D010**, **D012**, **D015** have different missingness patterns (start-loaded, end-loaded, sporadic)

Run it:

```bash
python make_example_data.py   # generates example_data.csv
python run_example.py         # runs checks, writes reports/example_report.md
```

The tool flags all three. Sample output:

```
Panel: 20 units x 15 periods
Columns checked: rainfall_mm, ndvi, population
Units flagged for implausible zeros: 1
Unit-period observations flagged for implausible jumps: 6
Units with any missing periods: 3
```

Full report in `reports/example_report.md`.

## Design notes

- **Robust by construction.** The jump threshold uses each unit's own median absolute change, not the panel mean. A single outlier doesn't shift the yardstick.
- **No black boxes.** Every flag comes from a transparent rule you can argue with. If a flag is wrong, you can see why and tune the threshold.
- **Returns data, not just prints.** Every check returns a DataFrame. You can filter, join, write to CSV, or feed into a bigger QA pipeline.
- **Side-effect free.** The checker never modifies the input DataFrame.

## Limitations

- Assumes long-format panel data (one row per unit-period). Wide format needs reshaping first.
- Checks are univariate. Multivariate outliers — a district with internally-plausible rainfall that is impossible for its climate zone — need a spatial or cluster-aware check.
- No automatic fix. The tool flags; you decide what to do.

## Author

Alokita Jha — [github.com/alokitajha5-sys](https://github.com/alokitajha5-sys)
