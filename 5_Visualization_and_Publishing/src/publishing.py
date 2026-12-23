"""Stage 6: Publishing. Final dataset, data dictionary, figures with notes, and README numbers."""
import re

import pandas as pd

import figures
from discovery import read_geonames
from utils import FINAL, INTERIM, REJECTED, REPORTS, ROOT, get_logger

log = get_logger()

DICTIONARY = {
    "arab_cities.csv": {
        "geonameid": ("GeoNames ID, unique for each city", "GeoNames", ""),
        "name": ("City name", "GeoNames", ""),
        "asciiname": ("City name in plain English letters", "GeoNames", ""),
        "latitude": ("Latitude", "GeoNames", "degrees"),
        "longitude": ("Longitude", "GeoNames", "degrees"),
        "feature_code": ("Type of place, for example PPLC = capital", "GeoNames", ""),
        "country_code": ("Two-letter country code", "GeoNames", ""),
        "country": ("Country name", "computed", ""),
        "admin1_code": ("Governorate or region code", "GeoNames", ""),
        "population": ("Population; empty when unknown", "GeoNames", "people"),
        "timezone": ("IANA time zone name", "GeoNames", ""),
        "modification_date": ("Last update of the GeoNames record", "GeoNames", "date"),
        "wiki_city": ("Name in the Wikipedia table; empty when not listed", "Wikipedia", ""),
        "match_score": ("Name similarity of the match", "computed", "0-100"),
        "wiki_rank": ("Rank in the Wikipedia table", "Wikipedia", ""),
        "wiki_population": ("Population of the urban area", "Wikipedia", "people"),
        "elevation_m": ("Elevation, from the dem column", "GeoNames", "metres"),
        "name_ar": ("Arabic name", "GeoNames or our list", ""),
        "name_ar_source": ("Where the Arabic name came from: GeoNames or our list", "computed", ""),
        "name_ar_normalized": ("Arabic name with unified letters, for search", "computed", ""),
        "founded_year": ("Founding year; negative = BCE; a century gives its first year", "Wikipedia", "year"),
        "year_temp_mean": ("Mean of the daily means in 2025", "Open-Meteo", "°C"),
        "year_temp_max": ("Highest daily maximum in 2025", "Open-Meteo", "°C"),
        "year_temp_min": ("Lowest daily minimum in 2025", "Open-Meteo", "°C"),
        "weather_days": ("Days with weather data; 0 = no weather file", "Open-Meteo", "days"),
    },
    "monthly_climate.csv": {
        "geonameid": ("City ID, joins to arab_cities.csv", "GeoNames", ""),
        "name": ("City name", "GeoNames", ""),
        "country_code": ("Two-letter country code", "GeoNames", ""),
        "month": ("Month of 2025, local time", "computed", "1-12"),
        "temp_mean": ("Mean of the daily means", "Open-Meteo", "°C"),
        "temp_max": ("Highest daily maximum", "Open-Meteo", "°C"),
        "temp_min": ("Lowest daily minimum", "Open-Meteo", "°C"),
        "days": ("Days with data", "computed", "days"),
    },
    "city_month_temperature.csv": {
        "geonameid": ("City ID", "GeoNames", ""), "name": ("City name", "GeoNames", ""),
        "country_code": ("Two-letter country code", "GeoNames", ""),
        "1 to 12": ("Mean temperature of that month", "Open-Meteo", "°C"),
    },
    "timezones_2025.csv": {
        "timezone": ("IANA time zone name", "GeoNames", ""), "cities": ("Cities with weather", "computed", "cities"),
        "january_offset": ("UTC offset on 1 January", "computed", "hours"),
        "lowest_offset": ("Lowest UTC offset in the year", "computed", "hours"),
        "highest_offset": ("Highest UTC offset in the year", "computed", "hours"),
        "changes_clock": ("True when the clock changes during the year", "computed", ""),
    },
    "egypt_summer_heat.csv": {
        "geonameid": ("City ID", "GeoNames", ""), "name": ("City name", "GeoNames", ""),
        "name_ar": ("Arabic name", "GeoNames or our list", ""), "latitude": ("Latitude", "GeoNames", "degrees"),
        "longitude": ("Longitude", "GeoNames", "degrees"), "population": ("Population", "GeoNames", "people"),
        "summer_mean": ("Mean temperature, June to August 2025", "Open-Meteo", "°C"),
        "hottest_day_max": ("Highest temperature of the summer", "Open-Meteo", "°C"),
        "hot_days": ("Days that reached 40 °C or more", "computed", "days"),
    },
}


def write_dictionary():
    rows = [(file, column, *info) for file, columns in DICTIONARY.items() for column, info in columns.items()]
    pd.DataFrame(rows, columns=["file", "column", "description", "source", "unit"]).to_csv(
        FINAL / "data_dictionary.csv", index=False, encoding="utf-8-sig")


def draw_figures(cities, config):
    """Draw all figures and return {file name: finding}."""
    before = pd.read_csv(INTERIM / "cities_integrated.csv", keep_default_na=False, na_values=[""], low_memory=False)
    monthly = pd.read_csv(FINAL / "monthly_climate.csv", keep_default_na=False, na_values=[""])
    twist = pd.read_csv(FINAL / "egypt_summer_heat.csv")
    counts = pd.read_csv(INTERIM / "merge_counts.csv")
    return {
        "1_monthly_temperature.png": figures.monthly_lines(cities, monthly, config),
        "2_largest_cities.png": figures.largest_cities(cities),
        "3_elevation_temperature.png": figures.elevation_scatter(cities),
        "4_missing_values.png": figures.missing_values(before, cities),
        "5_population_before_after.png": figures.population_before_after(before, cities),
        "6_merge_result.png": figures.merge_result(counts),
        "7_egypt_summer.png": figures.egypt_summer(twist, config),
    }


def row_counts(cities):
    """Raw rows = final rows + rejected rows, for each source."""
    not_arab = len(pd.read_csv(REJECTED / "geonames_not_arab.csv"))
    not_city = len(pd.read_csv(REJECTED / "cities_rejected.csv"))
    wiki = len(pd.read_csv(INTERIM / "wikipedia_cities.csv"))
    wiki_rejected = len(pd.read_csv(REJECTED / "wikipedia_not_matched.csv"))
    weather_raw = pd.read_csv(INTERIM / "weather_daily_raw.csv.gz", usecols=["geonameid"])["geonameid"]
    weather_used = cities["weather_days"].sum()
    return f"""| Source | Raw rows | Rejected or unused | Final rows |
|---|---|---|---|
| GeoNames | {len(read_geonames()):,} | {not_arab:,} not Arab + {not_city} not a city or duplicate | {len(cities):,} |
| Wikipedia | {wiki} | {wiki_rejected} | {wiki - wiki_rejected} |
| Open-Meteo (daily rows) | {len(weather_raw):,} | {len(weather_raw) - weather_used:,} (days of rejected places) | {weather_used:,} |

The final dataset has **{len(cities):,} rows and {cities.shape[1]} columns**. {(cities['weather_days'] > 0).sum():,} cities have weather and {(cities['weather_days'] == 0).sum()} do not."""


def fill_readme(name, text):
    """Replace the text between <!-- name --> and <!-- /name -->, so README numbers are never typed by hand."""
    path = ROOT / "README.md"
    readme = path.read_text(encoding="utf-8")
    pattern = rf"(<!-- {name} -->\n).*?(\n<!-- /{name} -->)"
    path.write_text(re.sub(pattern, lambda m: m[1] + text + m[2], readme, flags=re.S), encoding="utf-8")


def run(config):
    cities = pd.read_csv(INTERIM / "cities_transformed.csv", keep_default_na=False, na_values=[""])
    cities.to_csv(FINAL / "arab_cities.csv", index=False, encoding="utf-8-sig")
    write_dictionary()

    findings = draw_figures(cities, config)
    notes = pd.DataFrame([(file, *figures.INFO[file], finding) for file, finding in findings.items()],
                         columns=["file", "section", "title", "how_to_read", "finding"])
    notes.to_csv(REPORTS / "figure_notes.csv", index=False, encoding="utf-8-sig")       # the dashboard reads this
    (REPORTS / "visualization_notes.md").write_text(
        "# Visualization notes\n\nWritten by `src/publishing.py`. The numbers come from the data.\n\n"
        + "\n\n".join(f"## Figure {n}: {row.title}\n\n![{row.title}](figures/{row.file})\n\n"
                      f"**How to read it:** {row.how_to_read}\n\n**What we found:** {row.finding}"
                      for n, row in enumerate(notes.itertuples(), 1)) + "\n", encoding="utf-8")
    fill_readme("counts", row_counts(cities))
    fill_readme("figures", "\n".join(f"{i}. `{file}`: {text}" for i, (file, text) in enumerate(findings.items(), 1)))
    log.info("Publishing: %s cities, %s columns, %s figures", len(cities), cities.shape[1], len(findings))
