import sys
sys.path.insert(0, sys.argv[2])
import pandas as pd, numpy as np
from measure import clean
d = pd.read_pickle(sys.argv[1]); out = sys.argv[3]
used = set(pd.read_csv(sys.argv[4]).idx)
d = d[~d.index.isin(used)]
st = np.select([d.praise, d.complaint, d.any_auth], ["praise", "complaint", "auth_other"], "none")
d = d.assign(stratum=st)
n = {"praise": 120, "complaint": 80, "auth_other": 80, "none": 220}
pd.Series(d.stratum.value_counts()).rename("N").to_csv(out + "/strata_sizes.csv")
rows = []
for k, m in n.items():
    for i, r in d[d.stratum == k].sample(m, random_state=11).iterrows():
        rows.append(dict(src=k, idx=int(i), text=clean(r.text)[:800]))
rng = np.random.default_rng(99); rng.shuffle(rows)
for j, r in enumerate(rows, 1): r["item"] = j
pd.DataFrame([{k: v for k, v in r.items() if k != "text"} for r in rows]).to_csv(out + "/key.csv", index=False)
with open(out + "/items.txt", "w") as f:
    for r in rows: f.write(f"### {r['item']}\n{r['text']}\n\n")
print(d.stratum.value_counts().to_dict())
