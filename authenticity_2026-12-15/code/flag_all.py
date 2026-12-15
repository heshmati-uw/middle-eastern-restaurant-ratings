import sys, re, json
sys.path.insert(0, sys.argv[3])
import pandas as pd, numpy as np
from measure import flags, clean
d = pd.read_pickle(sys.argv[1])
d = d[d.text.notna()].copy()
f = pd.DataFrame([flags(t) or {} for t in d.text], index=d.index)
d = d.join(f)
# old dictionary (Dec 8 authenticity_dictionary.json), same matching as raw_runs.py I1
w = {k.lower(): v for k, v in json.load(open(sys.argv[4])).items()}
terms = re.compile(r"\b(?:" + "|".join(re.escape(t).replace(r"\ ", r"\s+") for t in w) + r")\b")
def old(txt):
    words = txt.lower().replace("‑", "-").replace("‐", "-")
    m = [" ".join(x.group().split()) for x in terms.finditer(words)]
    return (sum(w[x] for x in m) / (50 * len(m)) - 1, "|".join(m)) if m else (np.nan, "")
o = [old(t) for t in d.text]
d["old_score"] = [x[0] for x in o]; d["old_terms"] = [x[1] for x in o]
d.to_pickle(sys.argv[2])
print(len(d)); print(d.groupby("group")[["praise","complaint","pos_auth","real","home","neg_auth","negreal","neghome","amer","any_auth"]].mean().round(4).T)
print("old matched share", d.old_score.notna().mean())
