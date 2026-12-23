"""Stage 2: Integration. Match Wikipedia names to GeoNames, then merge the sources."""
import pandas as pd
from rapidfuzz import fuzz

from text_features import normalize_latin, split_alternate_names
from utils import INTERIM, REJECTED, REPORTS, get_logger

log = get_logger()

COUNTRY_CODES = {
    "Algeria": "DZ", "Bahrain": "BH", "Comoros": "KM", "Djibouti": "DJ", "Egypt": "EG", "Iraq": "IQ",
    "Jordan": "JO", "Kuwait": "KW", "Lebanon": "LB", "Libya": "LY", "Mauritania": "MR", "Morocco": "MA",
    "Oman": "OM", "Palestine": "PS", "Qatar": "QA", "Saudi Arabia": "SA", "Somalia": "SO", "Sudan": "SD",
    "Syria": "SY", "Tunisia": "TN", "United Arab Emirates": "AE", "Yemen": "YE"}


def name_score(wiki_name, names):
    """Best similarity (0-100) between one Wikipedia name and all names of a GeoNames city."""
    return max(fuzz.ratio(normalize_latin(wiki_name), normalize_latin(n)) for n in names)


def match_cities(wiki, cities, config):
    """Fuzzy match inside the same country only. Two countries can have a city with the same name."""
    accept, review = config["matching"]["accept_score"], config["matching"]["review_score"]
    rows = []
    for w in wiki.itertuples():
        code = COUNTRY_CODES[w.wiki_country]
        candidates = cities[cities["country_code"] == code].copy()
        candidates["score"] = [
            name_score(w.wiki_city, [c.name, c.asciiname, *split_alternate_names(c.alternatenames)])
            for c in candidates.itertuples(index=False)]
        # Equal scores: take the bigger city, because Wikipedia lists the largest ones
        best, second = candidates.sort_values(["score", "population"], ascending=False).head(2).itertuples()
        decision = "accepted" if best.score >= accept else "needs review" if best.score >= review else "rejected"
        rows.append({
            "wiki_city": w.wiki_city, "country_code": code, "geonameid": best.geonameid,
            "geonames_name": best.name, "score": round(best.score, 1),
            "score_main_name_only": round(name_score(w.wiki_city, [best.name]), 1),
            "second_candidate": second.name, "second_score": round(second.score, 1),
            "wiki_population": w.wiki_population, "geonames_population": best.population,
            "decision": decision})
    return pd.DataFrame(rows)


def checked_merge(left, right, key, name, report):
    """One-to-one left merge that checks the keys and counts the matches."""
    for side, table in (("left", left), ("right", right)):
        if table[key].duplicated().any():
            raise ValueError(f"{name}: duplicate keys in the {side} table")
    counts = left[[key]].merge(right[[key]], on=key, how="outer", indicator=True)["_merge"].value_counts()
    merged = left.merge(right, on=key, how="left", validate="one_to_one")
    report.append({"merge": name, "key": key, "cardinality": "one-to-one",
                   "rows_before": len(left), "rows_after": len(merged), "matched": counts["both"],
                   "only_left": counts["left_only"], "only_right": counts["right_only"]})
    log.info("Merge %s: %s matched, %s only left, %s only right, rows %s -> %s", name, counts["both"],
             counts["left_only"], counts["right_only"], len(left), len(merged))
    return merged


def write_integration_report(report, review):
    renamed = review[review["score_main_name_only"] < 90]
    text = f"""# Integration report

Written by `src/integration.py`. Every merge is a left merge that keeps all cities and stops if a key is repeated.

{pd.DataFrame(report).to_markdown(index=False)}

- Merge 1 adds the Wikipedia columns. "only_left" are GeoNames cities that are not in the Wikipedia table, which is expected: the table lists only cities above 1 million.
- Merge 2 adds the weather coverage. "only_left" are cities with no saved weather file.

## City name matching

- Names are compared only inside the same country, after normalization (lowercase, no accents).
- The score is `rapidfuzz.fuzz.ratio` against the main name and all alternate names of GeoNames.
- Decisions: {review['decision'].value_counts().to_dict()}. All pairs are in `data/interim/city_match_review.csv`.
- {len(renamed)} cities have a different main spelling and were found through the alternate names:

{renamed[['wiki_city', 'geonames_name', 'score_main_name_only', 'score']].to_markdown(index=False)}
"""
    (REPORTS / "integration_report.md").write_text(text, encoding="utf-8")


def run(config):
    cities = pd.read_csv(INTERIM / "geonames_arab.csv", keep_default_na=False, na_values=[""])
    wiki = pd.read_csv(INTERIM / "wikipedia_cities.csv")
    weather = pd.read_csv(INTERIM / "weather_daily_raw.csv.gz")

    review = match_cities(wiki, cities, config)
    review.to_csv(INTERIM / "city_match_review.csv", index=False, encoding="utf-8-sig")
    accepted = review["decision"] == "accepted"
    not_matched = review[~accepted].assign(reject_reason="no accepted GeoNames match")
    not_matched.to_csv(REJECTED / "wikipedia_not_matched.csv", index=False, encoding="utf-8-sig")

    matched = review.loc[accepted, ["geonameid", "wiki_city", "score"]].rename(columns={"score": "match_score"})
    wiki_columns = ["wiki_city", "wiki_rank", "wiki_population", "wiki_founded_raw"]
    matched = matched.merge(wiki[wiki_columns], on="wiki_city", validate="one_to_one")
    coverage = weather.groupby("geonameid").agg(
        weather_days=("date_raw", "size"), api_timezone=("api_timezone", "first")).reset_index()

    report = []
    merged = checked_merge(cities, matched, "geonameid", "1. GeoNames + Wikipedia", report)
    merged = checked_merge(merged, coverage, "geonameid", "2. cities + weather coverage", report)
    merged.to_csv(INTERIM / "cities_integrated.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(report).to_csv(INTERIM / "merge_counts.csv", index=False)
    write_integration_report(report, review)
    log.info("Integration: %s of %s Wikipedia cities matched", accepted.sum(), len(review))
