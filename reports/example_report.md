# Data quality report

**Panel:** 20 units x 15 periods

**Columns checked:** rainfall_mm, ndvi, population

## Implausible zeros

| column      | district_id   |   n_zero_at_unit |   share_zero_at_unit |   share_zero_in_panel |
|:------------|:--------------|-----------------:|---------------------:|----------------------:|
| rainfall_mm | D003          |                4 |                0.267 |                 0.014 |

## Implausible year-on-year jumps

| column      | district_id   |   year |            value |   previous_value |       abs_change |   unit_median_change |
|:------------|:--------------|-------:|-----------------:|-----------------:|-----------------:|---------------------:|
| population  | D007          |   2017 |      5.75282e+06 |      2.34663e+06 |      3.40619e+06 |              66700   |
| population  | D007          |   2018 |      2.39586e+06 |      5.75282e+06 |      3.35695e+06 |              66700   |
| population  | D005          |   2018 |      3.16026e+06 |      2.91198e+06 | 248281           |              36949   |
| population  | D010          |   2019 | 712425           | 663416           |  49009           |               9589   |
| rainfall_mm | D003          |   2016 |    850.2         |      0           |    850.2         |                138.1 |
| rainfall_mm | D003          |   2012 |      0           |    795.2         |    795.2         |                138.1 |

_(showing top 20 by absolute change)_

## Gap patterns

| district_id   |   n_present |   n_missing | pattern      | missing_periods   |
|:--------------|------------:|------------:|:-------------|:------------------|
| D010          |          12 |           3 | start-loaded | 2008,2009,2010    |
| D012          |          13 |           2 | end-loaded   | 2021,2022         |
| D015          |          13 |           2 | sporadic     | 2013,2018         |
| D001          |          15 |           0 | complete     |                   |
| D004          |          15 |           0 | complete     |                   |
| D003          |          15 |           0 | complete     |                   |
| D002          |          15 |           0 | complete     |                   |
| D005          |          15 |           0 | complete     |                   |
| D008          |          15 |           0 | complete     |                   |
| D007          |          15 |           0 | complete     |                   |
| D009          |          15 |           0 | complete     |                   |
| D006          |          15 |           0 | complete     |                   |
| D011          |          15 |           0 | complete     |                   |
| D013          |          15 |           0 | complete     |                   |
| D014          |          15 |           0 | complete     |                   |
| D016          |          15 |           0 | complete     |                   |
| D017          |          15 |           0 | complete     |                   |
| D018          |          15 |           0 | complete     |                   |
| D019          |          15 |           0 | complete     |                   |
| D020          |          15 |           0 | complete     |                   |
