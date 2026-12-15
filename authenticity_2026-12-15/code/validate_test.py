import sys
import pandas as pd, numpy as np
priv, outdir = sys.argv[1], sys.argv[2]
m = pd.read_csv(priv + "/coding_test/merged.csv")
adj = {104: "P", 123: "P", 284: "C", 309: "M", 496: "N"}
m["gold"] = np.where(m.code1 == m.code2, m.code1, m.item.map(adj))
m["g_p"] = m.gold.isin(["P", "M"]); m["g_c"] = m.gold.isin(["C", "M"]); m["g_any"] = m.g_p | m.g_c
f = pd.read_pickle(priv + "/flagged.pkl")
m = m.join(f[["praise", "complaint", "praise_any", "old_score", "rating"]], on="idx")
N = pd.read_csv(priv + "/coding_test/strata_sizes.csv", index_col=0).iloc[:, 0].to_dict()
m["w"] = m.src.map(lambda k: N[k] / (m.src == k).sum())
rows = []
def est(flag, gold, lab):
    tp = (m.w * (m[flag] & m[gold])).sum(); fp = (m.w * (m[flag] & ~m[gold])).sum(); fn = (m.w * (~m[flag] & m[gold])).sum()
    tn = (m.w * (~m[flag] & ~m[gold])).sum()
    rows.append(dict(measure=lab, precision=tp / (tp + fp), recall=tp / (tp + fn), population_rate_true=(tp + fn) / (tp + fp + fn + tn),
                     population_rate_flagged=(tp + fp) / (tp + fp + fn + tn), coded_flagged=int(m[flag].sum()),
                     coded_flagged_true=int((m[flag] & m[gold]).sum()), coded_missed=int((~m[flag] & m[gold]).sum())))
est("praise", "g_p", "Praise flag")
est("complaint", "g_c", "Complaint flag")
m["any_flag"] = m.praise | m.complaint
est("any_flag", "g_any", "Any authenticity flag")
r = pd.DataFrame(rows)
ag = (m.code1 == m.code2).mean(); p1 = m.code1.value_counts(normalize=True); p2 = m.code2.value_counts(normalize=True); pe = (p1 * p2).fillna(0).sum()
r["coder_agreement"] = ag; r["coder_kappa"] = (ag - pe) / (1 - pe); r["coded_reviews"] = len(m)
r.to_csv(outdir + "/V1_validation_test_sample.csv", index=False); print(r.round(3).T)
# mean rating by gold code (descriptive, test sample, unweighted)
print(m.groupby("gold").rating.agg(["mean", "count"]))
print(m.groupby("src").apply(lambda x: pd.Series({"n": len(x), "true_praise": x.g_p.sum(), "true_complaint": x.g_c.sum()})))
