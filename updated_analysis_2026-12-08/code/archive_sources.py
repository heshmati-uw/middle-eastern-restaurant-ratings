"""Cuisine aliases and shared Dropbox input locations."""
import os
from pathlib import Path
import re
import unicodedata

DROPBOX_ROOT = Path(os.environ.get("DEC08_DROPBOX_ROOT", "."))
RAW = DROPBOX_ROOT / "analysis/2025-08-18-rohan/inputs"

MENA = {
    "Iran": "iranian|persian", "Iraq": "iraqi", "Syria": "syrian", "Yemen": "yemeni|yemenite",
    "Lebanon": "lebanese", "Palestine": "palestinian", "Jordan": "jordanian",
    "Egypt": "egyptian", "Morocco": "moroccan", "Algeria": "algerian", "Tunisia": "tunisian",
    "Libya": "libyan", "Sudan": "sudanese", "Somalia": "somali|somalian",
    "Saudi Arabia": "saudi arabian|saudi|hejazi|hijazi", "Oman": "omani",
    "United Arab Emirates": "emirati", "Kuwait": "kuwaiti", "Bahrain": "bahraini",
    "Qatar": "qatari", "Cyprus": "cypriot", "Afghanistan": "afghan|afghani",
    "Armenia": "armenian",
}
COUNTRY_WORDS = {w: country for country, words in MENA.items() for w in words.split("|")}
COUNTRY_ALT = "|".join(re.escape(w) for w in sorted(COUNTRY_WORDS, key=len, reverse=True))
CATEGORY = re.compile(r"^(?:" + COUNTRY_ALT + r"|middle eastern|north african|mediterranean) restaurant$")

def normalize(value):
    value = unicodedata.normalize("NFKD", value.casefold().replace("ı", "i"))
    value = "".join(c for c in value if not unicodedata.combining(c))
    return " ".join(re.sub(r"[\W_]+", " ", value).split())
