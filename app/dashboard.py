"""Dashboard for the final dataset:  streamlit run app/dashboard.py

It only reads the files that the pipeline wrote. It does not change any data."""
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from utils import CHANGELOG, FINAL, INTERIM, MANIFEST, REPORTS, ROOT, verify_manifest

CAIRO = 360630                                                         # geonameid
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
HEAT = ["#2c6e9b", "#8fbcd4", "#f3e3c3", "#eda35a", "#c4452d"]
LINES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
COLUMN_NAMES = {"name": "City", "name_ar": "Arabic name", "country": "Country", "population": "Population",
                "wiki_population": "Population (Wikipedia)", "elevation_m": "Elevation (m)", "timezone": "Time zone",
                "year_temp_mean": "Mean °C", "year_temp_max": "Max °C", "year_temp_min": "Min °C"}

st.set_page_config(page_title="Arab Cities Climate", page_icon="🌍", layout="wide")
st.markdown("""<style>
.block-container {padding-top: 2.6rem; max-width: 1250px;}
[data-testid="stMetric"] {background: #fff; border: 1px solid #e1e7ec; border-radius: 10px; padding: 14px 18px;}
[data-testid="stMetricValue"] {font-size: 1.7rem;}
[data-testid="stAppDeployButton"] {display: none;}
</style>""", unsafe_allow_html=True)


@st.cache_data
def load(name):
    return pd.read_csv(FINAL / name, keep_default_na=False, na_values=[""])


@st.cache_data
def load_weather_dates():
    return pd.read_csv(INTERIM / "weather_daily.csv.gz",
                       usecols=["geonameid", "timezone", "date_local", "day_start_utc", "utc_offset_hours"])


def show(chart, height=430):
    chart.update_layout(height=height, margin=dict(l=10, r=10, t=45, b=10), font=dict(size=13),
                        plot_bgcolor="white", paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(chart, width="stretch")


def axis_range(values):
    space = max((values.max() - values.min()) * 0.06, 0.3)
    return [values.min() - space, values.max() + space]


def city_table(cities, columns, **options):
    st.dataframe(cities[columns].rename(columns=COLUMN_NAMES), hide_index=True, width="stretch", **options)
    st.caption("None = no value: the city is not in the Wikipedia list, or its weather is not downloaded yet. We never guess.")


def city_map(cities, color, title, height, **options):
    """Cities drawn by longitude and latitude. It needs no map tiles, so it also works offline."""
    chart = px.scatter(cities, x="longitude", y="latitude", color=color, hover_name="name", title=title,
                       color_continuous_scale=HEAT, **options)
    chart.update_traces(marker=dict(opacity=0.8, line=dict(width=0.5, color="white")))
    # Fit the axes to the cities, so there is no empty space around the map
    chart.update_xaxes(title="Longitude", range=axis_range(cities["longitude"]), constrain="domain",
                       gridcolor="#e8ecef", zeroline=False)
    chart.update_yaxes(title="Latitude", range=axis_range(cities["latitude"]), constrain="domain",
                       gridcolor="#e8ecef", zeroline=False, scaleanchor="x", scaleratio=1.1)
    show(chart, height)


def label(row):
    return f"{row['name']} ({row['country']})"


def overview(cities, city_month):
    st.title("Arab World Cities")
    st.caption("Population, elevation, time zone and the climate of 2025, from GeoNames, Wikipedia and Open-Meteo")
    country = st.selectbox("Country", ["All countries", *sorted(cities["country"].unique())])
    if country != "All countries":
        cities = cities[cities["country"] == country]
    weather = cities.dropna(subset="year_temp_mean")

    boxes = st.columns(4)
    boxes[0].metric("Cities", f"{len(cities):,}")
    boxes[1].metric("With weather data", f"{len(weather):,}")
    boxes[2].metric("Largest city", cities.nlargest(1, "population")["name"].iloc[0])
    boxes[3].metric("Hottest city (yearly mean)",
                    weather.nlargest(1, "year_temp_mean")["name"].iloc[0] if len(weather) else "No data")
    if len(weather):
        period = st.select_slider("Move through the year", ["Whole year", *MONTHS])
        if period == "Whole year":
            weather, limits = weather.assign(temperature=weather["year_temp_mean"]), None
        else:
            month = city_month.set_index("geonameid")[str(MONTHS.index(period) + 1)]
            weather = weather.assign(temperature=weather["geonameid"].map(month))
            limits = [0, 40]                       # the same colours in every month, so months can be compared
        city_map(weather, "temperature", f"Mean temperature, {period.lower() if period == 'Whole year' else period} 2025 "
                 "(bubble size = population)", 560, size="population", size_max=28, range_color=limits,
                 hover_data={"population": ":,", "elevation_m": True},
                 labels={"temperature": "Mean °C", "elevation_m": "Elevation (m)", "population": "Population"})
    else:
        st.info("Weather for this country has not been downloaded yet.")
    st.subheader("Cities")
    city_table(cities.sort_values("population", ascending=False),
               ["name", "name_ar", "country", "population", "wiki_population", "elevation_m", "timezone",
                "year_temp_mean"], height=320)
    st.download_button("Download these cities (CSV)", cities.to_csv(index=False).encode("utf-8-sig"), "cities.csv")


def compare(cities, monthly):
    st.title("Compare cities")
    cities = cities.dropna(subset="year_temp_mean").sort_values("population", ascending=False)
    names = {row["geonameid"]: label(row) for _, row in cities.iterrows()}
    ids = st.multiselect("Choose up to 6 cities", list(names), default=list(names)[:4],
                         format_func=names.get, max_selections=6)
    if not ids:
        st.info("Choose at least one city.")
        return
    data = monthly[monthly["geonameid"].isin(ids)].assign(City=lambda t: t["geonameid"].map(names))
    chart = px.line(data, x="month", y="temp_mean", color="City", markers=True, color_discrete_sequence=LINES,
                    labels={"month": "Month (local time)", "temp_mean": "Mean temperature (°C)"},
                    title="Average monthly temperature in 2025")
    chart.update_xaxes(tickvals=list(range(1, 13)), ticktext=MONTHS)
    chart.update_yaxes(gridcolor="#e8ecef")
    show(chart)
    city_table(cities[cities["geonameid"].isin(ids)],
               ["name", "country", "population", "wiki_population", "elevation_m", "timezone",
                "year_temp_mean", "year_temp_max", "year_temp_min"])


def climate_twins(city_month, geonameid, country):
    """Cities of other countries with the closest 12 monthly means. The score is the average difference in °C."""
    table = city_month.set_index("geonameid")
    months = table[[str(m) for m in range(1, 13)]]
    difference = (months - months.loc[geonameid]).abs().mean(axis=1)
    return difference[table["country_code"] != country].nsmallest(5)


def city_profile(cities, monthly, city_month):
    st.title("City profile")
    st.caption("One city, and its climate twin: the city in another country with the most similar months.")
    cities = cities.dropna(subset="year_temp_mean").sort_values("population", ascending=False).set_index("geonameid")
    names = {i: label(row) for i, row in cities.iterrows()}
    chosen = st.selectbox("City", list(names), format_func=names.get)
    city = cities.loc[chosen]
    twins = climate_twins(city_month, chosen, city["country_code"])
    boxes = st.columns(4)
    boxes[0].metric("Population", f"{city['population']:,.0f}")
    boxes[1].metric("Elevation", "Unknown" if pd.isna(city["elevation_m"]) else f"{city['elevation_m']:,.0f} m")
    boxes[2].metric("Lowest and highest of 2025", f"{city['year_temp_min']:.0f} to {city['year_temp_max']:.0f} °C")
    boxes[3].metric("Climate twin", cities.loc[twins.index[0], "name"], cities.loc[twins.index[0], "country"],
                    delta_color="off", delta_arrow="off")
    data = monthly[monthly["geonameid"].isin([chosen, twins.index[0]])]
    data = data.assign(City=data["geonameid"].map(names))
    chart = px.line(data, x="month", y="temp_mean", color="City", markers=True, color_discrete_sequence=LINES,
                    category_orders={"City": [names[chosen], names[twins.index[0]]]},
                    labels={"month": "Month (local time)", "temp_mean": "Mean temperature (°C)"},
                    title=f"The twins differ by {twins.iloc[0]:.1f} °C in an average month")
    chart.update_xaxes(tickvals=list(range(1, 13)), ticktext=MONTHS)
    chart.update_yaxes(gridcolor="#e8ecef")
    show(chart)
    st.subheader("Five closest cities in other countries")
    table = cities.loc[twins.index, ["name", "country", "elevation_m", "year_temp_mean"]].rename(columns=COLUMN_NAMES)
    st.dataframe(table.assign(**{"Average monthly difference (°C)": twins.round(2)}), hide_index=True, width="stretch")


def egypt_summer(twist):
    st.title("Summer heat in Egypt")
    st.caption("Our personal twist: June to August 2025. A hot day reached 40 °C or more.")
    hot, cool = twist.iloc[0], twist.iloc[-1]
    many_hot_days = twist[twist["hot_days"] >= 30]
    boxes = st.columns(4)
    boxes[0].metric(f"Hottest: {hot['name']}", f"{hot['summer_mean']:.1f} °C")
    boxes[1].metric(f"Coolest: {cool['name']}", f"{cool['summer_mean']:.1f} °C")
    boxes[2].metric("Cities with 30 hot days or more", f"{len(many_hot_days)} of {len(twist)}")
    boxes[3].metric("People living in those cities", f"{many_hot_days['population'].sum() / 1e6:.1f} million")
    left, right = st.columns([3, 2])
    with left:
        city_map(twist, "summer_mean", "Mean summer temperature", 520, hover_data=["hot_days"],
                 labels={"summer_mean": "Mean °C", "hot_days": "Hot days"})
    with right:
        top = twist.nlargest(12, "hot_days").sort_values("hot_days")
        chart = px.bar(top, x="hot_days", y="name", orientation="h", color_discrete_sequence=["#c4452d"], text="hot_days",
                       labels={"hot_days": "Days of 40 °C or more", "name": ""}, title="Cities with most hot days")
        show(chart, 520)


def report(name):
    """Text of one report, without its title and with smaller headings."""
    return (REPORTS / name).read_text(encoding="utf-8").split("\n", 1)[1].replace("\n## ", "\n#### ")


def ingestion_tab():
    st.subheader("Three sources, collected by code")
    st.table(pd.DataFrame([
        ["GeoNames", "File download", "src/discovery.py", "Cities, population, coordinates, time zone"],
        ["Open-Meteo", "API", "src/weather_api.py", "Daily temperature of 2025"],
        ["Wikipedia", "Web scraping", "src/scraping.py", "46 largest cities and their founding date"],
    ], columns=["Source", "Method", "Code", "What we take"]).set_index("Source"))
    st.subheader("Provenance: where every raw file came from")
    manifest = pd.read_csv(MANIFEST).drop(columns="sha256")            # the hashes stay in MANIFEST.csv
    manifest["retrieved_at_utc"] = pd.to_datetime(manifest["retrieved_at_utc"], format="ISO8601").dt.strftime("%Y-%m-%d %H:%M")
    manifest = manifest.rename(columns={"file": "File", "source_url": "Source", "retrieved_at_utc": "Downloaded at (UTC)",
                                        "rows": "Rows", "notes": "Notes"})
    st.dataframe(manifest, hide_index=True, width="stretch", height=230)
    if st.button("Check the raw files now"):
        with st.spinner("Computing the hash of every raw file"):
            try:
                st.success(f"All {verify_manifest():,} raw files match their saved SHA-256 hash. Nobody edited them.")
            except ValueError as error:
                st.error(str(error))
    with st.expander("Source evaluation"):
        st.markdown(report("source_evaluation.md"))


def cleaning_tab(cities):
    rejected = pd.read_csv(ROOT / "data" / "rejected" / "cities_rejected.csv", keep_default_na=False)
    boxes = st.columns(3)
    boxes[0].metric("Arab rows before cleaning", f"{len(cities) + len(rejected):,}")
    boxes[1].metric("Rejected", len(rejected))
    boxes[2].metric("Final cities", f"{len(cities):,}")
    st.subheader("The raw data before cleaning")
    with st.expander("Data quality report", expanded=True):
        st.markdown(report("data_quality_report.md"))
    st.subheader("Missing values before and after")
    st.image(str(REPORTS / "figures" / "4_missing_values.png"), width=850)
    st.subheader("Change log: every rule and the rows it touched")
    st.dataframe(pd.read_csv(CHANGELOG).astype(str), hide_index=True, width="stretch")
    st.subheader("Rejected rows, with the reason")
    st.dataframe(rejected, hide_index=True, width="stretch", height=230)

def dates_tab(cities):
    st.subheader("Dates: local time and UTC")
    st.write("Cairo on the days when summer time started. The UTC offset changes from 2 to 3 hours.")
    cairo = load_weather_dates()
    cairo = cairo[(cairo["geonameid"] == CAIRO) & cairo["date_local"].between("2025-04-23", "2025-04-27")]
    st.dataframe(cairo.drop(columns="geonameid"), hide_index=True, width="stretch")
    st.write("Summer time in every time zone:")
    st.dataframe(load("timezones_2025.csv"), hide_index=True, width="stretch", height=230)
    st.subheader("Transformation: from 365 days to one row per city, one column per month")
    st.dataframe(load("city_month_temperature.csv"), hide_index=True, width="stretch", height=230)
    st.subheader("Text: Arabic names and founding year")
    st.write("`name_ar_normalized` has one form for alef, yaa and taa marbuta. A negative year means BCE. "
             f"{(cities['name_ar_source'] == 'our list').sum()} names were missing or wrong in GeoNames, so they come from our own list.")
    text = cities.dropna(subset=["name_ar", "founded_year"]).sort_values("population", ascending=False)
    st.dataframe(text[["name", "name_ar", "name_ar_source", "name_ar_normalized", "founded_year"]], hide_index=True, width="stretch",
                 height=230)


def integration_tab():
    st.markdown(report("validation_report.md"))
    st.subheader("Integration")
    st.markdown(report("integration_report.md"))
    with st.expander("All 46 name matches"):
        st.dataframe(pd.read_csv(ROOT / "data" / "interim" / "city_match_review.csv"), hide_index=True, width="stretch")


def publishing_tab():
    notes = pd.read_csv(REPORTS / "figure_notes.csv")
    notes["number"] = range(1, len(notes) + 1)
    for section, group in notes.groupby("section", sort=False):
        st.header(section, divider="gray")
        for row in group.itertuples():
            with st.container(border=True):
                picture, text = st.columns([5, 2], gap="medium", vertical_alignment="center")
                picture.image(str(REPORTS / "figures" / row.file), width="stretch")
                text.subheader(f"Figure {row.number}")
                text.markdown(f"**{row.title}**\n\n**How to read it**\n\n{row.how_to_read}\n\n"
                              f"**What we found**\n\n{row.finding}")
    st.header("Data dictionary", divider="gray")
    st.dataframe(load("data_dictionary.csv"), hide_index=True, width="stretch", height=300)


def project_steps(cities):
    st.title("Project steps")
    st.caption("What we did in each part, with the evidence from the pipeline.")
    tabs = st.tabs(["1. Ingestion & Provenance", "2. Profiling & Cleaning", "3. Dates, Transformation & Text",
                    "4. Integration & Validation", "5. Visualization & Publishing"])
    with tabs[0]:
        ingestion_tab()
    with tabs[1]:
        cleaning_tab(cities)
    with tabs[2]:
        dates_tab(cities)
    with tabs[3]:
        integration_tab()
    with tabs[4]:
        publishing_tab()


page = st.sidebar.radio("Page", ["Overview", "City profile", "Compare cities", "Egypt summer heat", "Project steps"])
st.sidebar.caption("Project 13: Arab World Cities Dataset")
all_cities = load("arab_cities.csv")
if page == "Overview":
    overview(all_cities, load("city_month_temperature.csv"))
elif page == "City profile":
    city_profile(all_cities, load("monthly_climate.csv"), load("city_month_temperature.csv"))
elif page == "Compare cities":
    compare(all_cities, load("monthly_climate.csv"))
elif page == "Egypt summer heat":
    egypt_summer(load("egypt_summer_heat.csv"))
else:
    project_steps(all_cities)
