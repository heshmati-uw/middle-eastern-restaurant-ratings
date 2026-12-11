"""Private inputs for the raw-file items. Writes only outside the repo.

Usage: python3 -I code/raw/build_private_tables.py DEC08_WORK META_DIR REVIEW_DIR OUT_DIR
  DEC08_WORK  scratch copy of ../updated_analysis_2026-12-08 after build_private_inputs.py and both
              review scans (work/evidence, work/windows) have run, as in that folder's README
  META_DIR    the 52 meta-*.json.gz archives
  REVIEW_DIR  the review archives filtered to the 7,854 candidate IDs (whole JSON lines, all years)
  OUT_DIR     private output folder (restaurant table, review table, cohort IDs)
Groups use the December 8 options (--symmetric-any-year --exclude-zaalouk, strict Other MED).
"""
import gzip
import json
import sys
from pathlib import Path

import pandas as pd

work, meta_dir, review_dir, out = (Path(a).resolve() for a in sys.argv[1:5])
out.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(work / "code"))
import os
os.chdir(work / "code")
from prepare_three_group_figures_2026_12_04 import classify, common_event_cohort, county_crosswalk, read_checkpoints  # noqa
from scan_three_group_reviews_2026_12_04 import TARGETS  # noqa

_, _, first, first_text = read_checkpoints(work / "work/evidence")
ratings, _, _, _ = read_checkpoints(work / "work/windows")
valid, earliest = classify(first, first_text, strict_other=True, me_requires_pre_ban=False,
                           wpme_requires_pre_ban=False, exclude_zaalouk=True)
census = pd.read_csv(work / "code/positioning_restart/metadata_food_businesses.csv", low_memory=False)
ids = sorted(set(TARGETS.read_text(encoding="ascii").split()))
census.set_index("gmap_id").primary_category.to_pickle(out / "food_primary_category.pkl")  # used by reviewer_runs.py (D2 breadth)
rest = census.set_index("gmap_id").loc[ids, ["name", "primary_category", "all_categories", "latitude", "longitude"]]
rest["med_first"] = rest.primary_category.str.casefold().eq("mediterranean restaurant")
rest["group"] = valid.group.reindex(rest.index)
rest["county"] = county_crosswalk().reindex(rest.index)
for dish in earliest.columns:
    rest["first_" + dish.replace(" ", "_").replace("-", "_")] = earliest[dish]
rest["first_text_time"] = pd.DataFrame(first_text, columns=["gmap_id", "t"]).groupby("gmap_id").t.min().reindex(rest.index)

# Undated snapshot attributes from the first metadata record per ID
want, attrs = set(ids), {}
for p in sorted(meta_dir.glob("meta-*.json.gz")):
    for line in gzip.open(p, "rt", encoding="utf-8"):
        if '"gmap_id"' not in line:
            continue
        r = json.loads(line)
        g = r.get("gmap_id")
        if g in want and g not in attrs:
            misc = r.get("MISC") or {}
            offer = [x.casefold() for x in (misc.get("Offerings") or [])]
            attrs[g] = dict(state=r.get("state"), avg_rating=r.get("avg_rating"), num_of_reviews=r.get("num_of_reviews"),
                            price=r.get("price"),
                            alcohol=any(x in offer for x in ("alcohol", "beer", "wine", "cocktails", "hard liquor")),
                            halal=("halal food" in offer) or any("halal" in c.casefold() for c in (r.get("category") or [])),
                            has_offerings=bool(offer))
rest = rest.join(pd.DataFrame.from_dict(attrs, orient="index"))
rest.index.name = "gmap_id"

# Review table, all years. Text kept for reviews dated Jul 2015 to Jun 2018.
T0, T1 = 1435708800000, 1530403200000
rows = []
for p in sorted(review_dir.glob("review-*.json.gz")):
    for line in gzip.open(p, "rt", encoding="utf-8"):
        r = json.loads(line)
        t, s = r.get("time"), r.get("rating")
        if r.get("gmap_id") not in want or not isinstance(t, (int, float)) or t <= 0 or s not in (1, 2, 3, 4, 5):
            continue
        txt = r.get("text") if isinstance(r.get("text"), str) and r.get("text").strip() else None
        resp = r.get("resp")
        rows.append((r["gmap_id"], r.get("user_id"), int(t), s, txt if T0 <= t < T1 else None, txt is not None,
                     bool(resp) and isinstance(resp, dict) and bool(resp.get("text")), bool(r.get("pics"))))
rev = pd.DataFrame(rows, columns=["gmap_id", "user_id", "time", "rating", "text", "has_text", "has_resp", "has_pics"])
rev = rev.drop_duplicates(["gmap_id", "user_id", "time", "rating"])
rev.to_pickle(out / "reviews.pkl")
rest.to_pickle(out / "restaurants.pkl")

star = pd.DataFrame(sorted(ratings), columns=["gmap_id", "time", "rating"])
star = star[star.gmap_id.isin(rest.index[rest.group.notna() & rest.county.notna()])]
cohort = rest.loc[common_event_cohort(star), ["group", "county"]]
cohort.reset_index().to_csv(out.parent / "dec8_cohort_ids.csv", index=False)
print("restaurants", len(rest), "grouped", rest.group.notna().sum(), "reviews", len(rev))
print("cohort", cohort.group.value_counts().to_dict(), "counties", cohort.county.nunique())
