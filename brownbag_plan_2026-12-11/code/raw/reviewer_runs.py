"""D1, D2 and the distance part of D5, from the sample reviewers' full Google review histories.

Usage: python3 -I code/raw/reviewer_runs.py PRIVATE_DIR HISTORY_DIR
HISTORY_DIR holds per-state gzipped JSON lines with gmap_id, user_id, time and rating for every review
by the 83,267 reviewers who rated a sample restaurant in the two windows (all years, all businesses).
PRIVATE_DIR holds restaurants.pkl, reviews.pkl, business_county.pkl and the census of food businesses.
Writes aggregate CSVs to results/raw/. No reviewer IDs or business IDs are written.
"""
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import OUT, ols_cluster, table, vote_shares  # noqa

PRIV, HIST = Path(sys.argv[1]), Path(sys.argv[2])
RES = OUT / "raw"
DAY = 86_400_000
def utc(s):
    return int(pd.Timestamp(s, tz="UTC").value // 10**6)
ELECTION = utc("2016-11-08")
HALF = 122 * DAY
START = ELECTION - HALF

rest = pd.read_pickle(PRIV / "restaurants.pkl")
cohort = pd.read_csv(PRIV.parent / "dec8_cohort_ids.csv").set_index("gmap_id")
bc = pd.read_pickle(PRIV / "business_county.pkl").set_index("gmap_id").county
cats = pd.read_pickle(PRIV / "food_primary_category.pkl")
users = set(Path(PRIV.parent / "dec8_reviewer_ids.txt").read_text().split())

rows = []
for p in sorted(HIST.glob("*.json.gz")):
    for line in gzip.open(p, "rt", encoding="utf-8"):
        r = json.loads(line)
        u, t = r.get("user_id"), r.get("time")
        if u in users and isinstance(t, (int, float)) and t > 0:
            rows.append((r.get("gmap_id"), u, int(t), r.get("rating")))
h = pd.DataFrame(rows, columns=["gmap_id", "user_id", "time", "rating"]).drop_duplicates(["gmap_id", "user_id", "time"])
h["county"] = h.gmap_id.map(bc)
print(f"{len(h):,} history reviews by {h.user_id.nunique():,} reviewers", flush=True)

# Focal reviews: ME and WPME cohort, two windows (Dec 8 rating de-duplication keeps reviewer here)
rev = pd.read_pickle(PRIV / "reviews.pkl")
two = cohort[cohort.group.isin(["ME", "WPME"])]
f = rev[rev.gmap_id.isin(two.index) & rev.time.between(START, ELECTION + HALF - 1) & rev.user_id.notna()].copy()
f = f.join(two, on="gmap_id")
f["county_r"] = f.county.astype(int)
share = vote_shares()
f["vote10"] = (f.county_r.map(share) - 0.4) * 10
f = f[f.vote10.notna()]
f["post"] = (f.time >= ELECTION).astype(float)
f["wpme"] = (f.group == "WPME").astype(float)
f["jt"] = pd.factorize(f.gmap_id + f.post.astype(str))[0]

# Home county: mode of the reviewer's other located reviews (all years), at least three, unique mode
loc = h.dropna(subset=["county"])
cnt = loc.groupby(["user_id", "county"]).size().rename("n").reset_index()
own = loc.groupby(["user_id", "gmap_id", "county"]).size().rename("own").reset_index()
def home_for(focal):
    k = focal[["user_id", "gmap_id"]].drop_duplicates().merge(own, on=["user_id", "gmap_id"], how="left")
    c = focal[["user_id", "gmap_id"]].drop_duplicates().merge(cnt, on="user_id")
    c = c.merge(k[["user_id", "gmap_id", "county", "own"]], on=["user_id", "gmap_id", "county"], how="left")
    c["n"] = c.n - c.own.fillna(0)
    c = c[c.n > 0]
    tot = c.groupby(["user_id", "gmap_id"]).n.sum()
    top = c.sort_values("n", ascending=False).groupby(["user_id", "gmap_id"])
    first, second = top.n.nth(0), top.n.nth(1)
    best = c.loc[c.sort_values("n", ascending=False).groupby(["user_id", "gmap_id"]).head(1).index].set_index(["user_id", "gmap_id"])
    out = pd.DataFrame({"other_located": tot})
    out["home"] = best.county.reindex(out.index)
    out["n_home"] = best.n.reindex(out.index)
    sec = c.sort_values("n", ascending=False).groupby(["user_id", "gmap_id"]).n.apply(lambda s: s.iloc[1] if len(s) > 1 else 0)
    out["tie"] = sec.reindex(out.index).fillna(0).eq(out.n_home)
    out.loc[(out.other_located < 3) | out.tie, "home"] = np.nan
    return out
hm = home_for(f)
f = f.join(hm[["home", "other_located"]], on=["user_id", "gmap_id"])
f["local"] = (f.home == f.county_r).astype(float)
f["same_county_other"] = f.other_located.notna()

def d1_fit(d, L, label, tag="L"):
    T = d.vote10
    X = np.column_stack([d[L], d[L] * d.wpme, d[L] * T, d[L] * d.wpme * T,
                         d[L] * d.post, d[L] * d.post * d.wpme, d[L] * d.post * T, d[L] * d.post * d.wpme * T])
    names = [n.replace("L", tag) for n in ["L", "L x WPME", "L x Trump10", "L x WPME x Trump10",
             "L x Post", "L x Post x WPME", "L x Post x Trump10", "L x Post x WPME x Trump10"]]
    t = table(ols_cluster(d.rating, X, d.county_r, names, fe=d.jt))
    t.insert(0, "model", label)
    t["reviews"] = len(d)
    return t

d1 = f[f.home.notna()]
out = [d1_fit(d1, "local", "D1 local reviewer (home county = restaurant county), restaurant x period FE")]
save_counts = d1.groupby(["group", "post"]).local.agg(["size", "mean"]).reset_index().rename(columns={"size": "reviews", "mean": "share_local"})
f["unknown_home"] = f.home.isna().astype(float)
out.append(d1_fit(f, "unknown_home", "D1 reviewer with no known home county (fewer than three other located reviews, or a tie), restaurant x period FE", tag="U"))
tot = h.groupby("user_id").size()
f["total_reviews"] = f.user_id.map(tot)
f.groupby(["unknown_home", "post"]).agg(reviews=("rating", "size"), median_total_reviews=("total_reviews", "median"),
    share_one_review_total=("total_reviews", lambda s: (s <= 1).mean()), share_first_time=("first_time" if "first_time" in f else "rating", "size"),
    mean_rating=("rating", "mean"), share_one_star=("rating", lambda s: (s == 1).mean())).reset_index().drop(columns="share_first_time").to_csv(RES / "D1_unknown_home_profile.csv", index=False)
TERMS = ["Intercept", "WPME at 40%", "Trump10 (ME slope)", "WPME x Trump10", "Change in log review count"]
def rest_fit(d, label):
    m = d.groupby(["gmap_id", "post"]).rating.mean().unstack()
    k = d.groupby(["gmap_id", "post"]).size().unstack()
    r = pd.DataFrame({"change": m[1.0] - m[0.0], "dlog_n": np.log(k[1.0]) - np.log(k[0.0])}).dropna()
    r = r.join(d.groupby("gmap_id")[["wpme", "vote10", "county_r"]].first())
    X = np.column_stack([np.ones(len(r)), r.wpme, r.vote10, r.wpme * r.vote10, r.dlog_n])
    t = table(ols_cluster(r.change, X, r.county_r, TERMS))
    t.insert(0, "model", label)
    return t
for v, lab in ((1.0, "local reviewers only"), (0.0, "nonlocal reviewers only")):
    out.append(rest_fit(d1[d1.local == v], f"D1 restaurant-level December 8 model, {lab} (at least one rating in each window)"))
out.append(rest_fit(d1, "D1 restaurant-level December 8 model, reviewers with a known home county (at least one rating in each window)"))
out.append(rest_fit(f[f.home.isna()], "D1 restaurant-level December 8 model, reviewers with no known home county (at least one rating in each window)"))
out.append(rest_fit(f, "D1 restaurant-level December 8 model, all reviewers with a user ID (at least one rating in each window)"))
pd.concat(out).to_csv(RES / "D1_local_reviewers.csv", index=False)
save_counts.to_csv(RES / "D1_counts.csv", index=False)

# D2. Pre-period reviewer histories
pre = h[h.time < START]
cand = set(rest.index)
pre_cat = pre.gmap_id.map(cats)
hist = pd.DataFrame({"pre_reviews": pre.groupby("user_id").size(),
                     "share_mena_med": pre.assign(m=pre.gmap_id.isin(cand)).groupby("user_id").m.mean(),
                     "breadth": pre.assign(c=pre_cat).dropna(subset=["c"]).groupby("user_id").c.nunique()})
f = f.join(hist, on="user_id")
f["first_time"] = f.pre_reviews.isna().astype(float)
out = []
d2 = f[f.pre_reviews.notna()].copy()
d2["breadth"] = d2.breadth.fillna(0)
pd.DataFrame({c: [d2[c].mean(), d2[c].std(), d2[c].median()] for c in ("share_mena_med", "breadth", "pre_reviews")},
             index=["mean", "sd", "median"]).to_csv(RES / "D2_moderator_summary.csv")
for col, lab in (("share_mena_med", "Pre-period share of reviews at candidate ME or Mediterranean listings"),
                 ("breadth", "Pre-period number of distinct restaurant categories reviewed")):
    d2["m"] = d2[col] - d2[col].mean()
    out.append(d1_fit(d2, "m", f"D2 {lab} (centered), restaurant x period FE", tag="M"))
out.append(d1_fit(f, "first_time", "D2 first-time reviewer (no Google review before the windows), restaurant x period FE", tag="F"))
pd.concat(out).to_csv(RES / "D2_reviewer_histories.csv", index=False)

# D2 composition: change in share of first-time reviewers, restaurant level, December 8 terms
c = f.groupby(["gmap_id", "post"]).first_time.mean().unstack().dropna().rename(columns={0.0: "pre", 1.0: "post"})
c = c.join(f.groupby("gmap_id")[["wpme", "vote10", "county_r"]].first())
n = f.groupby(["gmap_id", "post"]).size().unstack()
c["dlog_n"] = np.log(n[1.0]) - np.log(n[0.0])
c["d"] = c.post - c.pre
X = np.column_stack([np.ones(len(c)), c.wpme, c.vote10, c.wpme * c.vote10, c.dlog_n])
t = table(ols_cluster(c.d, X, c.county_r, ["Intercept", "WPME at 40%", "Trump10 (ME slope)", "WPME x Trump10", "Change in log review count"]))
t.insert(0, "model", "D2 composition, change in share of first-time reviewers")
t.to_csv(RES / "D2_composition.csv", index=False)
f.assign(red=np.where(f.vote10 > 1, "Trump > 50%", "Trump <= 50%"), local=np.where(f.home.notna(), f.local, np.nan)).groupby(["group", "red", "post"]).agg(
    reviews=("rating", "size"), share_first_time=("first_time", "mean"), share_local_of_known=("local", "mean"),
    share_home_known=("home", lambda s: s.notna().mean())).reset_index().to_csv(RES / "D2_descriptives.csv", index=False)

# D5 distance part. One-star reviews from nonlocal reviewers or reviewers with no other review in the county
f["no_other_local"] = ~f.set_index(["user_id", "county_r"]).index.isin(
    pd.MultiIndex.from_frame(loc.assign(county=loc.county.astype(int))[["user_id", "county"]])) | f.other_located.isna()
f["nonlocal_known"] = np.where(f.home.notna(), 1 - f.local, np.nan)
one = f[f.rating == 1].assign(red=lambda x: np.where(x.vote10 > 1, "Trump > 50%", "Trump <= 50%"))
one.groupby(["group", "red", "post"]).agg(one_star=("rating", "size"), share_nonlocal_of_known=("nonlocal_known", "mean"),
                                         share_home_known=("home", lambda s: s.notna().mean())).reset_index().to_csv(
    RES / "D5_one_star_distance.csv", index=False)
print("D1 D2 D5 done")
