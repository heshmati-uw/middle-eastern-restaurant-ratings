"""Authenticity language and performance, ME / WPME / Other MED (December 8 cohort, 2,979 restaurants).

Usage: python3 -I runs.py PRIVATE_DIR RESULTS_DIR COMMON_DIR RESTAURANTS_PKL
PRIVATE_DIR holds flagged.pkl (text reviews with flags) and cohort_reviews_alltext.pkl (all reviews).
Writes aggregate CSVs only (no text, IDs or names).
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
priv, res = Path(sys.argv[1]), Path(sys.argv[2]); res.mkdir(exist_ok=True, parents=True)
sys.path.insert(0, sys.argv[3])
from common import ols_cluster, table, contrast, vote_shares, t_p  # noqa

def utc(s):
    return int(pd.Timestamp(s, tz="UTC").value // 10**6)
DAY = 86_400_000
ELECTION, BAN = utc("2016-11-08"), utc("2017-01-27"); HALF = 122 * DAY
GROUPS = ["ME", "WPME", "MED"]

allr = pd.read_pickle(priv / "cohort_reviews_alltext.pkl")
allr["grp"] = allr.group.replace({"Other MED": "MED"})
tx = pd.read_pickle(priv / "flagged.pkl")
tx["grp"] = tx.group.replace({"Other MED": "MED"})
rest = pd.read_pickle(sys.argv[4])
share = vote_shares()
for d in (allr, tx):
    d["county_int"] = pd.to_numeric(d.county, errors="coerce")
    d["vote10"] = (d.county_int.map(share) - 0.4) * 10
    d["year"] = pd.to_datetime(d.time, unit="ms", utc=True).dt.year
tx["len"] = np.log(tx.text.str.len())
tx["praise"] = tx.praise.astype(float); tx["complaint"] = tx.complaint.astype(float)
out = {}
def save(name, df):
    df.to_csv(res / f"{name}.csv", index=False); out[name] = df

# ---------- R1. How common is authenticity language, by group ----------
rows = []
for per, lo, hi in (("All years", 0, 9999), ("Before 2016", 0, 2015), ("2016 to 2017", 2016, 2017), ("2018 to 2021", 2018, 2099)):
    s = tx[tx.year.between(lo, hi)]
    g = s.groupby("grp").agg(text_reviews=("praise", "size"), restaurants=("gmap_id", "nunique"), praise_share=("praise", "mean"),
                             complaint_share=("complaint", "mean"), any_authentic_word=("any_auth", "mean"))
    g["complaints_per_100_judgments"] = 100 * g.complaint_share / (g.praise_share + g.complaint_share)
    rows.append(g.reset_index().assign(period=per))
save("R1_shares_by_group", pd.concat(rows, ignore_index=True))
# within-county group differences (county fixed effects), review level, all years
s = tx[tx.county_int.notna()].copy()
rows = []
for y in ("praise", "complaint"):
    X = np.column_stack([(s.grp == "WPME").astype(float), (s.grp == "MED").astype(float)])
    f = ols_cluster(s[y] * 100, X, s.county_int, ["WPME minus ME", "Other MED minus ME"], fe=s.county_int)
    t = table(f); t["outcome"] = f"{y} (percent of text reviews), county fixed effects"
    c = contrast(f, {"WPME minus ME": 1, "Other MED minus ME": -1}, "WPME minus Other MED"); rows += [t, pd.DataFrame([c]).assign(outcome=t.outcome.iloc[0])]
save("R1_group_differences_within_county", pd.concat(rows, ignore_index=True))

# ---------- R2. Review level: rating on praise and complaint, restaurant fixed effects ----------
s = tx[tx.county_int.notna()].copy()
yrs = sorted(s.year.unique())[1:]
def ydum(d):
    return np.column_stack([(d.year == y).astype(float) for y in yrs])
rows = []
for spec, extra in (("No controls", False), ("Year effects and log length", True)):
    for grp in GROUPS:
        d = s[s.grp == grp]
        cols = [d.praise, d.complaint]; names = ["Praise", "Complaint"]
        if extra:
            cols += [d.len]; names += ["Log review length"]
            X = np.column_stack(cols + [ydum(d)]); names += [f"y{y}" for y in yrs]
        else:
            X = np.column_stack(cols)
        f = ols_cluster(d.rating, X, d.county_int, names, fe=d.gmap_id)
        rows.append(table(f, ["Praise", "Complaint", "Log review length"]).assign(group=grp, spec=spec, reviews=len(d),
                    restaurants=d.gmap_id.nunique(), mean_rating=d.rating.mean()))
save("R2_review_level", pd.concat(rows, ignore_index=True))
# pooled test of equal returns across groups (with year effects and length)
d = s.copy()
wp, md = (d.grp == "WPME").astype(float), (d.grp == "MED").astype(float)
X = np.column_stack([d.praise, d.complaint, d.praise * wp, d.praise * md, d.complaint * wp, d.complaint * md, d.len, ydum(d)])
names = ["Praise (ME)", "Complaint (ME)", "Praise x WPME", "Praise x Other MED", "Complaint x WPME", "Complaint x Other MED", "Log review length"] + [f"y{y}" for y in yrs]
f = ols_cluster(d.rating, X, d.county_int, names, fe=d.gmap_id)
t = table(f, names[:7])
t = pd.concat([t, pd.DataFrame([contrast(f, {"Praise x WPME": 1, "Praise x Other MED": -1}, "Praise, WPME minus Other MED"),
                                contrast(f, {"Complaint x WPME": 1, "Complaint x Other MED": -1}, "Complaint, WPME minus Other MED")])])
save("R2_pooled_group_differences", t)

# ---------- R3. December 8 windows: does the return to authenticity change after the election, by Trump share ----------
st = allr.drop_duplicates(["gmap_id", "time", "rating"])
w = st[st.time.between(ELECTION - HALF, ELECTION + HALF - 1)]
c = w[w.time.ge(ELECTION - 28 * DAY) & w.time.lt(BAN + 42 * DAY)]
per = np.where(c.time >= BAN, 2, np.where(c.time >= ELECTION, 1, 0))
seen = pd.Series(per, index=c.index).groupby(c.gmap_id).nunique()
pre = w[w.time < ELECTION].gmap_id.unique(); post = w[w.time >= ELECTION].gmap_id.unique()
coh = set(seen.index[seen.eq(3)]) & set(pre) & set(post)
rw = tx[tx.gmap_id.isin(coh) & tx.time.between(ELECTION - HALF, ELECTION + HALF - 1) & tx.vote10.notna()].copy()
rw["post"] = (rw.time >= ELECTION).astype(float)
rows = []
for grp in GROUPS:
    d = rw[rw.grp == grp]
    X = np.column_stack([d.praise, d.post, d.praise * d.post, d.post * d.vote10, d.praise * d.vote10, d.praise * d.post * d.vote10, d.len])
    f = ols_cluster(d.rating, X, d.county_int, ["Praise", "Post", "Praise x Post", "Post x Trump10", "Praise x Trump10",
                                                "Praise x Post x Trump10", "Log review length"], fe=d.gmap_id)
    rows.append(table(f).assign(group=grp, reviews=len(d), restaurants=d.gmap_id.nunique(), praise_reviews=int(d.praise.sum()),
                                complaint_reviews=int(d.complaint.sum())))
save("R3_election_window", pd.concat(rows, ignore_index=True))
# change in restaurant praise share across the election, by Trump share (restaurants with >=5 text reviews each side)
g = rw.groupby(["gmap_id", "post"]).agg(sh=("praise", "mean"), n=("praise", "size")).unstack("post")
g = g[(g[("n", 0.0)] >= 5) & (g[("n", 1.0)] >= 5)]
r = pd.DataFrame({"change": 100 * (g[("sh", 1.0)] - g[("sh", 0.0)])}).join(rw.groupby("gmap_id")[["grp", "vote10", "county_int"]].first())
rows = []
for grp in GROUPS:
    d = r[r.grp == grp]
    f = ols_cluster(d.change, np.column_stack([np.ones(len(d)), d.vote10]), d.county_int, ["Change at 40% Trump", "Trump10"])
    rows.append(table(f).assign(group=grp, restaurants=len(d)))
save("R3_praise_share_change", pd.concat(rows, ignore_index=True))

# ---------- R4. Restaurant level: earlier authenticity language and later performance ----------
B0, B1, L0, L1 = utc("2015-01-01"), utc("2018-01-01"), utc("2018-01-01"), utc("2020-01-01")
base_t = tx[tx.time.between(B0, B1 - 1)].groupby("gmap_id").agg(praise_sh=("praise", "mean"), compl_sh=("complaint", "mean"),
                                                                 n_text=("praise", "size"), len_mean=("len", "mean"))
base_a = st[st.time.between(B0, B1 - 1)].groupby("gmap_id").agg(base_rating=("rating", "mean"), base_n=("rating", "size"))
later = st[st.time.between(L0, L1 - 1)].groupby("gmap_id").agg(later_rating=("rating", "mean"), later_n=("rating", "size"))
last = st[st.time < utc("2020-03-01")].groupby("gmap_id").time.max()
had17 = st[st.time.between(utc("2017-01-01"), B1 - 1)].gmap_id.unique()
info = allr.groupby("gmap_id")[["grp", "county_int", "vote10"]].first()
R = base_t.join(base_a).join(later).join(info)
R = R[(R.n_text >= 10) & R.vote10.notna()].copy()
R["later_n"] = R.later_n.fillna(0)
R["log_later_n"] = np.log1p(R.later_n); R["log_base_n"] = np.log(R.base_n)
R["exit_proxy"] = (last.reindex(R.index) < utc("2019-03-01")).astype(float)
R.loc[~R.index.isin(had17), "exit_proxy"] = np.nan
R["closed_2021"] = rest.state.reindex(R.index).fillna("").str.contains("Permanently closed").astype(float)
R["state"] = (R.county_int // 1000).astype(int)
SDP, SDC = R.praise_sh.std(), R.compl_sh.std()
R["P10"] = R.praise_sh / SDP; R["C10"] = R.compl_sh / SDC  # per pooled SD across restaurants
save("R4_scale", pd.DataFrame([{"praise_sd_pct": 100 * SDP, "complaint_sd_pct": 100 * SDC, "restaurants": len(R)}]))
R["wpme"] = (R.grp == "WPME").astype(float); R["med"] = (R.grp == "MED").astype(float)
desc = R.groupby("grp").agg(restaurants=("P10", "size"), praise_pct=("praise_sh", lambda x: 100 * x.mean()),
                            complaint_pct=("compl_sh", lambda x: 100 * x.mean()), praise_pct_sd=("praise_sh", lambda x: 100 * x.std()),
                            text_reviews_median=("n_text", "median"), base_rating=("base_rating", "mean"),
                            later_rating=("later_rating", "mean"), later_n_median=("later_n", "median"),
                            exit_proxy=("exit_proxy", "mean"), closed_2021=("closed_2021", "mean")).reset_index()
save("R4_descriptives", desc)
corr = R.groupby("grp").apply(lambda d: pd.Series({"corr_praise_base_rating": d.praise_sh.corr(d.base_rating),
                                                   "corr_complaint_base_rating": d.compl_sh.corr(d.base_rating)})).reset_index()
save("R4_correlations", corr)
rows = []
for y, lab, need in (("later_rating", "Mean rating 2018 to 2019", "later_n >= 5"), ("log_later_n", "Log(1 + reviews 2018 to 2019)", None),
                     ("exit_proxy", "No review in the year before March 2020", None), ("closed_2021", "Permanently closed in 2021 listing", None)):
    d = R.query(need) if need else R
    d = d[d[y].notna()]
    for spec, ctrl in (("Without base rating", False), ("With base rating", True)):
        cols = [d.P10, d.C10, d.P10 * d.wpme, d.P10 * d.med, d.C10 * d.wpme, d.C10 * d.med, d.wpme, d.med, d.log_base_n, d.len_mean]
        names = ["Praise (ME)", "Complaint (ME)", "Praise x WPME", "Praise x Other MED", "Complaint x WPME", "Complaint x Other MED",
                 "WPME", "Other MED", "Log base reviews", "Mean log length"]
        if ctrl:
            cols.append(d.base_rating); names.append("Base rating")
        f = ols_cluster(d[y], np.column_stack(cols), d.county_int, names, fe=d.state)
        t = table(f, names[:6] + (["Base rating"] if ctrl else []))
        extra = [contrast(f, {"Praise (ME)": 1, "Praise x WPME": 1}, "Praise (WPME)"),
                 contrast(f, {"Praise (ME)": 1, "Praise x Other MED": 1}, "Praise (Other MED)"),
                 contrast(f, {"Complaint (ME)": 1, "Complaint x WPME": 1}, "Complaint (WPME)"),
                 contrast(f, {"Complaint (ME)": 1, "Complaint x Other MED": 1}, "Complaint (Other MED)")]
        rows.append(pd.concat([t, pd.DataFrame(extra)]).assign(outcome=lab, spec=spec, restaurants=len(d)))
save("R4_restaurant_level", pd.concat(rows, ignore_index=True))
# R5. Moderation by Trump share (later rating and volume, with base rating)
rows = []
for y, lab, need in (("later_rating", "Mean rating 2018 to 2019", "later_n >= 5"), ("log_later_n", "Log(1 + reviews 2018 to 2019)", None)):
    d = R.query(need) if need else R
    for grp in GROUPS:
        e = d[d.grp == grp]
        X = np.column_stack([e.P10, e.vote10, e.P10 * e.vote10, e.C10, e.log_base_n, e.len_mean, e.base_rating])
        f = ols_cluster(e[y], X, e.county_int, ["Praise at 40% Trump", "Trump10", "Praise x Trump10", "Complaint", "Log base reviews",
                                                "Mean log length", "Base rating"], fe=e.state)
        rows.append(table(f, ["Praise at 40% Trump", "Trump10", "Praise x Trump10"]).assign(outcome=lab, group=grp, restaurants=len(e)))
save("R5_trump_moderation", pd.concat(rows, ignore_index=True))
print("done", {k: len(v) for k, v in out.items()})
