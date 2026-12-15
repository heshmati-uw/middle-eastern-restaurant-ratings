import sys
import pandas as pd, numpy as np
priv, outcsv = sys.argv[1], sys.argv[2]
m = pd.read_csv(priv + "/coding/merged.csv")
adj = {108: "P", 221: "C", 230: "P", 276: "P", 413: "P", 436: "P", 507: "P"}
m["gold"] = np.where(m.code1 == m.code2, m.code1, m.item.map(adj))
m["g_p"] = m.gold.isin(["P", "M"]); m["g_c"] = m.gold.isin(["C", "M"])
v1 = pd.read_pickle(priv + "/flagged_v1.pkl"); v2 = pd.read_pickle(priv + "/flagged.pkl")
m = m.join(v2[["praise", "complaint", "old_score"]], on="idx")
# v1 strata (disjoint) and population sizes
v1f = v1.praise | v1.complaint
N = {"praise": int((v1.praise & ~v1.complaint).sum()), "complaint": int(v1.complaint.sum()), "none": int((~v1f).sum())}
s = m[m.src != "old"].copy()
s["w"] = s.src.map(lambda k: N[k] / (s.src == k).sum())
rows = []
def est(flag, gold, lab):
    tp = (s.w * (s[flag] & s[gold])).sum(); fp = (s.w * (s[flag] & ~s[gold])).sum(); fn = (s.w * (~s[flag] & s[gold])).sum()
    rows.append(dict(measure=lab, precision=tp / (tp + fp), recall=tp / (tp + fn),
                     flagged_in_sample=int(s[flag].sum()), true_in_sample=int((s[flag] & s[gold]).sum()),
                     missed_in_sample=int((~s[flag] & s[gold]).sum())))
est("praise", "g_p", "New measure, praise flag")
est("complaint", "g_c", "New measure, complaint flag")
o = m[m.src == "old"]
rows.append(dict(measure="Old dictionary, any match (80 random matched reviews)", precision=(o.g_p | o.g_c).mean(), recall=np.nan,
                 flagged_in_sample=len(o), true_in_sample=int((o.g_p | o.g_c).sum()), missed_in_sample=np.nan))
r = pd.DataFrame(rows); r.to_csv(outcsv, index=False); print(r.round(3).to_string())
agree = (m.code1 == m.code2).mean(); p1 = m.code1.value_counts(normalize=True); p2 = m.code2.value_counts(normalize=True)
pe = (p1 * p2).fillna(0).sum(); print("agreement", agree, "kappa", (agree - pe) / (1 - pe), N)
# misses and false positives for inspection (private)
m[(m.src != "old") & ((m.praise != m.g_p) | (m.complaint != m.g_c))][["item", "src", "gold", "praise", "complaint"]].to_csv(priv + "/coding/errors.csv", index=False)
print(pd.read_csv(priv + "/coding/errors.csv").to_string())
# old score among coded none vs judgments
print(m.groupby("g_p").old_score.agg(["mean", "count"]))
