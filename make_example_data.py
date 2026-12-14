"""Generate synthetic panel data with planted quality issues.

Produces a district x year panel for 20 districts over 15 years with
three variables: rainfall_mm, ndvi, population.

Planted issues the checker should catch:
  - District D003 has zero rainfall for 2012-2015 (sensor failure)
  - District D007 has an implausible population jump in 2017 (boundary change)
  - District D010 is missing 2008-2010 (start-loaded)
  - District D012 is missing 2021-2022 (end-loaded)
  - District D015 is missing 2013 and 2018 (sporadic)
"""

import numpy as np
import pandas as pd


def make_synthetic_panel(seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    districts = [f"D{i:03d}" for i in range(1, 21)]
    years = list(range(2008, 2023))

    rows = []
    for d in districts:
        base_rain = rng.uniform(600, 1500)
        base_ndvi = rng.uniform(0.3, 0.7)
        base_pop = rng.uniform(5e5, 3e6)
        for y in years:
            rain = base_rain * rng.normal(1.0, 0.15)
            ndvi = base_ndvi + rng.normal(0, 0.05)
            pop = (
                base_pop
                * (1 + 0.012 * (y - 2008))
                * rng.normal(1.0, 0.02)
            )
            rows.append({
                'district_id': d,
                'year': y,
                'rainfall_mm': round(max(0, rain), 1),
                'ndvi': round(float(np.clip(ndvi, 0, 1)), 3),
                'population': int(pop),
            })

    df = pd.DataFrame(rows)

    # Issue 1: sensor failure - zero rainfall for D003 2012-2015.
    mask = (df['district_id'] == 'D003') & df['year'].between(2012, 2015)
    df.loc[mask, 'rainfall_mm'] = 0.0

    # Issue 2: boundary change - D007 population doubles in 2017.
    mask = (df['district_id'] == 'D007') & (df['year'] == 2017)
    df.loc[mask, 'population'] = int(
        df.loc[mask, 'population'].iloc[0] * 2.5
    )

    # Issue 3: missing periods.
    to_drop = (
        ((df['district_id'] == 'D010') & df['year'].between(2008, 2010))
        | ((df['district_id'] == 'D012') & df['year'].between(2021, 2022))
        | ((df['district_id'] == 'D015') & df['year'].isin([2013, 2018]))
    )
    df = df.loc[~to_drop].reset_index(drop=True)

    return df.sort_values(['district_id', 'year']).reset_index(drop=True)


if __name__ == '__main__':
    df = make_synthetic_panel()
    df.to_csv('example_data.csv', index=False)
    print(f"Wrote example_data.csv with {len(df)} rows.")
