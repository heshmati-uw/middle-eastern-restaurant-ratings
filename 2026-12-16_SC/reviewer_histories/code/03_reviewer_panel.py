"""Step 3. Build reviewer attributes from full review histories and attach them to the coded ME and MED reviews.

Usage: python -I 03_reviewer_panel.py PRIVATE_RT PRIVATE_RH RHIST_DIR
Reads:  RHIST_DIR/review-*.csv.gz        every review (any business, any state) by reviewers who wrote at least one
                                         ME or MED review in 2015-2018; columns uh (salted hash), gmap_id, time, rating
        PRIVATE_RH/gmap_county.csv.gz   business -> county FIPS (02_gmap_county.R)
        PRIVATE_RH/reviews_uh.pkl        sample reviews with reviewer hash (01_reviewer_table.py)
        PRIVATE_RT/coded.pkl             coded sample reviews (review_text/code/01_code_reviews.py)
        frozen/restaurants.csv
Writes: PRIVATE_RH/rh_reviews.csv        ME and MED review rows with reviewer attributes (private, has reviewer hash)
        ../results/history_coverage.csv  how much history the pull recovered (aggregate counts only)

Reviewer attributes (all from the full history, so "anywhere" means any Google Maps business in the 52 state files):
  incumbent  first review anywhere before 2016-11-08
  home_fips  county holding the most of the reviewer's reviews (businesses with coordinates); kept only when the
             reviewer has at least 3 such reviews and the modal county holds at least 40 percent of them
  prior_me   reviewed any ME restaurant (me_national) before 2016-11-08; prior_med likewise for MED
  prior_me_pre12  reviewed any ME restaurant before 2015-11-08, before the 12-month pre window opens (used in the
             regressions so that experience is fixed before every period)
"""
import sys, glob, pathlib
import numpy as np, pandas as pd
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = HERE.parent / "results"; OUT.mkdir(exist_ok=True)
prt, prh, rh = map(pathlib.Path, sys.argv[1:4])
E = int(pd.Timestamp("2016-11-08").value // 10**6)

C = pd.read_csv(prh / "gmap_county.csv.gz", dtype={"gmap_id": str, "county_fips": str})[["gmap_id", "county_fips"]]
R = pd.read_csv(REPO / "archival_analysis_final_2026-11-23/frozen/restaurants.csv", dtype={"county_fips": str})
R["grp"] = np.select([R.med_first, R.me_national, R.american], ["MED", "ME", "AM"], "other")
parts = []
for f in sorted(glob.glob(str(rh / "review-*.csv.gz"))):  # one state file at a time to keep memory low
    h = pd.read_csv(f, dtype={"uh": str, "gmap_id": str}).dropna(subset=["uh", "gmap_id", "time"]).drop_duplicates(["uh", "gmap_id", "time"])
    h = h.merge(C, on="gmap_id", how="left").merge(R[["gmap_id", "grp"]], on="gmap_id", how="left")
    parts.append(h[["uh", "time", "county_fips", "grp"]].astype({"time": "int64", "county_fips": "category", "grp": "category"}))
H = pd.concat(parts, ignore_index=True); del parts
H["county_fips"] = H.county_fips.astype(str).replace("nan", np.nan); H["grp"] = H.grp.astype(str).replace("nan", np.nan)
pre = H.time < E
g = H.groupby("uh")
A = pd.DataFrame({"first_t": g.time.min(), "n_hist": g.size(), "n_hist_pre": pre.groupby(H.uh).sum()})
A["incumbent"] = A.first_t < E
A["prior_me"] = (pre & H.grp.eq("ME")).groupby(H.uh).any().reindex(A.index, fill_value=False)
A["prior_med"] = (pre & H.grp.eq("MED")).groupby(H.uh).any().reindex(A.index, fill_value=False)
E0 = int(pd.Timestamp("2015-11-08").value // 10**6)  # start of the 12-month pre window: experience fixed before any window opens
A["prior_me_pre12"] = ((H.time < E0) & H.grp.eq("ME")).groupby(H.uh).any().reindex(A.index, fill_value=False)
A["prior_med_pre12"] = ((H.time < E0) & H.grp.eq("MED")).groupby(H.uh).any().reindex(A.index, fill_value=False)
hc = H.dropna(subset=["county_fips"]).groupby(["uh", "county_fips"]).size().rename("n").reset_index()
tot = hc.groupby("uh").n.sum()
top = hc.sort_values(["uh", "n"], ascending=[True, False]).drop_duplicates("uh").set_index("uh")
top["n_geo"], top["home_share"] = tot, top.n / tot
ok = (top.n_geo >= 3) & (top.home_share >= 0.4)
A["home_fips"] = top.county_fips.where(ok).reindex(A.index)
A["home_share"] = top.home_share.reindex(A.index)
A["n_geo"] = top.n_geo.reindex(A.index)

# Coded sample reviews -> reviewer hash. Keys that match more than one review are dropped.
d = pd.read_pickle(prt / "coded.pkl")
U = pd.read_pickle(prh / "reviews_uh.pkl")[["uh", "gmap_id", "time_ms", "rating"]]
U = U[~U.duplicated(["gmap_id", "time_ms", "rating"], keep=False)]
n0 = len(d)
d = d.merge(U, on=["gmap_id", "time_ms", "rating"], how="inner")
d = d.merge(R[["gmap_id", "grp", "wpme", "county_fips", "trump_share"]], on="gmap_id", how="inner")
d = d[d.grp.isin(["ME", "MED"])]
d = d.merge(A, left_on="uh", right_index=True, how="left")
d["dt"] = pd.to_datetime(d.time_ms, unit="ms")
d["month"] = d.dt.dt.to_period("M").astype(str)
Et, Bt, day = pd.Timestamp("2016-11-08"), pd.Timestamp("2017-01-27"), pd.Timedelta(days=1)
d["period"] = np.select([(d.dt >= Et - 210 * day) & (d.dt < Et), (d.dt >= Et) & (d.dt < Et + 42 * day), (d.dt >= Bt) & (d.dt < Bt + 42 * day)], ["pre", "postE", "postB"], "")
d["period12"] = np.select([(d.dt >= Et - pd.DateOffset(years=1)) & (d.dt < Et), (d.dt >= Et) & (d.dt < Bt), (d.dt >= Bt) & (d.dt < Bt + pd.DateOffset(years=1))], ["pre12", "postE12", "postB12"], "")
d["local"] = np.where(d.home_fips.isna(), np.nan, (d.home_fips == d.county_fips).astype(float))
TOP = ["me_dish", "med_dish", "no_dish", "owner_staff", "identity", "religion", "alcohol", "authenticity", "politics", "discrimination", "service", "price", "ambiance"]
keep = ["uh", "gmap_id", "grp", "wpme", "county_fips", "trump_share", "time_ms", "month", "period", "period12", "rating", "has_text", "n_words",
        "incumbent", "prior_me", "prior_med", "prior_me_pre12", "prior_med_pre12", "home_fips", "home_share", "n_geo", "n_hist", "n_hist_pre", "local"] + TOP
d[keep].to_csv(prh / "rh_reviews.csv", index=False)

cov = [("history rows (all businesses)", len(H)), ("reviewers in history", H.uh.nunique()), ("target reviewers", sum(1 for _ in open(prh / "target_uh.txt"))),
       ("history rows at businesses with a county", int(H.county_fips.notna().sum())),
       ("coded sample reviews 2015-2018", n0), ("ME and MED coded reviews with a reviewer hash", len(d)),
       ("ME and MED reviews whose reviewer is in the history", int(d.first_t.notna().sum())),
       ("ME and MED reviewers", d.uh.nunique()), ("of which with a home county", int(A.loc[A.index.isin(d.uh), "home_fips"].notna().sum())),
       ("of which incumbents", int(A.loc[A.index.isin(d.uh), "incumbent"].sum()))]
pd.DataFrame(cov, columns=["item", "n"]).to_csv(OUT / "history_coverage.csv", index=False)
print(pd.DataFrame(cov, columns=["item", "n"]).to_string())
