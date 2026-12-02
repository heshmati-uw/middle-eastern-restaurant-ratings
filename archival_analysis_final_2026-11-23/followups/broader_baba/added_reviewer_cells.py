"""Rebuild leave-one-review-out outcomes for the additional WPME restaurants.

Run with the project data root as argument. Both raw passes use the archived
reviewer extraction functions. Intermediate identifiers stay in ignored built/.
"""
import importlib
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
sys.path.insert(0, str(BASE))
from common import BUILT, FROZEN

CACHE = BUILT / "broader_baba"
SCAN = importlib.import_module("18_scan_reviewer_leniency")


def first_pass_worker():
    SCAN.FROZEN = CACHE
    SCAN.DEST = CACHE / "users"


def main():
    data = Path(sys.argv[1])
    files = sorted((data / "analysis/2025-08-18-rohan/inputs").glob("review-*.json.gz"),
                   key=lambda p: -p.stat().st_size)
    assert len(files) == 52
    (CACHE / "users").mkdir(parents=True, exist_ok=True)
    s = pd.read_csv(FROZEN / "restaurants.csv").merge(
        pd.read_csv(BUILT / "eggplant_mentions.csv", usecols=["gmap_id", "baba_check"]),
        how="left", validate="one_to_one", on="gmap_id")
    new = s[s.med_first & ~s.wpme & s.baba_check.gt(0)].copy()
    assert len(new) == 263
    new.assign(wpme=True).to_csv(CACHE / "restaurants.csv", index=False)
    with Pool(12, initializer=first_pass_worker) as pool:
        kept = sum(pool.imap_unordered(SCAN.pass1, files))
    print("Extracted", kept, "reviews in the timeline date range", flush=True)
    reviews = pd.concat([pd.read_csv(f, dtype={"user_id": str}) for f in
                         (CACHE / "users").glob("*.gz")], ignore_index=True).drop_duplicates()
    day = pd.to_datetime(reviews.time_ms, unit="ms").dt.floor("D")
    e = (day - pd.Timestamp("2016-11-08")).dt.days // 42
    b = (day - pd.Timestamp("2017-01-27")).dt.days // 42
    reviews["bin"] = np.select([e.between(-5, -1), e.eq(0), b.eq(0)], [e, 100, 200], -999)
    reviews = reviews[reviews.bin.ne(-999)].copy()
    known = pd.read_csv(data / "analysis/final_2026_11_23/built/reviewer_star_counts.csv",
                        dtype={"user_id": str}).set_index("user_id")
    users = set(reviews.user_id.dropna()) - set(known.index)
    totals = {}
    print("Counting full histories for", len(users), "additional reviewers", flush=True)
    with Pool(12, initializer=SCAN.init, initargs=({u.encode() for u in users},)) as pool:
        for part in pool.imap_unordered(SCAN.pass2, files):
            for uid, counts in part.items():
                key = uid.decode()
                if key in totals:
                    totals[key] = [a+b for a, b in zip(totals[key], counts)]
                else:
                    totals[key] = counts
    hist = pd.DataFrame.from_dict(totals, orient="index", columns=known.columns)
    hist = pd.concat([known.loc[known.index.intersection(reviews.user_id)], hist])
    reviews = reviews.join(hist, on="user_id", validate="many_to_one")
    count = reviews[known.columns].sum(axis=1) - 1
    total = sum(k * reviews[f"u{k}"] for k in range(1, 6))
    reviews["rel_mean"] = reviews.rating - (total - reviews.rating) / count.where(count.gt(0))
    cells = reviews.dropna(subset=["rel_mean"]).groupby(["gmap_id","bin"]).agg(
        rel_mean=("rel_mean","mean"), n=("rel_mean","size")).reset_index()
    cells.to_csv(CACHE / "added_leniency_cells.csv.gz", index=False)
    print("Ready:", len(cells), "additional reviewer-adjusted cells", flush=True)


if __name__ == "__main__":
    main()
