"""A2 input. American-first restaurant pairs in the December 8 windows, built from the
November 23 review extract (gmap_id, time_ms, rating for every review of the Nov 23 sample).

Run: python3 -I code/build_american_pairs.py PATH_TO_reviews_exact_FOLDER
The extract stays outside the repo. The output has no restaurant IDs (county and outcomes only),
the same form as ../updated_analysis_2026-12-08/model_inputs/ratings_pairs.csv.
Windows and coverage rule copy the December 8 code: pre = Jul 9 - Nov 7 2016, post = Nov 8 2016 -
Mar 9 2017 (122 days each, UTC), and at least one rating in Oct 11 - Nov 7, Nov 8 - Jan 26 and
Jan 27 - Mar 9. Ratings are de-duplicated on (restaurant, timestamp, stars), as in December 8.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import NOV23, OUT  # noqa

DAY = 86_400_000
def utc(s):
    return int(pd.Timestamp(s, tz="UTC").value // 10**6)
ELECTION, BAN = utc("2016-11-08"), utc("2017-01-27")
START, STOP = ELECTION - 122 * DAY, ELECTION + 122 * DAY

src = Path(sys.argv[1])
r = pd.read_csv(NOV23 / "frozen/restaurants.csv", dtype={"county_fips": str},
                usecols=["gmap_id", "american", "county_fips"])
amer = r[(r.american == 1) & r.county_fips.notna()].set_index("gmap_id").county_fips

parts = []
for f in sorted(src.glob("*.csv.gz")):
    d = pd.read_csv(f, dtype={"gmap_id": str, "time_ms": np.int64, "rating": np.int8})
    d = d[d.time_ms.between(START, STOP - 1) & d.gmap_id.isin(amer.index)]
    parts.append(d)
rev = pd.concat(parts, ignore_index=True).drop_duplicates(["gmap_id", "time_ms", "rating"])
print(f"{len(parts)} files, {len(rev):,} American ratings in the two windows")

# coverage rule
c = rev[rev.time_ms.ge(ELECTION - 28 * DAY) & rev.time_ms.lt(BAN + 42 * DAY)]
period = np.where(c.time_ms >= BAN, 2, np.where(c.time_ms >= ELECTION, 1, 0))
seen = pd.Series(period, index=c.index).groupby(c.gmap_id).nunique()
keep = seen.index[seen.eq(3)]
rev = rev[rev.gmap_id.isin(keep)]
rev["period"] = np.where(rev.time_ms >= ELECTION, "post", "pre")
s = rev.groupby(["gmap_id", "period"]).rating.agg(["mean", "size"]).unstack("period")
s.columns = [f"{'reviews' if a == 'size' else 'mean'}_{b}" for a, b in s.columns]
s = s.dropna()
s["group"] = "AMER"
s["county"] = amer.reindex(s.index).astype(int).values
out = s.reset_index(drop=True)[["group", "county", "mean_post", "mean_pre", "reviews_post", "reviews_pre"]]
out.to_csv(OUT / "A2_american_pairs.csv", index=False)
print(f"American restaurants meeting coverage: {len(out):,} in {out.county.nunique()} counties; "
      f"listed American-first with county: {len(amer):,}")
