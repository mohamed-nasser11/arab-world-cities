# Validation report

Written by `src/validation.py`. 13 of 14 checks passed.

| check                                    | passed   |   failing_rows |
|:-----------------------------------------|:---------|---------------:|
| One row per city                         | PASS     |              0 |
| Required columns are not empty           | PASS     |              0 |
| Latitude is inside the Arab world        | PASS     |              0 |
| Longitude is inside the Arab world       | PASS     |              0 |
| Country is in the Arab League            | PASS     |              0 |
| Population is above 0 where present      | PASS     |              0 |
| Time zone name is valid                  | PASS     |              0 |
| One row per city and month               | PASS     |              0 |
| 12 months for every city with weather    | PASS     |              0 |
| Daily min <= mean <= max                 | PASS     |              0 |
| Temperature is realistic                 | PASS     |              0 |
| GeoNames: raw rows = final + rejected    | PASS     |              0 |
| Wikipedia: raw rows = matched + rejected | PASS     |              0 |
| At least 95% of cities have weather      | FAIL     |            331 |

**Why one check fails:** 331 cities have no weather file yet. Open-Meteo is free but limits the number of requests per day. The download went country by country in alphabetical order of the country code and stopped inside Sudan (SD), so most of Sudan, Somalia, Syria, Tunisia and Yemen is missing. The rule needs 95% of the cities, so it fails. This is missing data, not wrong data: we left the cells empty and did not lower the limit. `python src/pipeline.py --download` gets the rest.
