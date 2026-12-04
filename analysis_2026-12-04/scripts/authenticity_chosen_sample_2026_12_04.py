"""Pre-election authenticity dictionary scores (Kovacs, Carroll and Lehman 2014) for the chosen 12-4 cohort.

Follows followups/symmetric_baba/compare_authenticity.py: a restaurant's score is the mean score of its scored reviews dated
before Nov 8, 2016; groups are compared with one observation per scored restaurant and county-clustered standard errors.
"""
import glob, json, math
import numpy as np, pandas as pd
import hybrid_any_year_baba_split_2026_12_04 as h
from levels_with_me_food_screen_2026_12_04 import CK, OUT, BAN, ELECTION, ELIGIBLE


def cohort():
    fl = pd.DataFrame([x for p in glob.glob(CK + "review-*.json") for x in json.load(open(p))["dip_dates"]], columns=["gmap_id", "dish", "first_ms"])
    folder = CK + "ratings_446_before_112_after/"; targets = set(open(folder + "target_ids.txt").read().split())
    f = pd.read_csv(h.ARCH + "frozen/restaurants.csv", low_memory=False); e = pd.read_csv(h.ARCH + "built/eggplant_mentions.csv").set_index("gmap_id"); mb = pd.read_csv(h.ARCH + "built/symmetric_baba/me_baba.csv")
    has_dip = set(f.loc[f.baba == 1, "gmap_id"]) | set(e.index[e.baba_check > 0]) | set(mb.loc[mb.eligible, "gmap_id"]) | set(e.index[(e[["kashk_bademjan", "mirza_ghasemi", "mutabbal", "borani_bademjan", "zaalouk"]] > 0).any(axis=1)])
    wp = set(fl[fl.first_ms < BAN].gmap_id) & targets; me = (targets - wp) & has_dip
    ratings = pd.DataFrame([x[:3] for p in glob.glob(folder + "review-*.json") for x in json.load(open(p))["ratings"]], columns=["gmap_id", "time", "rating"]).drop_duplicates()
    el = pd.read_csv(h.ARCH + "inputs/medsl-countypres-2000-2016.csv", low_memory=False); el = el[el.year.eq(2016) & el.FIPS.notna()].copy()
    el["county_fips"] = el.FIPS.astype(int).astype(str).str.zfill(5).replace({"36000": "29095"})
    share = (el[el.candidate.eq("Donald Trump")].groupby("county_fips").candidatevotes.sum() / el.groupby("county_fips").candidatevotes.sum()).rename("trump_share").dropna()
    geo = pd.read_csv(h.A + "expanded_positioning/metadata_with_geography.csv", usecols=["gmap_id", "county_fips"], dtype={"county_fips": str})
    geo = geo[geo.gmap_id.isin(targets)].drop_duplicates("gmap_id").set_index("gmap_id").county_fips.str.split(".").str[0].str.zfill(5)
    by_hand = {"0x80858094439acddf:0x698cf43d4c42b19c": "06075", "0x80c2bedc19375347:0x8606b3854c996d3b": "06037", "0x8620a5162e8420cd:0x9bbc6332b078babb": "22071", "0x54950a14173822c3:0xf87075e13e783204": "41051"}
    roster = pd.DataFrame(index=sorted(wp | me)); roster["county_fips"] = geo.reindex(roster.index).fillna(pd.Series(by_hand).reindex(roster.index)); roster = roster.join(share, on="county_fips").dropna()
    roster["WP"] = roster.index.isin(wp).astype(float); keep = set(roster.index)
    for a, b in ELIGIBLE:
        keep &= set(ratings.loc[ratings.time.between(a, b - 1), "gmap_id"])
    return roster.loc[sorted(keep)]


def ols(d, y, fe=False):
    X = np.column_stack([np.ones(len(d)), d.WP.to_numpy(float)]); yy = d[y].to_numpy(float); g = d.county_fips.to_numpy()
    if fe:
        X = (d.WP - d.groupby("county_fips").WP.transform("mean")).to_numpy(float)[:, None]; yy = yy - pd.Series(yy).groupby(g).transform("mean").to_numpy()
    bread = np.linalg.inv(X.T @ X); b = bread @ X.T @ yy; u = yy - X @ b
    S = pd.DataFrame(X * u[:, None]).groupby(g).sum().to_numpy(); G = S.shape[0]; V = bread @ (S.T @ S) @ bread * G / (G - 1)
    est, se = b[-1], math.sqrt(V[-1, -1]); return dict(estimate=est, se=se, t=est / se, p=h.t_p(est / se, G - 1), counties=G, restaurants=len(d))


def main():
    c = cohort(); ids = set(c.index); print("cohort", int(c.WP.sum()), int((1 - c.WP).sum()))
    parts, scanned = [], set()
    for path in sorted(glob.glob(h.ARCH + "built/continuum_scored/*.csv.gz")):
        r = pd.read_csv(path, usecols=["gmap_id", "time_ms", "has_text", "score"]); scanned |= set(r.gmap_id.unique()) & ids
        parts.append(r[r.gmap_id.isin(ids) & r.time_ms.lt(ELECTION)])
    r = pd.concat(parts)
    cells = r.groupby("gmap_id").agg(pre_reviews=("has_text", "size"), text_reviews=("has_text", "sum"), scored_reviews=("score", "count"), score_sum=("score", "sum"))
    d = c.join(cells); d["in_text_scan"] = d.index.isin(scanned); d["dictionary_score"] = d.score_sum / d.scored_reviews.where(d.scored_reviews > 0)
    print("in the authenticity text scan:", d.groupby("WP").in_text_scan.agg(["sum", "size"]).to_dict("index"))
    e = d[d.dictionary_score.notna()]
    summary = e.groupby("WP").agg(mean=("dictionary_score", "mean"), sd=("dictionary_score", "std"), restaurants=("dictionary_score", "size"), text_reviews=("text_reviews", "sum"), scored_reviews=("scored_reviews", "sum")).rename(index={0.0: "ME", 1.0: "WPME"})
    tests = pd.DataFrame([dict(model="WPME minus ME, no fixed effects", **ols(e, "dictionary_score")), dict(model="WPME minus ME, county fixed effects", **ols(e, "dictionary_score", fe=True))])
    summary.to_csv(OUT + "chosen_sample_authenticity_means.csv"); tests.to_csv(OUT + "chosen_sample_authenticity_tests.csv", index=False)
    print(summary.round(4).to_string()); print(tests.to_string(index=False))

if __name__ == "__main__":
    main()
