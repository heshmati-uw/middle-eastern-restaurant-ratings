"""Targeted authenticity flags (review level), version 3.
praise    = the reviewer vouches for authenticity (authentic, real/genuine + cuisine, tastes like home or a named place)
complaint = the reviewer says it is not authentic (negated authentic, not real/fake + cuisine, Americanized, not like home)
Uncertain uses ("can't say if it's authentic") count as neither.
When a review has both, it is coded as a complaint only (mixed judgments are rare in the hand-coded sample)."""
import re
CUIS = (r"(?:lebanese|persian|iranian|turkish|greek|middle[\s-]*eastern|mediterranean|arab(?:ic|ian)?|israeli|moroccan|"
        r"egyptian|syrian|palestinian|iraqi|afghan(?:i)?|armenian|yemeni|jordanian|kurdish|levantine|assyrian|chaldean|"
        r"tunisian|algerian|libyan|saudi|falafel|shawarma|shwarma|schwarma|gyros?|hummus|houmous|kebabs?|kabobs?|kebobs?|"
        r"kababs?|baklava|tabbouleh|tabouli|fattoush|kibbeh?|dolmas?|koobideh|tahdig|doner|pita|cuisine|recipes?)")
PLACE = (r"(?:lebanon|beirut|iran|persia|tehran|turkey|istanbul|greece|athens|israel|morocco|egypt|cairo|syria|damascus|"
         r"palestine|iraq|baghdad|afghanistan|armenia|yemen|jordan|amman|(?:the\s+)?middle\s+east|(?:the\s+)?gulf|"
         r"the\s+old\s+country|the\s+motherland|the\s+mediterranean)")
FAM = r"(?:my\s+|our\s+)?(?:mom|mother|mama|grandma|grandmother|nana|teta|aunt|auntie|grandpa)(?:'?s)?"
NEGW = (r"(?:\bnot\b|\b(?:is|was|are|were|do|does|did|ca|could|would|should|wo|ai|have|has|had)n'?t\b|\bcannot\b|\bno\b|"
        r"\bnothing\b|\bfar\s+from\b|\bhardly\b|\bless\b|\bnever\b|\bnor\b|\blacks?\b|\blacking\b|\bnowhere\s+near\b)")
ADV = r"(?:(?:always|very|really|that|as|so|too|quite|exactly|particularly|totally|truly|remotely|terribly|super|overly|the|most|an?|even|completely|entirely|at|all|taste|tastes|tasted|seem|seems|seemed|feel|feels|felt|look|looks|close|to|be|any|much|of|an|real|true|genuine)\s+){0,4}"
AUTH = r"\bauthentic(?:ally|ity)?\b"
P_AUTH = re.compile(AUTH, re.I)
P_NEGAUTH = re.compile(NEGW + r"\s+" + ADV + AUTH + r"|\binauthentic\b|\bunauthentic\b|\bno\s+authenticity\b", re.I)
P_UNSURE = re.compile(r"(?:\bcan'?t\b|\bcannot\b|\bcould\s*n'?t\b|\bnot\s+sure\b|\bunsure\b|\bno\s+expert\b|\bnot\s+an?\s+expert\b|"
                      r"\bdon'?t\s+know\b|\bnot\s+(?:qualified|familiar)\b|\bno\s+idea\b|\bwasn'?t\s+sure\b|\bwonder\b)"
                      r"[^.!?\n]{0,45}?" + AUTH, re.I)
P_COND = re.compile(r"(?:\blooking\s+for\b|\bwant(?:ed|ing)?\b|\bcraving\b|\bin\s+search\s+of\b|\bexpect(?:ed|ing)?\b|\bhoping\s+for\b|"
                    r"\bif\s+you\s+(?:like|want|are\s+after)\b)\s+(?:(?:an?|some|good|real|true|the|for)\s+){0,2}" + AUTH, re.I)
P_REAL = re.compile(r"\b(?:real|genuine|true|legit(?:imate)?)\s+(?:deal\s+)?" + CUIS + r"\b|\bthe\s+real\s+deal\b|\bthe\s+real\s+thing\b", re.I)
P_NEGREAL = re.compile(NEGW + r"\s+" + ADV + r"(?:real|genuine|true|legit(?:imate)?)\s+" + CUIS + r"\b|\bnot\s+the\s+real\s+(?:deal|thing)\b|\bfake\s+" + CUIS + r"\b", re.I)
HOMEOBJ = r"(?:back\s+home\b|home\b(?:[\s-]+cook(?:ing|ed)\b)?|" + FAM + r"\b(?:\s+(?:food|cooking))?|(?:(?:the\s+)?(?:food|cuisines?|dishes)\s+)?(?:(?:in|of|from|back\s+in)\s+)?" + PLACE + r"\b)"
P_HOME = re.compile(r"(?:\btaste[sd]?\s+(?:just\s+)?like|\btastes?\s+of|\btaste\s+of|\bjust\s+like|\blike\s+(?:being\s+)?(?:in|back\s+in|eating\s+in|at)|"
                    r"\breminds?\s+(?:me|us)\s+of|\breminded\s+(?:me|us)\s+of|\breminiscent\s+of|\bas\s+good\s+as\s+(?:in|back\s+in)?|"
                    r"\btook\s+(?:me|us)\s+back\s+to|\btakes?\s+(?:me|us)\s+back\s+to|\btransported\s+(?:me|us)\s+to|\blike\s+back)\s+"
                    r"(?:(?:the|my|our|being|eating|in|at|to)\s+){0,2}" + HOMEOBJ
                    + r"|\blike\s+(?:back\s+home|home[\s-]+cook(?:ing|ed)|" + FAM + r"\s+(?:makes?|made|used\s+to|food|cooking))", re.I)
P_NEGHOME = re.compile(NEGW + r"\s+" + ADV + r"(?:like|as\s+good\s+as)\s+(?:(?:in|back|at|the|food|my)\s+){0,2}(?:home\b|back\s+home|" + FAM + r"\b|" + PLACE + r"\b)", re.I)
P_AMER = re.compile(r"\bamericani[sz]ed\b|\bwesterni[sz]ed\b|\bwatered[\s-]*down\s+(?:for|to\s+suit|to\s+fit)\s+(?:american|western|the\s+american)", re.I)
P_NEGAMER = re.compile(NEGW + r"\s+(?:(?:the|an?|your|so|too|very|overly|at\s+all)\s+){0,3}(?:americani[sz]ed|westerni[sz]ed)", re.I)

def clean(t):
    if not isinstance(t, str):
        return None
    if "(Translated by Google)" in t:
        t = t.split("(Original)")[0].replace("(Translated by Google)", "")
    return t.replace("’", "'").replace("‘", "'")

def flags(t):
    t = clean(t)
    if not t:
        return None
    n_auth = len(P_AUTH.findall(t))
    n_neg = len(P_NEGAUTH.findall(t)); n_uns = len(P_UNSURE.findall(t)); n_cond = 0
    pos_auth = n_auth - n_neg - n_uns - n_cond > 0
    neg_auth = n_neg > 0 and n_neg > n_uns
    negreal = bool(P_NEGREAL.search(t))
    real = bool(P_REAL.search(t)) and not negreal
    neghome = bool(P_NEGHOME.search(t))
    home = bool(P_HOME.search(t)) and not neghome
    amer = len(P_AMER.findall(t)) > len(P_NEGAMER.findall(t))
    complaint = neg_auth or negreal or neghome or amer
    praise_any = pos_auth or real or home
    return dict(praise=praise_any and not complaint, complaint=complaint, praise_any=praise_any,
                pos_auth=pos_auth, real=real, home=home, neg_auth=neg_auth, negreal=negreal, neghome=neghome,
                amer=amer, any_auth=n_auth > 0)
