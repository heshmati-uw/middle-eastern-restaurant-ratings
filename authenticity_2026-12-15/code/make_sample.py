import sys, json
sys.path.insert(0, sys.argv[2])
import pandas as pd, numpy as np
from measure import clean
d = pd.read_pickle(sys.argv[1]); out = sys.argv[3]
rng = np.random.default_rng(20261215)
old = d[d.old_score.notna()]
flag = d.praise | d.complaint
S = [("old", old.sample(80, random_state=1)),
     ("praise", d[d.praise & ~d.complaint].sample(120, random_state=2)),
     ("complaint", d[d.complaint].sample(100, random_state=3)),
     ("none", d[~flag].sample(300, random_state=4))]
rows = []
for name, s in S:
    for i, r in s.iterrows():
        rows.append(dict(src=name, idx=int(i), text=clean(r.text)[:800]))
rng.shuffle(rows)
for k, r in enumerate(rows, 1):
    r["item"] = k
key = pd.DataFrame([{k: v for k, v in r.items() if k != "text"} for r in rows])
key.to_csv(out + "/key.csv", index=False)
with open(out + "/items.txt", "w") as f:
    for r in rows:
        f.write(f"### {r['item']}\n{r['text']}\n\n")
print(len(rows), key.src.value_counts().to_dict())
