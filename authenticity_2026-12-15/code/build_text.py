import gzip, json, sys, glob
from pathlib import Path
import pandas as pd
raw, cohort_csv, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
co = pd.read_csv(cohort_csv, dtype=str)
want = set(co.gmap_id)
rows = []
for p in sorted(glob.glob(raw + "/review-*.json.gz")):
    for line in gzip.open(p, "rt", encoding="utf-8"):
        r = json.loads(line)
        g = r.get("gmap_id")
        if g in want:
            rows.append((g, r.get("user_id"), r.get("time"), r.get("rating"), r.get("text"), r.get("resp") is not None))
d = pd.DataFrame(rows, columns=["gmap_id", "user_id", "time", "rating", "text", "has_resp"])
n0 = len(d)
d = d.drop_duplicates(["gmap_id", "user_id", "time"])
d = d.merge(co, on="gmap_id")
d.to_pickle(out / "cohort_reviews_alltext.pkl")
print(n0, len(d), d.text.notna().sum(), d.groupby("group").gmap_id.nunique().to_dict())
