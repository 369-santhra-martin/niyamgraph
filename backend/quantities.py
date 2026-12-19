"""Compare decimal quantities exactly, using separate fixed and calendar units."""

import re
from fractions import Fraction
from unicodedata import normalize

UNITS = {}


def register(dimension, scale, names):
    for name in names.split():
        UNITS[name] = (dimension, Fraction(scale))


register("seconds", 1, "s sec secs second seconds")
register("seconds", 60, "min mins minute minutes")
register("seconds", 3600, "h hr hrs hour hours")
register("seconds", 86400, "d day days")
register("seconds", 604800, "wk wks week weeks")
register("months", 1, "mo mos month months")
register("months", 12, "yr yrs year years")
register("ratio", "1/100", "% pct percent")
register("ratio", "1/10000", "bp bps")
for code, names in [
    ("INR", "inr ₹ rs rupee rupees"),
    ("USD", "usd $ dollar dollars"),
    ("EUR", "eur € euro euros"),
    ("GBP", "gbp £"),
]:
    register(code, 1, names)

CURRENCY = r"(?:inr|usd|eur|gbp|rs\.?|[₹$€£])"
NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+"
UNIT = "|".join(map(re.escape, sorted(UNITS, key=len, reverse=True)))
MATCH = re.compile(
    rf"(?<![\w.+/−-])(?:(?P<prefix>{CURRENCY})\s*)?(?P<num>{NUMBER})[ \t-]*(?P<unit>{UNIT})?(?![\w%]|[.,]\d)"
)
DATE = re.compile(r"\b\d{4}-\d\d-\d\d\b")
UNSUPPORTED = re.compile(
    r"\b(?:thousand|million|billion|crores?|lakhs?|half|quarter|double|twice|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred)\b\s*(?:"
    + UNIT
    + r"|\d|hours?|days?)\b|\b(?:dozen|half|twice|double|crores?|lakhs?|million|billion|thousand|hundred|per\s+(?:annum|day|week|month|year|hour)|percentage points?)\b|[<>≤≥]|\d\s*(?:/|[-–+]\s*\d)"
)


def parse(text):
    text = DATE.sub(" ", normalize("NFKC", text).casefold())
    text = re.sub(r"\bbasis points?\b", "bps", text)
    text = re.sub(r"\bper cent\b", "percent", text)
    if re.search(r"[-+−–]\s*\d", text) or UNSUPPORTED.search(text):
        raise ValueError("Unsupported magnitude or expression")
    values = []

    def consume(match):
        prefix = match["prefix"]
        unit = match["unit"]
        if bool(prefix) == bool(unit):
            raise ValueError("Missing or ambiguous unit")
        dim, scale = UNITS[(unit or prefix).rstrip(".")]
        values.append((dim, Fraction(match["num"].replace(",", "")) * scale))
        return " "

    rest = MATCH.sub(consume, text)
    if re.search(r"\d|[%$₹£€]", rest) or (
        values and re.search(r"\b(?:" + UNIT + r")\b", rest)
    ):
        raise ValueError("Unparsed quantity")
    if values and re.search(r"\b(?:under|over)\s+\d", text):
        raise ValueError("Unsupported inequality")
    if values and re.search(
        r"\b(?:less than|more than|fewer than|greater than|or less|or more|approximately|about to|around|plus|minus|roughly)\b|[/~≈]",
        rest,
    ):
        raise ValueError("Unsupported comparator or rate")
    return values, rest


def supported(question, body):
    try:
        claims, premise = parse(question)
        if not claims:
            return True
        evidence, source = parse(body)
        for words in (("minimum", "at least"), ("maximum", "at most", "within")):
            if any(word in premise for word in words) and not any(
                word in source for word in words
            ):
                return False
        return len(claims) == 1 and claims[0] in evidence
    except ValueError:
        return False
