# Integration report

Written by `src/integration.py`. Every merge is a left merge that keeps all cities and stops if a key is repeated.

| merge                        | key       | cardinality   |   rows_before |   rows_after |   matched |   only_left |   only_right |
|:-----------------------------|:----------|:--------------|--------------:|-------------:|----------:|------------:|-------------:|
| 1. GeoNames + Wikipedia      | geonameid | one-to-one    |          1622 |         1622 |        46 |        1576 |            0 |
| 2. cities + weather coverage | geonameid | one-to-one    |          1622 |         1622 |      1283 |         339 |            0 |

- Merge 1 adds the Wikipedia columns. "only_left" are GeoNames cities that are not in the Wikipedia table, which is expected: the table lists only cities above 1 million.
- Merge 2 adds the weather coverage. "only_left" are cities with no saved weather file.

## City name matching

- Names are compared only inside the same country, after normalization (lowercase, no accents).
- The score is `rapidfuzz.fuzz.ratio` against the main name and all alternate names of GeoNames.
- Decisions: {'accepted': 46}. All pairs are in `data/interim/city_match_review.csv`.
- 7 cities have a different main spelling and were found through the alternate names:

| wiki_city   | geonames_name   |   score_main_name_only |   score |
|:------------|:----------------|-----------------------:|--------:|
| Mecca       | Makkah          |                   36.4 |     100 |
| Gaza City   | Gaza            |                   61.5 |     100 |
| Medina      | Madinah         |                   76.9 |     100 |
| Hargeisa    | Hargeysa        |                   87.5 |     100 |
| Fez         | Fes             |                   66.7 |     100 |
| Hofuf       | Al Hufūf        |                   61.5 |     100 |
| Al Ain      | Al Ain City     |                   70.6 |     100 |
