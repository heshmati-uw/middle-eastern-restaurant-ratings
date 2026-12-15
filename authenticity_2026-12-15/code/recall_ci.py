"""Recall range from Wilson 95% intervals on the share of judgments among unflagged reviews without 'authentic'."""
import sys, math
import pandas as pd, numpy as np
priv, res = sys.argv[1], sys.argv[2]
m = pd.read_csv(priv + "/coding_test/merged.csv")
adj = {104: "P", 123: "P", 284: "C", 309: "M", 496: "N"}
m["gold"] = np.where(m.code1 == m.code2, m.code1, m.item.map(adj))
f = pd.read_pickle(priv + "/flagged.pkl"); m = m.join(f[["praise", "complaint"]], on="idx")
N = pd.read_csv(priv + "/coding_test/strata_sizes.csv", index_col=0).iloc[:, 0].to_dict()
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d
rows = []
for flag, codes in (("praise", ["P", "M"]), ("complaint", ["C", "M"])):
    g = m.gold.isin(codes)
    def found(s, cond):
        x = m[m.src == s]; return N[s] * (cond(x) & g[x.index]).mean()
    tp = sum(found(s, lambda x: x[flag]) for s in N)
    fn_other = sum(found(s, lambda x: ~x[flag]) for s in N if s != "none")
    x = m[m.src == "none"]; k = int((~x[flag] & g[x.index]).sum()); n = len(x)
    lo, hi = wilson(k, n)
    rows.append(dict(flag=flag, est_true_flagged=tp, missed_in_none_sample=k, none_sample=n,
                     recall_point=tp / (tp + fn_other + N["none"] * k / n),
                     recall_low=tp / (tp + fn_other + N["none"] * hi), recall_high=tp / (tp + fn_other + N["none"] * lo)))
r = pd.DataFrame(rows); r.to_csv(res + "/V2_recall_range.csv", index=False); print(r.round(3))
