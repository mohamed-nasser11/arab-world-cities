# Data quality report (raw data, before cleaning)

Written by `src/discovery.py`. Figures of the same data: `figures/4_missing_values.png` and `figures/5_population_before_after.png`.

## Rows

| Source | Rows |
|---|---|
| GeoNames, whole world | 34,274 |
| GeoNames, Arab League | 1,622 |
| Wikipedia table | 46 |
| Open-Meteo, daily rows | 468,295 (1,283 cities) |

## Defects found

| Defect | Count |
|---|---|
| Population of 0 (whole world / Arab cities) | 3 / 0 |
| Duplicate GeoNames IDs | 0 |
| Rows sharing name and country with another row | 4 |
| `dem` = -9999 (code for "no data") | 2 |
| Rows that are a section of a city (PPLX) | 79 |
| Wikipedia cells with a footnote in the founding date | 32 |
| Wikipedia rows without a population year | 46 |
| Missing daily temperatures | 0 |

## Missing-value policy

1. A missing value stays missing. We never invent a number.
2. A code that means "no data" becomes missing: population 0 and `dem` -9999.
3. `elevation` is 98.46% missing, so we use `dem` (height from a digital elevation model), which GeoNames gives for almost every city.
4. Columns that are almost empty (`cc2`, `admin3_code`, `admin4_code`) are not published.
5. A city without weather or without a Wikipedia match is kept, with empty cells.

## Missing values per column (GeoNames, Arab cities)

|                   |   missing |   missing_% |
|:------------------|----------:|------------:|
| geonameid         |         0 |        0    |
| name              |         0 |        0    |
| asciiname         |         0 |        0    |
| alternatenames    |        84 |        5.18 |
| latitude          |         0 |        0    |
| longitude         |         0 |        0    |
| feature_class     |         0 |        0    |
| feature_code      |         0 |        0    |
| country_code      |         0 |        0    |
| cc2               |      1619 |       99.82 |
| admin1_code       |         1 |        0.06 |
| admin2_code       |       888 |       54.75 |
| admin3_code       |      1191 |       73.43 |
| admin4_code       |      1622 |      100    |
| population        |         0 |        0    |
| elevation         |      1597 |       98.46 |
| dem               |         0 |        0    |
| timezone          |         0 |        0    |
| modification_date |         0 |        0    |

## Ranges (GeoNames, Arab cities)

|       |   latitude |   longitude |       population |   elevation |      dem |
|:------|-----------:|------------:|-----------------:|------------:|---------:|
| count |    1622    |     1622    |   1622           |       25    |  1622    |
| mean  |      29.7  |       23.93 | 141570           |      551.12 |   305.06 |
| std   |       7.62 |       20.08 | 459009           |      602.8  |   545.87 |
| min   |     -12.29 |      -17.04 |  15030           |        0    | -9999    |
| 25%   |      26.28 |        5.04 |  26830           |      174    |    20    |
| 50%   |      31.93 |       31.14 |  45080           |      400    |   109    |
| 75%   |      35.23 |       40.72 |  97478.8         |      760    |   519    |
| max   |      37.27 |       59.53 |      9.60692e+06 |     2800    |  2626    |

## Ranges (daily temperature, °C)

|       |   temp_mean |   temp_max |   temp_min |
|:------|------------:|-----------:|-----------:|
| count |   468295    |  468295    |  468295    |
| mean  |       22.39 |      28.48 |      16.92 |
| std   |        8.13 |       8.86 |       7.55 |
| min   |       -9.3  |      -4.6  |     -15.1  |
| 25%   |       15.9  |      21.5  |      11.1  |
| 50%   |       22.6  |      28.7  |      17.2  |
| 75%   |       28.5  |      35.4  |      22.5  |
| max   |       44.2  |      52.4  |      39.1  |
