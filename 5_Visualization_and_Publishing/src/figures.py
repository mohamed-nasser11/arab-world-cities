"""Figures of stage 6. Each function draws one figure with pandas and returns its finding."""
import matplotlib
matplotlib.use("Agg")                                                  # save files, open no window
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from utils import FIGURES

BLUE, ORANGE, GREY = "#1f5f8b", "#e07a3f", "#b8c4ce"
LINES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
plt.rcParams.update({"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 14, "axes.titlelocation": "left",
                     "axes.titlepad": 14, "font.size": 11})

# File: (section, title, how to read it). The title is also drawn on the figure.
INFO = {
    "1_monthly_temperature.png": (
        "The cities and their climate", "Monthly temperature of six cities in 2025",
        "Each line is one city. Left to right is January to December, and higher means hotter."),
    "2_largest_cities.png": (
        "The cities and their climate", "The 20 largest cities in the Arab world",
        "Each bar is one city. A longer bar means more people."),
    "3_elevation_temperature.png": (
        "The cities and their climate", "Higher cities are cooler",
        "Each dot is one city: right means higher above the sea, up means hotter. The orange line is the general trend."),
    "4_missing_values.png": (
        "The effect of cleaning and merging", "Missing values before and after cleaning",
        "Grey is before cleaning and blue is after. A shorter blue bar means the column improved. "
        "'Dropped' means we removed the column."),
    "5_population_before_after.png": (
        "The effect of cleaning and merging", "City population before and after cleaning",
        "The box holds the middle half of the cities and the line inside it is the median. Circles are very large "
        "cities. Each main step on the axis is 10 times the one before."),
    "6_merge_result.png": (
        "The effect of cleaning and merging", "How many cities found a match in each merge",
        "Blue cities were found in both tables. Grey cities had no match, and we kept them. Orange would be rows "
        "that exist only in the added table."),
    "7_egypt_summer.png": (
        "Our personal twist: summer heat in Egypt", "The hottest and coolest Egyptian cities in summer 2025",
        "Each bar is the average temperature of one city from June to August. Orange is the 10 hottest, blue is the 10 coolest."),
}
COLUMN_LABELS = {"elevation_m": "Elevation", "founded_year": "Founding year", "wiki_city": "Wikipedia name",
                 "wiki_rank": "Wikipedia rank", "wiki_population": "Wikipedia population", "match_score": "Match score",
                 "weather_days": "Weather", "alternatenames": "Alternate names", "cc2": "Second country code",
                 "admin2_code": "Region code, level 2", "admin3_code": "Region code, level 3",
                 "admin4_code": "Region code, level 4"}


def save(ax, name):
    ax.set_title(INFO[name][1])
    ax.figure.tight_layout()
    ax.figure.savefig(FIGURES / name)
    plt.close(ax.figure)


def monthly_lines(cities, monthly, config):
    """Six cities, one line each. If a name repeats, the biggest city is used."""
    wanted = config["figures"]["line_chart_cities"]
    ids = (cities[cities["name"].isin(wanted)].sort_values("population", ascending=False)
           .drop_duplicates("name")["geonameid"])
    table = monthly[monthly["geonameid"].isin(ids)].pivot(index="month", columns="name", values="temp_mean")
    ax = table.plot(figsize=(9, 5), marker="o", linewidth=2, color=LINES, xlabel="Month (local time)",
                    ylabel="Mean temperature (°C)")
    ax.set_xticks(range(1, 13), MONTHS)
    ax.grid(axis="y", alpha=0.3)
    ax.legend(title="City", loc="center left", bbox_to_anchor=(1, 0.5), frameon=False)
    save(ax, "1_monthly_temperature.png")
    swing = (table.max() - table.min()).sort_values()
    return (f"{swing.index[-1]} changes most during the year ({swing.iloc[-1]:.1f} °C between its coldest and "
            f"hottest month), and {swing.index[0]} changes least ({swing.iloc[0]:.1f} °C).")


def largest_cities(cities):
    top = cities.nlargest(20, "population").set_index("name")["population"].sort_values() / 1e6
    ax = top.plot.barh(figsize=(9, 6.5), color=BLUE, width=0.7, xlabel="Population (millions, GeoNames)", ylabel="")
    ax.bar_label(ax.containers[0], fmt="%.1f", padding=3)
    save(ax, "2_largest_cities.png")
    return (f"{top.index[-1]} is the largest city with {top.iloc[-1]:.1f} million people, "
            f"and number 20 is {top.index[0]} with {top.iloc[0]:.1f} million.")


def elevation_scatter(cities):
    """The outlier is the city that is farthest from the straight trend line."""
    data = cities[["name", "elevation_m", "year_temp_mean"]].dropna().astype(
        {"elevation_m": float, "year_temp_mean": float})
    slope, start = np.polyfit(data["elevation_m"], data["year_temp_mean"], 1)
    distance = data["year_temp_mean"] - (start + slope * data["elevation_m"])
    outlier = data.loc[distance.abs().idxmax()]
    ax = data.plot.scatter(x="elevation_m", y="year_temp_mean", figsize=(9, 5), alpha=0.35, s=16, color=BLUE,
                           xlabel=f"Elevation above sea level (m), {len(data):,} cities", ylabel="Mean temperature in 2025 (°C)")
    line = np.array([data["elevation_m"].min(), data["elevation_m"].max()])
    ax.plot(line, start + slope * line, color=ORANGE, linewidth=2)
    ax.annotate(outlier["name"], (outlier["elevation_m"], outlier["year_temp_mean"]), color=ORANGE,
                xytext=(10, -3), textcoords="offset points", fontweight="bold")
    save(ax, "3_elevation_temperature.png")
    return (f"Higher cities are cooler: about {abs(slope) * 1000:.1f} °C less for every 1,000 m "
            f"(correlation {data['elevation_m'].corr(data['year_temp_mean']):.2f}). The outlier is {outlier['name']}: "
            f"{outlier['year_temp_mean']:.1f} °C at {outlier['elevation_m']:.0f} m, "
            f"{abs(distance[outlier.name]):.1f} °C {'above' if distance[outlier.name] > 0 else 'below'} the line.")


def missing_values(before, after):
    """Compare the same column before and after. A dropped column has no bar after cleaning."""
    before = before.rename(columns={"elevation": "elevation_m", "wiki_founded_raw": "founded_year"})
    after = after.assign(weather_days=after["weather_days"].replace(0, np.nan))
    table = pd.DataFrame({"Before cleaning": before.isna().mean() * 100,
                          "After cleaning": after.isna().mean() * 100})
    table = table.dropna(subset="Before cleaning").drop(index=["dem", "api_timezone"])
    table = table[table.max(axis=1) > 1].sort_values("Before cleaning")
    ax = table[["After cleaning", "Before cleaning"]].rename(index=COLUMN_LABELS).plot.barh(
        figsize=(9, 7), color=[BLUE, GREY], width=0.75, xlabel="Missing values (% of rows)", ylabel="")
    ax.bar_label(ax.containers[1], fmt="%.0f%%", padding=3, fontsize=9)
    ax.bar_label(ax.containers[0], padding=3, fontsize=9,
                 labels=["dropped" if pd.isna(v) else f"{v:.0f}%" for v in table["After cleaning"]])
    ax.set_xlim(0, 112)
    ax.legend(loc="upper center", ncol=2, bbox_to_anchor=(0.5, -0.1), reverse=True, frameon=False)
    save(ax, "4_missing_values.png")
    return (f"Missing elevation fell from {table.loc['elevation_m', 'Before cleaning']:.1f}% to "
            f"{table.loc['elevation_m', 'After cleaning']:.1f}% because we use the dem column. Columns with only a "
            f"grey bar were dropped, and Wikipedia columns stay mostly empty because the page lists only the largest cities.")


def population_before_after(before, after):
    table = pd.DataFrame({"Before cleaning": before["population"].reset_index(drop=True),
                          "After cleaning": after["population"].astype(float).reset_index(drop=True)})
    ax = table.plot.box(figsize=(9, 5), logy=True, color=BLUE, ylabel="Population (log scale)")
    ax.yaxis.set_major_formatter("{x:,.0f}")
    for place, column in enumerate(table.columns, 1):
        ax.annotate(f"median {table[column].median():,.0f}", (place + 0.1, table[column].median()), va="center")
    ax.set_xticks([1, 2], [f"{c}\n({table[c].count():,} rows)" for c in table.columns])
    save(ax, "5_population_before_after.png")
    return (f"The median stays close ({table.iloc[:, 0].median():,.0f} before, {table.iloc[:, 1].median():,.0f} after), "
            f"so removing {len(before) - len(after)} rows (not cities, or repeated) did not distort the data.")


def merge_result(counts):
    table = pd.DataFrame(counts).set_index("merge")[["matched", "only_left", "only_right"]]
    table.columns = ["In both sources", "Only in the cities table", "Only in the added source"]
    ax = table.plot.bar(figsize=(9, 5), color=[BLUE, GREY, ORANGE], rot=0, xlabel="", ylabel="Number of cities")
    for bars in ax.containers:
        ax.bar_label(bars, fmt="{:,.0f}")
    ax.legend(loc="upper center", ncol=3, bbox_to_anchor=(0.5, -0.1), frameon=False)
    save(ax, "6_merge_result.png")
    first = table.iloc[0]
    return (f"All {first.iloc[0]} matched Wikipedia cities were found in GeoNames; the other {first.iloc[1]:,} cities exist only in "
            f"GeoNames because Wikipedia lists only cities above 1 million people. "
            f"{table.iloc[2, 1]} clean cities have no weather file.")


def egypt_summer(twist, config):
    """Personal twist: the 10 hottest and 10 coolest Egyptian cities in summer."""
    ends = pd.concat([twist.head(10), twist.tail(10)]).sort_values("summer_mean").set_index("name")
    colors = [BLUE] * 10 + [ORANGE] * 10
    ax = ends["summer_mean"].plot.barh(figsize=(9, 6.5), color=colors, width=0.7, ylabel="",
                                       xlabel="Mean temperature, June to August (°C)")
    ax.bar_label(ax.containers[0], fmt="%.1f", padding=3)
    save(ax, "7_egypt_summer.png")
    hot, cool = twist.iloc[0], twist.iloc[-1]
    return (f"{hot['name']} was the hottest (mean {hot['summer_mean']:.1f} °C) and {cool['name']} the coolest "
            f"({cool['summer_mean']:.1f} °C). Days that reached {config['personal_twist']['hot_day_celsius']} °C: "
            f"{hot['hot_days']} against {cool['hot_days']}. The hottest cities are in the south, the coolest on the coast.")
