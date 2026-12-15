"""Checks on the Dec 8 authenticity dictionary used in brown bag item I1 (aggregate only)."""
import sys
import pandas as pd, numpy as np
priv, res = sys.argv[1], sys.argv[2]
d = pd.read_pickle(priv + "/flagged.pkl")
mt = d[d.old_terms != ""]
terms = mt.old_terms.str.split("|")
generic = {"delicious", "fresh", "awesome", "special", "decent", "normal", "usual", "new", "interesting", "unique"}
orig_tr = (mt.old_terms.str.contains("original") & mt.text.str.contains(r"\(Original\)", regex=True)).sum()
top = terms.explode().value_counts()
m = pd.read_csv(priv + "/coding/merged.csv")
adj = {108: "P", 221: "C", 230: "P", 276: "P", 413: "P", 436: "P", 507: "P"}
m["gold"] = np.where(m.code1 == m.code2, m.code1, m.item.map(adj))
o = m[m.src == "old"]
ag = (m.code1 == m.code2).mean(); p1 = m.code1.value_counts(normalize=True); p2 = m.code2.value_counts(normalize=True); pe = (p1 * p2).fillna(0).sum()
r = pd.DataFrame([dict(text_reviews=len(d), matched_reviews=len(mt), matched_share=len(mt) / len(d),
                       share_matched_only_generic=terms.map(lambda x: set(x) <= generic).mean(),
                       matched_on_original_in_translated=int(orig_tr),
                       top1=top.index[0], top1_n=int(top.iloc[0]), top2=top.index[1], top2_n=int(top.iloc[1]), top3=top.index[2], top3_n=int(top.iloc[2]),
                       coded_matched=len(o), coded_matched_with_judgment=int(o.gold.isin(["P", "C", "M"]).sum()),
                       dev_sample_coded=len(m), dev_agreement=ag, dev_kappa=(ag - pe) / (1 - pe))])
r.to_csv(res + "/V0_old_dictionary.csv", index=False); print(r.T)
