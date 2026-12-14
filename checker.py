"""Data quality checks for panel data.

Three checks for panel data in long format (unit x time):

  1. Implausible zeros - values that are zero in contexts where zero
     is implausible (e.g. rainfall, population). Flags units with too
     many zeros against the panel distribution.
  2. Year-on-year jumps - within-unit changes between consecutive
     periods that exceed a configurable multiple of the unit's own
     typical variation. Robust to outliers in level, sensitive to
     sudden breaks.
  3. Gap patterns - which units are missing which periods, and whether
     missingness is start-loaded, end-loaded or sporadic.

Typical use:

    from checker import QualityChecker

    qc = QualityChecker(df, unit='district_id', time='year')
    report = qc.run_all(
        columns=['rainfall_mm', 'ndvi', 'population'],
        zero_implausible=['rainfall_mm', 'population'],
    )
    print(report.summary())
    report.to_markdown('reports/quality.md')
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

import numpy as np
import pandas as pd


@dataclass
class QualityReport:
    """Container for flagged issues from a QualityChecker run."""

    zero_flags: pd.DataFrame = field(default_factory=pd.DataFrame)
    jump_flags: pd.DataFrame = field(default_factory=pd.DataFrame)
    gap_summary: pd.DataFrame = field(default_factory=pd.DataFrame)
    n_units: int = 0
    n_periods: int = 0
    columns_checked: list = field(default_factory=list)

    def summary(self) -> str:
        """Short text summary of findings."""
        n_gap_units = (
            (self.gap_summary['n_missing'] > 0).sum()
            if len(self.gap_summary)
            else 0
        )
        lines = [
            f"Panel: {self.n_units} units x {self.n_periods} periods",
            f"Columns checked: {', '.join(self.columns_checked)}",
            f"Units flagged for implausible zeros: {len(self.zero_flags)}",
            f"Unit-period observations flagged for implausible jumps: "
            f"{len(self.jump_flags)}",
            f"Units with any missing periods: {n_gap_units}",
        ]
        return "\n".join(lines)

    def to_markdown(self, path: str) -> None:
        """Write a human-readable report to a markdown file."""
        with open(path, 'w') as f:
            f.write("# Data quality report\n\n")
            f.write(
                f"**Panel:** {self.n_units} units "
                f"x {self.n_periods} periods\n\n"
            )
            f.write(
                f"**Columns checked:** {', '.join(self.columns_checked)}\n\n"
            )

            f.write("## Implausible zeros\n\n")
            if len(self.zero_flags):
                f.write(self.zero_flags.to_markdown(index=False))
                f.write("\n\n")
            else:
                f.write("No units flagged.\n\n")

            f.write("## Implausible year-on-year jumps\n\n")
            if len(self.jump_flags):
                top = self.jump_flags.head(20)
                f.write(top.to_markdown(index=False))
                f.write("\n\n_(showing top 20 by absolute change)_\n\n")
            else:
                f.write("No observations flagged.\n\n")

            f.write("## Gap patterns\n\n")
            if len(self.gap_summary):
                f.write(self.gap_summary.to_markdown(index=False))
            f.write("\n")


class QualityChecker:
    """Runs quality checks on long-format panel data."""

    def __init__(self, df: pd.DataFrame, unit: str, time: str):
        if unit not in df.columns:
            raise ValueError(f"unit column '{unit}' not in dataframe")
        if time not in df.columns:
            raise ValueError(f"time column '{time}' not in dataframe")
        self.df = df.sort_values([unit, time]).reset_index(drop=True)
        self.unit = unit
        self.time = time

    def check_implausible_zeros(
        self,
        columns: Sequence[str],
        min_zero_count: int = 3,
        multiplier_over_panel: float = 3.0,
    ) -> pd.DataFrame:
        """Flag units with suspiciously many zeros compared to the panel.

        A unit is flagged for a column when BOTH hold:
          - it has at least ``min_zero_count`` zero observations
          - its zero share is at least ``multiplier_over_panel`` times the
            panel-wide zero share for that column (with a small floor so
            a panel with no zeros doesn't divide by zero)

        This catches localised sensor failures and reporting gaps while
        ignoring columns where zero is normal (e.g. some NDVI readings).
        """
        flags = []
        for col in columns:
            if col not in self.df.columns:
                continue
            is_zero = (self.df[col] == 0)
            panel_zero_share = is_zero.mean()
            panel_floor = max(panel_zero_share, 1.0 / len(self.df))
            grouped = (
                self.df.assign(_z=is_zero.astype(int))
                .groupby(self.unit)['_z']
            )
            counts = grouped.sum()
            shares = grouped.mean()
            flagged = counts.index[
                (counts >= min_zero_count)
                & (shares >= multiplier_over_panel * panel_floor)
            ]
            for u in flagged:
                flags.append({
                    'column': col,
                    self.unit: u,
                    'n_zero_at_unit': int(counts[u]),
                    'share_zero_at_unit': round(float(shares[u]), 3),
                    'share_zero_in_panel': round(float(panel_zero_share), 3),
                })
        return pd.DataFrame(flags)

    def check_year_on_year_jumps(
        self,
        columns: Sequence[str],
        jump_multiplier: float = 5.0,
    ) -> pd.DataFrame:
        """Flag within-unit year-on-year changes that exceed a threshold.

        Threshold is ``jump_multiplier`` x the median absolute change for
        that unit. Robust to level outliers, sensitive to sudden breaks
        (sensor failure, boundary change, data-entry error).
        """
        flags = []
        for col in columns:
            if col not in self.df.columns:
                continue
            tmp = self.df.sort_values([self.unit, self.time]).copy()
            tmp['_prev'] = tmp.groupby(self.unit)[col].shift(1)
            tmp['_abs_change'] = (tmp[col] - tmp['_prev']).abs()
            unit_median = (
                tmp.groupby(self.unit)['_abs_change']
                .transform(lambda s: s.median())
            )
            threshold = jump_multiplier * unit_median
            is_flag = (tmp['_abs_change'] > threshold) & (unit_median > 0)
            flagged = tmp.loc[is_flag].copy()
            flagged['unit_median_change'] = unit_median.loc[flagged.index]
            for _, row in flagged.iterrows():
                flags.append({
                    'column': col,
                    self.unit: row[self.unit],
                    self.time: row[self.time],
                    'value': row[col],
                    'previous_value': row['_prev'],
                    'abs_change': round(float(row['_abs_change']), 3),
                    'unit_median_change': round(
                        float(row['unit_median_change']), 3
                    ),
                })
        result = pd.DataFrame(flags)
        if len(result):
            result = result.sort_values('abs_change', ascending=False)
        return result

    def summarise_gaps(self) -> pd.DataFrame:
        """For each unit, report missing periods and the pattern."""
        all_periods = sorted(self.df[self.time].unique())
        records = []
        for unit, group in self.df.groupby(self.unit):
            present = set(group[self.time].unique())
            missing = [p for p in all_periods if p not in present]
            if not missing:
                pattern = 'complete'
            elif all(p < min(present) for p in missing):
                pattern = 'start-loaded'
            elif all(p > max(present) for p in missing):
                pattern = 'end-loaded'
            else:
                pattern = 'sporadic'
            records.append({
                self.unit: unit,
                'n_present': len(present),
                'n_missing': len(missing),
                'pattern': pattern,
                'missing_periods': ','.join(str(p) for p in missing),
            })
        return pd.DataFrame(records).sort_values(
            'n_missing', ascending=False
        ).reset_index(drop=True)

    def run_all(
        self,
        columns: Sequence[str],
        zero_implausible: Sequence[str] = (),
    ) -> QualityReport:
        """Run every check and return a QualityReport."""
        return QualityReport(
            zero_flags=self.check_implausible_zeros(zero_implausible),
            jump_flags=self.check_year_on_year_jumps(columns),
            gap_summary=self.summarise_gaps(),
            n_units=self.df[self.unit].nunique(),
            n_periods=self.df[self.time].nunique(),
            columns_checked=list(columns),
        )
