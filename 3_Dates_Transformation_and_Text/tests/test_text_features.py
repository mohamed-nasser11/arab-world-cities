"""Run with:  python -m pytest tests"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from cleaning import fix_missing_codes
from text_features import (arabic_name, normalize_arabic, normalize_latin, parse_founding_year,
                           parse_population)
from utils import REFERENCE


@pytest.mark.parametrize("text, expected", [
    ("5,200,000 (2021) [4]", (5200000, 2021)),
    ("23,200,000", (23200000, None)),
    ("1,276,000 [ 32 ]", (1276000, None)),
    ("2,019,000", (2019000, None)),                 # 2,019,000 is not the year 2019
    ("unknown", (None, None)),
])
def test_population_is_separated_from_year_and_footnotes(text, expected):
    assert parse_population(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("968 CE [ 4 ]", 968), ("332 BCE [ 9 ]", -332), ("AD 944", 944), ("7th century", 601),
    ("15th century BC", -1500), ("~8,000–10,000 BCE [ 15 ]", -8000), ("1760s [ 38 ]", 1760), ("", None),
])
def test_founding_year(text, expected):
    assert parse_founding_year(text) == expected


def test_arabic_names():
    assert normalize_arabic("القَاهِرة") == "القاهره"
    assert normalize_arabic("أسوان") == normalize_arabic("اسوان")
    assert arabic_name("Cairo,Kairo,القاهرة,کائرو") == "القاهرة"      # the last one is Urdu
    assert arabic_name("ااالخرطوم,خارطوم,خرطوم") == "الخرطوم"
    assert arabic_name("تنجه,طنجة") == "طنجة"
    assert arabic_name(None) is None


def test_our_arabic_names_list():
    names = pd.read_csv(REFERENCE / "arabic_names.csv")
    assert names["geonameid"].is_unique
    assert names["name_ar"].str.fullmatch("[ء-ي0-9 ]+").all()      # Arabic letters, and "6" for 6 أكتوبر


def test_latin_names():
    assert normalize_latin("Al Hufūf") == "al hufuf"


def test_zero_population_becomes_missing():
    cities = pd.DataFrame({"population": [0, 500], "dem": [-9999, 20]})
    cleaned, _ = fix_missing_codes(cities, {"cleaning": {"missing_elevation_code": -9999}})
    assert cleaned["population"].isna().tolist() == [True, False]
    assert cleaned["elevation_m"].isna().tolist() == [True, False]
