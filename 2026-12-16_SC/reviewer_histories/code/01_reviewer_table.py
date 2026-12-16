"""Step 1. Build a private review-level table with the salted reviewer hash (no text) from the filtered review files.
Usage: python3 -I 01_reviewer_table.py REVIEW_TEXT_DIR PRIVATE_DIR [workers]
Writes PRIVATE_DIR/reviews_uh.pkl with uh, gmap_id, time_ms, rating, src_state. Covers the ~44k sample restaurants only,
so a reviewer's history here is their reviews at sample restaurants (MED, ME, American and the other sample cuisines)."""
import sys, gzip, json, os, glob
from multiprocessing import Pool
import pandas as pd

def read(path):
    st = os.path.basename(path)[len("review-"):-len(".json.gz")]
    rows = []
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("uh") is None or r.get("time") is None:
                continue
            rows.append((r["uh"], r["gmap_id"], int(r["time"]), r.get("rating")))
    d = pd.DataFrame(rows, columns=["uh", "gmap_id", "time_ms", "rating"]); d["src_state"] = st
    return d

if __name__ == "__main__":
    src, priv = sys.argv[1], sys.argv[2]; w = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    files = sorted(glob.glob(os.path.join(src, "review-*.json.gz")), key=os.path.getsize, reverse=True)
    with Pool(w) as p:
        d = pd.concat(p.map(read, files), ignore_index=True)
    d = d.drop_duplicates(["gmap_id", "uh", "time_ms", "rating"])
    d.to_pickle(os.path.join(priv, "reviews_uh.pkl"))
    print("reviews", len(d), "reviewers", d.uh.nunique(), "restaurants", d.gmap_id.nunique())
