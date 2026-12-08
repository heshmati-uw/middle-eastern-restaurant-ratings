"""Shared, explicit positioning map, independent of review outcomes."""
from pathlib import Path
import json,re
H=Path(__file__).resolve().parent
BROAD={'halal restaurant','kebab shop','shawarma restaurant'}
EXPLICIT={c.casefold() for c in json.loads((H/'config.json').read_text())['me_categories']}-BROAD
CUE=re.compile(r'\b(?:middle\s+eastern|north\s+african|persian|iranian|iraqi|syrian|yemeni|yemenite|libyan|somali|somalian|sudanese|lebanese|egyptian|moroccan|afghan|afghani|armenian|palestinian|jordanian|kuwaiti|qatari|bahraini|omani)\b',re.I)
def classify(cats,name):
 cat=any(c.casefold() in EXPLICIT or CUE.search(c) for c in cats)
 nm=bool(CUE.search(name));med=any('mediterranean' in c.casefold() for c in cats)
 group='ME/country-disclosing' if cat or nm else 'Mediterranean' if cats and 'mediterranean' in cats[0].casefold() else 'Generic/other'
 return bool(cat),nm,med,group
