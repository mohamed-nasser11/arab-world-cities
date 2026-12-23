# Visualization notes

Written by `src/publishing.py`. The numbers come from the data.

## Figure 1: Monthly temperature of six cities in 2025

![Monthly temperature of six cities in 2025](figures/1_monthly_temperature.png)

**How to read it:** Each line is one city. Left to right is January to December, and higher means hotter.

**What we found:** Baghdad changes most during the year (27.8 °C between its coldest and hottest month), and Khartoum changes least (11.0 °C).

## Figure 2: The 20 largest cities in the Arab world

![The 20 largest cities in the Arab world](figures/2_largest_cities.png)

**How to read it:** Each bar is one city. A longer bar means more people.

**What we found:** Cairo is the largest city with 9.6 million people, and number 20 is Erbil with 1.6 million.

## Figure 3: Higher cities are cooler

![Higher cities are cooler](figures/3_elevation_temperature.png)

**How to read it:** Each dot is one city: right means higher above the sea, up means hotter. The orange line is the general trend.

**What we found:** Higher cities are cooler: about 4.9 °C less for every 1,000 m (correlation -0.48). The outlier is Wad Medani: 31.1 °C at 410 m, 9.4 °C above the line.

## Figure 4: Missing values before and after cleaning

![Missing values before and after cleaning](figures/4_missing_values.png)

**How to read it:** Grey is before cleaning and blue is after. A shorter blue bar means the column improved. 'Dropped' means we removed the column.

**What we found:** Missing elevation fell from 98.5% to 0.1% because we use the dem column. Columns with only a grey bar were dropped, and Wikipedia columns stay mostly empty because the page lists only the largest cities.

## Figure 5: City population before and after cleaning

![City population before and after cleaning](figures/5_population_before_after.png)

**How to read it:** The box holds the middle half of the cities and the line inside it is the median. Circles are very large cities. Each main step on the axis is 10 times the one before.

**What we found:** The median stays close (45,080 before, 45,666 after), so removing 96 rows (not cities, or repeated) did not distort the data.

## Figure 6: How many cities found a match in each merge

![How many cities found a match in each merge](figures/6_merge_result.png)

**How to read it:** Blue cities were found in both tables. Grey cities had no match, and we kept them. Orange would be rows that exist only in the added table.

**What we found:** All 46 matched Wikipedia cities were found in GeoNames; the other 1,576 cities exist only in GeoNames because Wikipedia lists only cities above 1 million people. 331 clean cities have no weather file.

## Figure 7: The hottest and coolest Egyptian cities in summer 2025

![The hottest and coolest Egyptian cities in summer 2025](figures/7_egypt_summer.png)

**How to read it:** Each bar is the average temperature of one city from June to August. Orange is the 10 hottest, blue is the 10 coolest.

**What we found:** Darāw was the hottest (mean 35.4 °C) and An-Najaylah the coolest (25.5 °C). Days that reached 40 °C: 79 against 1. The hottest cities are in the south, the coolest on the coast.
