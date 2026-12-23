"""Text and pattern functions: name normalization, Arabic names, and regex extraction.
Every function here is tested in tests/test_text_features.py."""
import re
import unicodedata

ARABIC_NAME = re.compile(r"^[\u0621-\u064A\u064B-\u0652\s]+$")      # Arabic letters and tashkeel only


def normalize_latin(name):
    """'Al Hufūf' -> 'al hufuf': no accents, no punctuation, lowercase."""
    letters = unicodedata.normalize("NFKD", str(name))
    letters = "".join(c for c in letters if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", letters.lower())).strip()


def normalize_arabic(name):
    """'القَاهِرة' -> 'القاهره': one form for alef, yaa and taa marbuta, no tashkeel."""
    name = re.sub(r"[\u064B-\u0652\u0640]", "", str(name))            # tashkeel and tatweel
    name = re.sub("[أإآ]", "ا", name).replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"\s+", " ", name).strip()


def split_alternate_names(cell):
    """GeoNames packs all alternate names into one cell, separated by commas."""
    return [n.strip() for n in str(cell).split(",") if n.strip()] if isinstance(cell, str) else []


def arabic_name(cell):
    """Pick one Arabic name: the most repeated one, then the best spelling, then the shortest."""
    names = [re.sub(r"[\u064B-\u0652]", "", n) for n in split_alternate_names(cell) if ARABIC_NAME.match(n)]
    names = [re.sub("^ا+ال", "ال", n) for n in names]                  # a typing mistake: "ااالخرطوم"
    if not names:
        return None
    # "بصرة" and "البصرة" count as one name; the better spelling has "ال" and does not end with "ى" or "ه"
    forms = [normalize_arabic(n).removeprefix("ال") for n in names]
    return max(names, key=lambda n: (forms.count(normalize_arabic(n).removeprefix("ال")), n.startswith("ال"),
                                     not n.endswith(("ى", "ه")), -len(n)))


def parse_population(text):
    """'5,200,000 (2021) [4]' -> (5200000, 2021). The year is None when the cell has no year."""
    text = re.sub(r"\[.*?\]", "", str(text))                          # remove footnotes like [ 4 ]
    year = re.search(r"\b(1[89]\d{2}|20\d{2})\b(?!,)", re.sub(r"\d{1,3}(,\d{3})+", "", text))
    number = re.search(r"\d{1,3}(?:,\d{3})+|\d{5,}", text)
    return (int(number.group().replace(",", "")) if number else None,
            int(year.group()) if year else None)


def parse_founding_year(text):
    """'968 CE [ 4 ]' -> 968, '332 BCE' -> -332, '7th century' -> 601. Negative means BCE."""
    text = re.sub(r"\[.*?\]", "", str(text)).replace(",", "")
    number = re.search(r"\d+", text)
    if not number:
        return None
    year = int(number.group())
    is_bce = bool(re.search(r"\bBCE?\b", text))
    if "century" in text.lower():                                      # use the start of the century
        year = year * 100 if is_bce else (year - 1) * 100 + 1
    return -year if is_bce else year
