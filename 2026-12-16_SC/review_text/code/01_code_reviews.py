"""Step 1. Code every review of the broad sample for the dictionary topics (2015-2018 reviews only).

Usage: python -I 01_code_reviews.py REVIEW_TEXT_DIR PRIVATE_DIR [workers]
Reads:  REVIEW_TEXT_DIR/review-<State>.json.gz  (gmap_id, time, rating, text, has_resp, uh = salted reviewer hash; kept outside the repo)
        ../../../archival_analysis_final_2026-11-23/built/sample_restaurants.csv and frozen/restaurants.csv (county, Trump share)
Writes: PRIVATE_DIR/coded.pkl  one row per review: gmap_id, time_ms, rating, has_text, n_words (English words), topic flags (no text, no reviewer id)
Duplicates (same restaurant, reviewer hash, timestamp, rating) are kept once and ratings outside 1-5 dropped, as in 03_extract_reviews.py.
Broad sample: first category Mediterranean (med_first, includes WPME), Middle Eastern or a national label (me_national), American.
"""
import sys, gzip, json, glob, pathlib
from multiprocessing import Pool
import pandas as pd
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
import dictionary as D

T0, T1 = pd.Timestamp("2015-01-01").value // 10**6, pd.Timestamp("2019-01-01").value // 10**6
S = pd.read_csv(REPO / "archival_analysis_final_2026-11-23/built/sample_restaurants.csv")
KEEP = set(S[S.med_first | S.me_national | S.american].gmap_id)
COLS = ["me_dish", "med_dish", "no_dish", "owner_staff", "identity", "religion", "alcohol", "authenticity", "politics", "discrimination", "service", "price", "ambiance"]


def work(path):
    measure = D.load_auth(REPO)
    seen, rows = set(), []
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            g, t, st = r["gmap_id"], r.get("time"), r.get("rating")
            if g not in KEEP or not isinstance(t, (int, float)) or st not in (1, 2, 3, 4, 5) or not (T0 <= t < T1):
                continue
            k = (g, r.get("uh"), int(t), st)
            if k in seen:
                continue
            seen.add(k)
            c = D.code_text(r.get("text"), measure)
            ct = D.clean(r.get("text")) if c is not None else None
            row = [g, int(t), st, c is not None, len(ct.split()) if ct else 0] + ([c[x] for x in COLS] if c else [0] * len(COLS))
            rows.append(row)
    return pd.DataFrame(rows, columns=["gmap_id", "time_ms", "rating", "has_text", "n_words"] + COLS)


if __name__ == "__main__":
    src, priv = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    priv.mkdir(parents=True, exist_ok=True)
    files = sorted(src.glob("review-*.json.gz"), key=lambda p: -p.stat().st_size)
    with Pool(workers) as pool:
        d = pd.concat(pool.map(work, files, chunksize=1), ignore_index=True)
    for c in COLS:
        d[c] = d[c].astype("int8")
    d.to_pickle(priv / "coded.pkl")
    print("files %d; reviews 2015-2018 %d; with text %d" % (len(files), len(d), d.has_text.sum()))
