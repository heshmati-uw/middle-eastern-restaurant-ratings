"""Keyword dictionary for what reviews discuss (version 1, 2026-12-16).

Each topic is a case-insensitive regular expression applied to the review text (Google translations: English part only).
A review mentions a topic if the pattern matches anywhere. 'no_dish' = text review with neither dish list matched.
Authenticity reuses the validated December 15 measure (authenticity_2026-12-15/code/measure.py): praise or complaint.
The split between culturally distinctive and broadly familiar dishes is a judgment call, written out here so it can be argued with.
"""
import re, sys, pathlib

def w(*terms):
    return re.compile(r"\b(?:" + "|".join(terms) + r")\b", re.I)

# Culturally distinctive Middle Eastern dishes and ingredients (less likely known to a general US diner in 2016)
ME_DISH = w(r"baba\s*(?:gh|g)?an+o[uo]?sh", r"baba\s*ganouj", r"mutab+al", r"kib+e+h?", r"kub+e+h?", r"koo?bideh?", r"kubideh?",
            r"tahdig", r"ghormeh", r"gormeh", r"sabzi", r"fesen?jo?a?n", r"joo?jeh", r"barg", r"chel+o", r"zereshk", r"kashk",
            r"mirza\s*ghasemi", r"kashk[\s-]*e?[\s-]*bademjan", r"bademjan", r"mast[\s-]*o[\s-]*khiar", r"tadig", r"sholeh\s*zard",
            r"faloodeh?", r"bastani", r"mujad+a?ra", r"mjad+ra", r"man(?:a|ou)?(?:k|q)(?:ee|i)?sh(?:e|eh)?", r"manoushe?h?",
            r"mansaf", r"maqlouba", r"maqluba", r"makloub[ae]h?", r"shish\s*ta(?:w|o)u?(?:k|q)", r"ta(?:w|o)ok", r"toum",
            r"lab(?:a|e)neh?", r"lebni", r"za'?atar", r"zaatar", r"sumac", r"fat+ou?sh", r"muhamm?ara", r"ful\s*medames",
            r"foul\s*(?:medames|mudammas)?", r"lahmacun", r"lahm\s*bi\s*ajeen", r"iskender", r"pide", r"b(?:o|ö)rek",
            r"k(?:u|ü)nefe", r"kna?feh?", r"kanafeh?", r"kunafa", r"ma'?amoul", r"halloumi", r"sujuk", r"soujouk", r"basterma",
            r"pastirma", r"kofte", r"adana", r"ayran", r"doogh", r"dugh", r"sahlab", r"salep", r"freekeh", r"moghrabieh",
            r"shanklish", r"arayes", r"sfee?ha", r"fatayer", r"musakhan", r"mak(?:d|t)ous", r"molokh(?:i|e)y+a", r"mloukhieh",
            r"tabouleh?(?=\s+with\s+bulgur)")
# Broadly familiar Mediterranean dishes (common on mainstream US menus by 2016)
MED_DISH = w(r"hum+[oua]s", r"hom+[ou]s", r"houmm?ous", r"falafel", r"felafel", r"gyros?", r"pita(?!\s+jungle)", r"pitas", r"kebabs?", r"kabobs?", r"kebobs?",
             r"kababs?", r"shawarma", r"shwarma", r"schwarma", r"shawerma", r"tab+ou?leh?", r"tabouli", r"tab+ouleh", r"baklava",
             r"dolmas?", r"dolmades", r"grape\s*leaves", r"tzatziki", r"tzaziki", r"greek\s+salad", r"souvlaki", r"spanakopita",
             r"moussaka", r"rice\s+pilaf", r"pilaf", r"feta", r"lamb", r"kofta", r"kafta", r"couscous", r"tahini", r"halva",
             r"lentil\s+soup", r"shish\s*kebab", r"shish\s*kabob", r"mezze?", r"meze")
OWNER_STAFF = w(r"owners?", r"owned\s+by", r"family[\s-]+(?:owned|run|operated|business|restaurant)", r"husband\s+and\s+wife",
                r"mom\s+and\s+pop", r"proprietors?", r"his\s+(?:wife|family|son|daughter|brother|mother|mom)",
                r"her\s+(?:husband|family|son|daughter|mother|mom)", r"their\s+(?:family|son|daughter|kids)",
                r"staff", r"employees?", r"waiters?", r"waitress(?:es)?", r"servers?", r"cashiers?", r"the\s+chef", r"hosts?", r"hostess")
IDENTITY = w(r"persian", r"iranian", r"lebanese", r"turkish", r"arab", r"arabs", r"arabic", r"arabian", r"middle[\s-]*eastern",
             r"syrian", r"iraqi", r"afghan(?:i|s)?", r"armenian", r"egyptian", r"moroccan", r"palestinian", r"kurdish", r"yemeni",
             r"yemenite", r"jordanian", r"levantine", r"assyrian", r"chaldean", r"saudi", r"tunisian", r"algerian", r"libyan",
             r"iran", r"lebanon", r"turkey(?!\s*(?:sandwich|club|burger|wrap|bacon|breast|leg|dinner|melt|sub|chili|meatloaf|panini))",
             r"syria", r"iraq", r"afghanistan", r"armenia", r"egypt", r"morocco", r"palestine", r"persia", r"beirut", r"tehran",
             r"istanbul", r"middle\s+east")
RELIGION = w(r"halal", r"zabiha", r"zabeeha", r"muslims?", r"islam", r"islamic", r"mosque", r"masjid", r"ramadan", r"iftar",
             r"hijab", r"kosher")
ALCOHOL = w(r"beers?", r"wines?(?!\s+(?:sauce|reduction|vinegar))", r"alcohol", r"alcoholic", r"liquor", r"cocktails?", r"booze", r"byob", r"happy\s+hour",
            r"margaritas?", r"sangria", r"mimosas?", r"arak", r"raki", r"ouzo", r"full\s+bar", r"drafts?\s+beer", r"on\s+tap", r"ipa", r"bartenders?")
# Explicit politics, narrow: parties, the 2016-17 events, immigration and refugees, political talk, terrorism.
# MAGA and ISIS count only in capitals ("maga portions", the name Isis); bare liberal/conservative are left out ("liberal portions").
POLITICS = re.compile(r"\b(?:" + "|".join([r"trump", r"travel\s+ban", r"muslim\s+ban", r"immigrants?", r"immigration", r"immigrated",
                      r"refugees?", r"deport(?:ed|ation)", r"politic(?:s|al|ally)", r"election", r"solidarity", r"stand\s+with",
                      r"democrats?", r"republicans?", r"terroris[tm]s?"]) + r")\b", re.I)
POLITICS_CAPS = re.compile(r"\b(?:MAGA|ISIS)\b")
# Accusations or mentions of discrimination (split out of politics after the hand-check)
DISCRIMINATION = w(r"racis[tm]s?", r"bigot(?:s|ry|ed)?", r"xenophob(?:ia|ic|es?)", r"discrimination", r"discriminated\s+against",
                   r"anti[\s-]+(?:muslim|arab|immigrant|semitic|semitism)", r"hate\s+crimes?", r"islamophob(?:ia|ic)")
SERVICE = w(r"service", r"attentive", r"prompt(?:ly)?", r"rude(?:ly|ness)?", r"(?<!vegan )(?<!vegan-)(?<!kid )(?<!kid-)(?<!dog )(?<!dog-)(?<!family )(?<!family-)(?<!budget )(?<!budget-)(?<!vegetarian )(?<!vegetarian-)friendly", r"unfriendly", r"hospitality", r"hospitable",
            r"welcom(?:e|ed|ing)", r"courteous", r"polite", r"waited", r"wait\s+time", r"took\s+forever", r"slow(?:ly)?",
            r"quick(?:ly)?", r"helpful", r"customer\s+service")
PRICE = w(r"prices?", r"priced", r"pricey", r"pricy", r"cheap(?:er|est)?", r"expensive", r"inexpensive", r"overpriced", r"affordable",
          r"value", r"worth\s+(?:the|every)\s+(?:money|price|penny|cost)", r"money'?s\s+worth", r"for\s+the\s+money", r"waste\s+of\s+money",
          r"costs?", r"bargain", r"portions?\s+for\s+the\s+price")
AMBIANCE = w(r"ambi(?:a|e)nce", r"atmosphere", r"d[eé]cor", r"cozy", r"cosy", r"music", r"seating",
             r"patio", r"vibes?", r"interior", r"lighting", r"quiet", r"loud", r"noisy", r"romantic", r"setting", r"belly\s+danc(?:e|er|ers|ing)", r"hookah")

TOPICS = {"me_dish": ME_DISH, "med_dish": MED_DISH, "owner_staff": OWNER_STAFF, "identity": IDENTITY, "religion": RELIGION,
          "alcohol": ALCOHOL, "politics": POLITICS, "discrimination": DISCRIMINATION, "service": SERVICE, "price": PRICE, "ambiance": AMBIANCE}
# Used only to place the snippet window when hand-checking authenticity matches (the coding itself uses measure.flags)
AUTH_HINT = re.compile(r"\b(?:authentic\w*|inauthentic|unauthentic|genuine|real|fake|americani[sz]ed|like (?:back )?home|back home|like my (?:mom|grand\w*)|like in)\b", re.I)

ORDER = ["me_dish", "med_dish", "no_dish", "owner_staff", "identity", "religion", "alcohol", "authenticity", "politics", "discrimination", "service", "price", "ambiance"]


def load_auth(repo_root):
    sys.path.insert(0, str(pathlib.Path(repo_root) / "authenticity_2026-12-15" / "code"))
    import measure
    return measure


def clean(t):
    if not isinstance(t, str):
        return None
    if "(Translated by Google)" in t:
        t = t.split("(Original)")[0].replace("(Translated by Google)", "")
    t = t.replace("’", "'").replace("‘", "'").strip()
    return t or None


def code_text(t, measure):
    """Return a dict of 0/1 topic flags for one review text (None if no text)."""
    t = clean(t)
    if t is None:
        return None
    out = {k: int(bool(p.search(t))) for k, p in TOPICS.items()}
    out["politics"] = int(out["politics"] or bool(POLITICS_CAPS.search(t)))
    out["no_dish"] = int(not (out["me_dish"] or out["med_dish"]))
    f = measure.flags(t)
    out["authenticity"] = int(bool(f and (f["praise"] or f["complaint"])))
    return out
