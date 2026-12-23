"""Stage 4: Transformation. Dates and time zones, then monthly and yearly temperature."""
import pandas as pd

from integration import checked_merge
from utils import FINAL, INTERIM, REJECTED, get_logger, log_changes

log = get_logger()


def add_dates(weather, cities):
    """Parse the date with one explicit format, then find the UTC moment when that local day starts."""
    weather = weather.merge(cities[["geonameid", "timezone"]], on="geonameid", validate="many_to_one")
    weather["date_local"] = pd.to_datetime(weather["date_raw"], format="%Y-%m-%d", errors="coerce")

    invalid = weather[weather["date_local"].isna()].assign(reject_reason="invalid date")
    invalid.to_csv(REJECTED / "weather_invalid_dates.csv", index=False)
    weather = weather.dropna(subset="date_local")

    # In Egypt and Lebanon the clock jumps from 00:00 to 01:00 when summer time starts, so midnight
    # does not exist on that day. shift_forward uses 01:00 instead.
    parts = []
    for zone, group in weather.groupby("timezone"):
        local = group["date_local"].dt.tz_localize(zone, nonexistent="shift_forward", ambiguous=False)
        utc = local.dt.tz_convert("UTC")
        offset = local.dt.tz_localize(None) - utc.dt.tz_localize(None)
        parts.append(group.assign(day_start_utc=utc, utc_offset_hours=offset.dt.total_seconds() / 3600))
    return pd.concat(parts).drop(columns="date_raw"), len(invalid)


def summer_time_table(weather):
    """Compare the UTC offsets of each time zone during the year."""
    zones = weather.groupby("timezone").agg(
        cities=("geonameid", "nunique"),
        january_offset=("utc_offset_hours", "first"),
        lowest_offset=("utc_offset_hours", "min"),
        highest_offset=("utc_offset_hours", "max")).reset_index()
    zones["changes_clock"] = zones["lowest_offset"] != zones["highest_offset"]
    return zones


def monthly_table(weather, cities):
    """Tidy table: one row per city and month."""
    monthly = (weather.assign(month=weather["date_local"].dt.month)
               .groupby(["geonameid", "month"])
               .agg(temp_mean=("temp_mean", "mean"), temp_max=("temp_max", "max"),
                    temp_min=("temp_min", "min"), days=("temp_mean", "count")).round(2).reset_index())
    names = cities[["geonameid", "name", "country_code"]]
    return names.merge(monthly, on="geonameid", validate="one_to_many")


def twist_table(weather, cities, config):
    """Personal twist: summer heat in the cities of one country."""
    twist = config["personal_twist"]
    in_country = cities[cities["country_code"] == twist["country_code"]]
    summer = weather[weather["geonameid"].isin(in_country["geonameid"])
                     & weather["date_local"].between(twist["start_date"], twist["end_date"])]
    table = summer.groupby("geonameid").agg(
        summer_mean=("temp_mean", "mean"), hottest_day_max=("temp_max", "max"),
        hot_days=("temp_max", lambda t: (t >= twist["hot_day_celsius"]).sum())).round(2).reset_index()
    names = in_country[["geonameid", "name", "name_ar", "latitude", "longitude", "population"]]
    return names.merge(table, on="geonameid").sort_values("summer_mean", ascending=False)


def run(config):
    cities = pd.read_csv(INTERIM / "cities_clean.csv", keep_default_na=False, na_values=[""])
    raw_weather = pd.read_csv(INTERIM / "weather_daily_raw.csv.gz")
    weather, invalid_dates = add_dates(raw_weather, cities)
    weather.to_csv(INTERIM / "weather_daily.csv.gz", index=False)

    monthly = monthly_table(weather, cities)
    monthly.to_csv(FINAL / "monthly_climate.csv", index=False, encoding="utf-8-sig")
    wide = monthly.pivot(index=["geonameid", "name", "country_code"], columns="month", values="temp_mean")
    wide.to_csv(FINAL / "city_month_temperature.csv", encoding="utf-8-sig")
    summer_time_table(weather).to_csv(FINAL / "timezones_2025.csv", index=False)
    twist_table(weather, cities, config).to_csv(FINAL / "egypt_summer_heat.csv", index=False, encoding="utf-8-sig")

    yearly = weather.groupby("geonameid").agg(
        year_temp_mean=("temp_mean", "mean"), year_temp_max=("temp_max", "max"),
        year_temp_min=("temp_min", "min"), weather_days=("temp_mean", "count")).round(2).reset_index()
    counts = pd.read_csv(INTERIM / "merge_counts.csv").to_dict("records")
    report = [c for c in counts if not c["merge"].startswith("3")]
    final = checked_merge(cities, yearly, "geonameid", "3. clean cities + yearly weather", report)
    final["weather_days"] = final["weather_days"].fillna(0).astype(int)
    pd.DataFrame(report).to_csv(INTERIM / "merge_counts.csv", index=False)
    final.to_csv(INTERIM / "cities_transformed.csv", index=False, encoding="utf-8-sig")

    unused = len(raw_weather) - len(weather) - invalid_dates
    log_changes("4 transformation", [
        ["date_local", "parse with format %Y-%m-%d; invalid dates are rejected", invalid_dates, "2025-01-01", "2025-01-01"],
        ["day_start_utc", "local midnight converted to UTC with the city time zone", len(weather),
         f"{weather['date_local'].iloc[0].date()} {weather['timezone'].iloc[0]}", str(weather["day_start_utc"].iloc[0])],
        ["geonameid", "weather days of rejected places are not used", unused, "", ""]])
    log.info("Transformation: %s daily rows -> %s monthly rows, %s invalid dates",
             len(weather), len(monthly), invalid_dates)
