# Project 13: Arab World Cities Dataset

One clean table of 1,500+ Arab cities with population, elevation, time zone and the climate of 2025. The data comes from three sources, goes through a six-stage Python pipeline, and can be explored in an interactive dashboard.

![Dashboard: overview page](docs/overview.png)

## 1. Question

How do the cities of the Arab world compare in population, elevation, time zone and climate in 2025?
**Personal twist:** which Egyptian cities were hottest in summer 2025 (June to August)?

## 2. Sources

| Source | What it contains | Main defects |
|---|---|---|
| [GeoNames cities15000](https://download.geonames.org/export/dump/) (file) | Cities above 15,000 people | No header row, alternate names in one cell, population 0, -9999 elevation, city sections listed as cities |
| [Open-Meteo historical API](https://open-meteo.com/en/docs/historical-weather-api) (API) | Daily temperature for 2025 | Parallel lists, one request per city, daily request limit |
| [Wikipedia: largest cities in the Arab world](https://en.wikipedia.org/wiki/List_of_largest_cities_in_the_Arab_world) (scraped) | 46 large urban areas | Footnotes, different spellings, no population year |

More detail: [reports/source_evaluation.md](reports/source_evaluation.md).

## 3. How to run

Python 3.12 or newer. No API key is needed.

```
pip install -r requirements.txt
python src/pipeline.py
```

This one command checks the raw files against the manifest and runs the 6 stages offline.

| Command | What it does |
|---|---|
| `python src/pipeline.py --stage cleaning` | Runs one stage only, from saved data |
| `python src/pipeline.py --download` | First downloads the raw files that are missing |
| `python src/pipeline.py --sample 10` | Tests the download on 10 cities, without touching the raw files |
| `python src/trace.py 360630` | Traces one final row (Cairo) back to its raw records |
| `python -m pytest tests` | Tests the text and pattern functions |
| `streamlit run app/dashboard.py` | Opens the dashboard: map by month, city profile with its climate twin, city comparison, summer heat in Egypt, and the evidence for each project step |

`notebooks/Project_13_Arab_World_Cities.ipynb` shows the same code stage by stage with its output.

**On Windows,** if `python` is not recognized, write `py -3.13` instead of `python`, and `py -3.13 -m streamlit run app/dashboard.py` for the dashboard.

### Dashboard

| City profile and its climate twin | Compare cities | Summer heat in Egypt |
|---|---|---|
| ![City profile](docs/city_profile.png) | ![Compare cities](docs/compare_cities.png) | ![Summer heat in Egypt](docs/egypt_summer_heat.png) |

### Folders

```
src/         one module for each stage, and pipeline.py that runs them all
app/         the dashboard
data/        raw (never edited), interim, rejected (with reasons), reference, final
reports/     quality, integration and validation reports, change log, figures
notebooks/   the six stages in one notebook, with output
tests/       tests of the text and pattern functions
docs/        dashboard screenshots
```

## 4. Row counts

<!-- counts -->
| Source | Raw rows | Rejected or unused | Final rows |
|---|---|---|---|
| GeoNames | 34,274 | 32,652 not Arab + 96 not a city or duplicate | 1,526 |
| Wikipedia | 46 | 0 | 46 |
| Open-Meteo (daily rows) | 468,295 | 32,120 (days of rejected places) | 436,175 |

The final dataset has **1,526 rows and 25 columns**. 1,195 cities have weather and 331 do not.
<!-- /counts -->

## 5. Key cleaning decisions

1. **Population 0 becomes missing.** No city has zero people; 0 means "unknown". None of our Arab cities has it, but the rule protects the next download.
2. **Elevation comes from `dem`.** The `elevation` column is 98% empty. The code -9999 becomes missing.
3. **Sections of a city are rejected** (code PPLX, for example Heliopolis), because each city must have one row. East Jerusalem is kept: it is the only record of the city in the file.
4. **Duplicates:** same name, country, governorate and population means the same city, and the newest record stays. The two Egyptian cities called Badr are in different governorates, so both stay. Another 15 pairs are one city under two spellings (Turaif and Ţurayf): we looked at close neighbours, checked them by hand and listed them in `config.yaml`.
5. **Names are matched only inside the same country,** with a threshold of 90. Between 75 and 90 a person must decide. Alternate names are used too, because "Mecca" and "Makkah" score only 36.
6. **GeoNames population is the main one** and Wikipedia is a second column, because Wikipedia counts the whole urban area and covers only 46 cities.
7. **Cities without weather are kept** with empty cells. We never fill in a temperature.
8. **Rejected rows are saved** in `data/rejected` with a reason.

## 6. Figures

<!-- figures -->
1. `1_monthly_temperature.png`: Baghdad changes most during the year (27.8 °C between its coldest and hottest month), and Khartoum changes least (11.0 °C).
2. `2_largest_cities.png`: Cairo is the largest city with 9.6 million people, and number 20 is Erbil with 1.6 million.
3. `3_elevation_temperature.png`: Higher cities are cooler: about 4.9 °C less for every 1,000 m (correlation -0.48). The outlier is Wad Medani: 31.1 °C at 410 m, 9.4 °C above the line.
4. `4_missing_values.png`: Missing elevation fell from 98.5% to 0.1% because we use the dem column. Columns with only a grey bar were dropped, and Wikipedia columns stay mostly empty because the page lists only the largest cities.
5. `5_population_before_after.png`: The median stays close (45,080 before, 45,666 after), so removing 96 rows (not cities, or repeated) did not distort the data.
6. `6_merge_result.png`: All 46 matched Wikipedia cities were found in GeoNames; the other 1,576 cities exist only in GeoNames because Wikipedia lists only cities above 1 million people. 331 clean cities have no weather file.
7. `7_egypt_summer.png`: Darāw was the hottest (mean 35.4 °C) and An-Najaylah the coolest (25.5 °C). Days that reached 40 °C: 79 against 1. The hottest cities are in the south, the coolest on the coast.
<!-- /figures -->

## 7. Limitations

- Weather comes from a model grid, not from a station inside each city, and covers one year only. It does not describe the long-term climate.
- The API returns daily values with one fixed UTC offset per city. In countries with summer time, the limits of a "day" can be one hour off in summer.
- GeoNames populations come from different years.
- The Wikipedia page gives no year for its populations.
- 555 Arabic names were missing in GeoNames and 86 were wrong or badly written. Those 641 come from `data/reference/arabic_names.csv`, a list written for this project and not taken from a source (`name_ar_source` marks them).
- Cities without a weather file are counted in section 4. Run `--download` to get them.

## 8. Team roles

| Part | Member | Files |
|---|---|---|
| 1. Ingestion & Provenance | ______ | `src/discovery.py`, `src/scraping.py`, `src/weather_api.py`, `src/utils.py`, `src/trace.py`, `config.yaml`, `schedule.md`, `data/raw/`, `reports/source_evaluation.md` |
| 2. Profiling & Cleaning | ______ | `src/cleaning.py`, `reports/data_quality_report.md`, `reports/cleaning_changelog.csv`, `data/rejected/` |
| 3. Dates, Transformation & Text | ______ | `src/transformation.py`, `src/text_features.py`, `tests/`, `data/reference/`, monthly, time zone and summer tables in `data/final/` |
| 4. Integration & Validation | ______ | `src/integration.py`, `src/validation.py`, `reports/integration_report.md`, `reports/validation_report.md`, `data/interim/city_match_review.csv` |
| 5. Visualization & Publishing | ______ | `src/figures.py`, `src/publishing.py`, `src/pipeline.py`, `reports/figures/`, `notebooks/`, `README.md`, `data/final/arab_cities.csv` |
| 6. Dashboard (GUI) | Mohamed Nasser | `app/dashboard.py`, `.streamlit/config.toml`, `docs/` |
