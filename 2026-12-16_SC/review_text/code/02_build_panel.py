"""Step 2. Turn the coded reviews into aggregate tables and a private review-level file for the regressions.

Usage: python -I 02_build_panel.py PRIVATE_DIR
Reads:  PRIVATE_DIR/coded.pkl (from 01_code_reviews.py), frozen/restaurants.csv (groups, county, Trump share)
Writes: ../results/sample_sizes.csv       restaurants and reviews per group and period
        ../results/monthly_topics.csv     monthly review counts, topic shares, 1- and 5-star shares by group and Trump tercile
        ../results/period_ratings.csv     review volume and 1- and 5-star shares by group and period
        ../results/tercile_cutoffs.csv
        PRIVATE_DIR/did_reviews.csv       review-level rows in the regression windows (no text, no reviewer ids)

Groups (first Google category): MED = Mediterranean first (all, no baba rule; includes WPME); ME = Middle Eastern or a
Middle Eastern national label first (me_national); AM = American (benchmark). WPME is also shown as a subset of MED.
Periods mirror Table 5 (07_events.py): pre = the 210 days before 2016-11-08; postE = 2016-11-08 to 2016-12-19;
postB = 2017-01-27 to 2017-03-09. A longer version uses 12 months: pre12 = 2015-11-08 to 2016-11-07,
postE12 = 2016-11-08 to 2017-01-26, postB12 = 2017-01-27 to 2018-01-26.
"""
import sys, pathlib
import numpy as np, pandas as pd
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = HERE.parent / "results"
OUT.mkdir(exist_ok=True)
priv = pathlib.Path(sys.argv[1])
TOP = ["me_dish", "med_dish", "no_dish", "owner_staff", "identity", "religion", "alcohol", "authenticity", "politics", "discrimination", "service", "price", "ambiance"]

d = pd.read_pickle(priv / "coded.pkl")
R = pd.read_csv(REPO / "archival_analysis_final_2026-11-23/frozen/restaurants.csv", dtype={"county_fips": str})
R["grp"] = np.select([R.med_first, R.me_national, R.american], ["MED", "ME", "AM"], "other")
d = d.merge(R[["gmap_id", "grp", "wpme", "county_fips", "trump_share"]], on="gmap_id", how="inner")
d = d[d.grp.ne("other")]
d["dt"] = pd.to_datetime(d.time_ms, unit="ms")
d["month"] = d.dt.dt.to_period("M").astype(str)
d["star1"], d["star5"] = d.rating.eq(1).astype("int8"), d.rating.eq(5).astype("int8")

E, B = pd.Timestamp("2016-11-08"), pd.Timestamp("2017-01-27")
day = pd.Timedelta(days=1)
d["period"] = np.select([(d.dt >= E - 210 * day) & (d.dt < E), (d.dt >= E) & (d.dt < E + 42 * day), (d.dt >= B) & (d.dt < B + 42 * day)],
                        ["pre", "postE", "postB"], "")
d["period12"] = np.select([(d.dt >= E - pd.DateOffset(years=1)) & (d.dt < E), (d.dt >= E) & (d.dt < B), (d.dt >= B) & (d.dt < B + pd.DateOffset(years=1))],
                          ["pre12", "postE12", "postB12"], "")

# Trump-share terciles over restaurants in the broad sample with a Trump share
rr = R[R.grp.ne("other") & R.trump_share.notna()]
q1, q2 = rr.trump_share.quantile([1 / 3, 2 / 3])
pd.DataFrame({"cut": ["low/mid", "mid/high"], "trump_share": [q1, q2]}).to_csv(OUT / "tercile_cutoffs.csv", index=False)
d["terc"] = pd.cut(d.trump_share, [-1, q1, q2, 2], labels=["low", "mid", "high"]).astype(str)


def groups(x):
    """Yield (label, rows) for each reporting group, with WPME and MED without WPME as MED subsets."""
    for g in ["MED", "ME", "AM"]:
        yield g, x[x.grp.eq(g)]
    yield "MED: WPME only", x[x.grp.eq("MED") & x.wpme]
    yield "MED: without WPME", x[x.grp.eq("MED") & ~x.wpme]


# 1. Sample sizes
rows = []
for lab, x in groups(d):
    rows.append(dict(group=lab, window="all 2015-2018", restaurants=x.gmap_id.nunique(), reviews=len(x), reviews_with_text=int(x.has_text.sum())))
    for col, ps in [("period", ["pre", "postE", "postB"]), ("period12", ["pre12", "postE12", "postB12"])]:
        for p in ps:
            y = x[x[col].eq(p)]
            rows.append(dict(group=lab, window=p, restaurants=y.gmap_id.nunique(), reviews=len(y), reviews_with_text=int(y.has_text.sum())))
pd.DataFrame(rows).to_csv(OUT / "sample_sizes.csv", index=False)

# 2. Monthly topic shares by group and tercile (topic shares among reviews with text; star shares among all reviews)
m = d[d.terc.ne("nan")]
parts = []
for lab, x in list(groups(m))[:3] + [("MED: WPME only", m[m.grp.eq("MED") & m.wpme])]:
    for terc_lab, y in [("all", x)] + [(t, x[x.terc.eq(t)]) for t in ["low", "mid", "high"]]:
        a = y.groupby("month").agg(reviews=("rating", "size"), median_words=("n_words", lambda v: v[v > 0].median()), restaurants=("gmap_id", "nunique"), star1=("star1", "mean"), star5=("star5", "mean"),
                                   mean_rating=("rating", "mean"))
        t = y[y.has_text].groupby("month")[TOP].mean().add_prefix("share_")
        n = y[y.has_text].groupby("month").size().rename("reviews_with_text")
        parts.append(a.join(n).join(t).reset_index().assign(group=lab, tercile=terc_lab))
mon = pd.concat(parts, ignore_index=True)
mon[["group", "tercile", "month"] + [c for c in mon.columns if c not in ("group", "tercile", "month")]].round(5).to_csv(OUT / "monthly_topics.csv", index=False)

# 3. Review volume and star shares by group and period
rows = []
for lab, x in groups(d):
    nres = x.gmap_id.nunique()
    for col, ps, days in [("period", ["pre", "postE", "postB"], [210, 42, 42]), ("period12", ["pre12", "postE12", "postB12"], [366, 80, 365])]:
        for p, nd in zip(ps, days):
            y = x[x[col].eq(p)]
            rows.append(dict(group=lab, period=p, days=nd, restaurants_reviewed=y.gmap_id.nunique(), reviews=len(y),
                             reviews_per_restaurant_per_30days=len(y) / max(nres, 1) / nd * 30, share_with_text=y.has_text.mean(),
                             median_words_text_reviews=y.n_words[y.n_words > 0].median(), mean_rating=y.rating.mean(), share_1star=y.star1.mean(), share_5star=y.star5.mean()))
pd.DataFrame(rows).round(5).to_csv(OUT / "period_ratings.csv", index=False)

# 4. Private review-level file for the regressions (both window sets, restaurants with a Trump share)
w = d[(d.period.ne("") | d.period12.ne("")) & d.trump_share.notna()]
keep = ["gmap_id", "grp", "wpme", "county_fips", "trump_share", "month", "period", "period12", "rating", "star1", "star5", "has_text", "n_words"] + TOP
w[keep].to_csv(priv / "did_reviews.csv", index=False)
print("reviews 2015-2018 in groups: %d; with text %d; regression rows %d" % (len(d), d.has_text.sum(), len(w)))
print(pd.read_csv(OUT / "sample_sizes.csv").to_string())
