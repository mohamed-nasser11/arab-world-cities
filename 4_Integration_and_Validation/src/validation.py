"""Stage 5: Validation. Each check counts the rows that break one rule."""
from zoneinfo import available_timezones

import pandas as pd

from discovery import read_geonames
from utils import FINAL, INTERIM, REJECTED, REPORTS, get_logger

log = get_logger()


def rows_in(path):
    return len(pd.read_csv(path))


def run_checks(cities, monthly, weather, config):
    """Return a list of (check name, number of failing rows)."""
    rules = config["validation"]
    required = ["geonameid", "name", "country_code", "latitude", "longitude", "timezone"]
    low, high = rules["temperature"]
    raw_rows = len(read_geonames())
    kept_plus_rejected = (len(cities) + rows_in(REJECTED / "geonames_not_arab.csv")
                          + rows_in(REJECTED / "cities_rejected.csv"))
    wiki_rows = rows_in(INTERIM / "wikipedia_cities.csv")
    wiki_used = cities["wiki_city"].notna().sum() + rows_in(REJECTED / "wikipedia_not_matched.csv")
    no_weather = (cities["weather_days"] == 0).sum()
    allowed_without_weather = (1 - rules["min_weather_share"]) * len(cities)
    ordered = weather["temp_min"].le(weather["temp_mean"]) & weather["temp_mean"].le(weather["temp_max"])

    return [
        ("One row per city", cities["geonameid"].duplicated().sum()),
        ("Required columns are not empty", cities[required].isna().any(axis=1).sum()),
        ("Latitude is inside the Arab world", (~cities["latitude"].between(*rules["latitude"])).sum()),
        ("Longitude is inside the Arab world", (~cities["longitude"].between(*rules["longitude"])).sum()),
        ("Country is in the Arab League", (~cities["country_code"].isin(config["arab_league"])).sum()),
        ("Population is above 0 where present", (cities["population"].dropna() <= 0).sum()),
        ("Time zone name is valid", (~cities["timezone"].isin(available_timezones())).sum()),
        ("One row per city and month", monthly.duplicated(["geonameid", "month"]).sum()),
        ("12 months for every city with weather", (monthly.groupby("geonameid").size() != 12).sum()),
        ("Daily min <= mean <= max", (~ordered).sum()),
        ("Temperature is realistic", ((weather["temp_min"] < low) | (weather["temp_max"] > high)).sum()),
        ("GeoNames: raw rows = final + rejected", abs(raw_rows - kept_plus_rejected)),
        ("Wikipedia: raw rows = matched + rejected", abs(wiki_rows - wiki_used)),
        (f"At least {rules['min_weather_share']:.0%} of cities have weather",
         no_weather if no_weather > allowed_without_weather else 0),
    ]


def failure_note(results, config):
    """Explain a missing-weather failure in the report. The note disappears when the check passes."""
    failed = results[(results["passed"] == "FAIL") & results["check"].str.contains("cities have weather")]
    if failed.empty:
        return ""
    share = config["validation"]["min_weather_share"]
    return (f"\n**Why one check fails:** {failed['failing_rows'].iloc[0]} cities have no weather file yet. Open-Meteo is "
            "free but limits the number of requests per day. The download went country by country in alphabetical order "
            "of the country code and stopped inside Sudan (SD), so most of Sudan, Somalia, Syria, Tunisia and Yemen is "
            f"missing. The rule needs {share:.0%} of the cities, so it fails. This is missing data, not wrong data: we "
            "left the cells empty and did not lower the limit. `python src/pipeline.py --download` gets the rest.\n")


def run(config):
    cities = pd.read_csv(INTERIM / "cities_transformed.csv", keep_default_na=False, na_values=[""])
    monthly = pd.read_csv(FINAL / "monthly_climate.csv", keep_default_na=False, na_values=[""])
    weather = pd.read_csv(INTERIM / "weather_daily.csv.gz")
    results = pd.DataFrame(run_checks(cities, monthly, weather, config), columns=["check", "failing_rows"])
    results.insert(1, "passed", results["failing_rows"].eq(0).map({True: "PASS", False: "FAIL"}))
    (REPORTS / "validation_report.md").write_text(
        "# Validation report\n\nWritten by `src/validation.py`. "
        f"{(results['passed'] == 'PASS').sum()} of {len(results)} checks passed.\n\n"
        + results.to_markdown(index=False) + "\n" + failure_note(results, config), encoding="utf-8")
    for row in results[results["passed"] == "FAIL"].itertuples():
        log.warning("Check failed: %s (%s rows)", row.check, row.failing_rows)
    log.info("Validation: %s of %s checks passed", (results["passed"] == "PASS").sum(), len(results))
    return results
