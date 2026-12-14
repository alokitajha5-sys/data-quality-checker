"""Run data-quality-checker on the synthetic example data."""

import os

import pandas as pd

from checker import QualityChecker


def main() -> None:
    df = pd.read_csv('example_data.csv')

    qc = QualityChecker(df, unit='district_id', time='year')
    report = qc.run_all(
        columns=['rainfall_mm', 'ndvi', 'population'],
        zero_implausible=['rainfall_mm', 'population'],
    )

    print(report.summary())
    print()

    os.makedirs('reports', exist_ok=True)
    report.to_markdown('reports/example_report.md')
    print("Full report written to reports/example_report.md")


if __name__ == '__main__':
    main()
