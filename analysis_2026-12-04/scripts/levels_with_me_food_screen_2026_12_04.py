"""Pooled election-window levels regression with a food screen on ME as well as WPME, plus the prior-year placebo."""
import glob, json, math, os
import numpy as np, pandas as pd
import hybrid_any_year_baba_split_2026_12_04 as h

CK = h.A + "full_roster_eggplant_ban_2026_12_03/local_archive_checkpoints/"
OUT = h.A + "reproduce_election_to_post_ban_2026_12_04/"
BAN, ELECTION = h.ms("2017-01-27"), h.ms("2016-11-08")
ELIGIBLE = [(h.ms("2016-10-11"), ELECTION), (ELECTION, BAN), (BAN, h.ms("2017-03-10"))]
PANELS = [("A. Election to ban", ELECTION, BAN), ("B. Through 4 wk after ban", ELECTION, h.ms("2017-02-24")), ("C. Through 6 wk after ban", ELECTION, h.ms("2017-03-10"))]
PLACEBO = [("Prior year (Nov 8, 2015 to Jan 26, 2016)", h.ms("2015-11-08"), h.ms("2016-01-27")), ("Election to ban", ELECTION, BAN)]


def stacked(d):
    W = sorted(d.window.unique()); names, X = [], []
    for w in W:
        on = d.window.eq(w).to_numpy(float)
        for v in ("WP", "WPZ", "lnn"):
            names.append((w, v)); X.append(d[v].to_numpy(float) * on)
    X = np.column_stack(X); y = d.y.to_numpy(float); cell = (d.county_fips + "|" + d.window.astype(str)).to_numpy(); g = d.county_fips.to_numpy()
    Xd = X - pd.DataFrame(X).groupby(cell).transform("mean").to_numpy(); yd = y - pd.Series(y).groupby(cell).transform("mean").to_numpy()
    bread = np.linalg.inv(Xd.T @ Xd); beta = bread @ Xd.T @ yd; u = yd - Xd @ beta
    S = pd.DataFrame(Xd * u[:, None]).groupby(g).sum().to_numpy(); G, N, K, nfe = S.shape[0], len(y), X.shape[1], len(set(cell))
    return names, beta, bread @ (S.T @ S) @ bread * G / (G - 1) * (N - 1) / (N - K - nfe), G


def lin(names, beta, V, weights, df):
    a = np.array([weights.get(k, 0.0) for k in names]); est = a @ beta; se = math.sqrt(a @ V @ a)
    return dict(estimate=est, se=se, p=h.t_p(est / se, df))


def cells(ratings, roster, windows, keep):
    rows = []
    for w, (name, a, b) in enumerate(windows):
        c = ratings[ratings.time.between(a, b - 1) & ratings.gmap_id.isin(keep)].groupby("gmap_id").rating.agg(y="mean", n="size").join(roster, how="inner")
        c["window"] = w; rows.append(c)
    d = pd.concat(rows); d["Z"] = (d.trump_share - .4) / .1; d["WPZ"] = d.WP * d.Z; d["lnn"] = np.log(d.n)
    return d


def main():
    fl = pd.DataFrame([x for p in glob.glob(CK + "review-*.json") for x in json.load(open(p))["dip_dates"]], columns=["gmap_id", "dish", "first_ms"])
    folder = CK + "ratings_446_before_112_after/"; targets = set(open(folder + "target_ids.txt").read().split())
    f = pd.read_csv(h.ARCH + "frozen/restaurants.csv", low_memory=False); e = pd.read_csv(h.ARCH + "built/eggplant_mentions.csv").set_index("gmap_id"); mb = pd.read_csv(h.ARCH + "built/symmetric_baba/me_baba.csv")
    has_baba = set(f.loc[f.baba == 1, "gmap_id"]) | set(e.index[e.baba_check > 0]) | set(mb.loc[mb.eligible, "gmap_id"])
    has_dip = has_baba | set(e.index[(e[["kashk_bademjan", "mirza_ghasemi", "mutabbal", "borani_bademjan", "zaalouk"]] > 0).any(axis=1)])
    med_any, med_baba, med_pre = set(fl.gmap_id), set(fl[fl.dish.eq("baba ghanoush")].gmap_id), set(fl[fl.first_ms < BAN].gmap_id) & targets
    me_all = targets - med_pre
    assert not (me_all & med_any)
    ck = pd.DataFrame([x[:3] for p in glob.glob(folder + "review-*.json") for x in json.load(open(p))["ratings"]], columns=["gmap_id", "time", "rating"]).drop_duplicates()
    cache = OUT + "reviews_exact_any_year_wpme_2015_2017.csv"; extra_ids = med_any - targets
    if os.path.exists(cache):
        ex = pd.read_csv(cache)
    else:
        parts = []
        for path in sorted(glob.glob(h.ARCH + "built/reviews_exact/*.csv.gz")):
            r = pd.read_csv(path); parts.append(r[r.time_ms.between(h.ms("2015-11-08"), h.ms("2017-03-10") - 1) & r.gmap_id.isin(extra_ids)])
        ex = pd.concat(parts).drop_duplicates().rename(columns={"time_ms": "time"}); ex.to_csv(cache, index=False)
    ratings = pd.concat([ck, ex])
    el = pd.read_csv(h.ARCH + "inputs/medsl-countypres-2000-2016.csv", low_memory=False); el = el[el.year.eq(2016) & el.FIPS.notna()].copy()
    el["county_fips"] = el.FIPS.astype(int).astype(str).str.zfill(5).replace({"36000": "29095"})
    share = (el[el.candidate.eq("Donald Trump")].groupby("county_fips").candidatevotes.sum() / el.groupby("county_fips").candidatevotes.sum()).rename("trump_share").dropna()
    ids = targets | med_any
    geo = pd.read_csv(h.A + "expanded_positioning/metadata_with_geography.csv", usecols=["gmap_id", "county_fips"], dtype={"county_fips": str})
    geo = geo[geo.gmap_id.isin(ids)].drop_duplicates("gmap_id").set_index("gmap_id").county_fips.str.split(".").str[0].str.zfill(5)
    by_hand = {"0x80858094439acddf:0x698cf43d4c42b19c": "06075", "0x80c2bedc19375347:0x8606b3854c996d3b": "06037", "0x8620a5162e8420cd:0x9bbc6332b078babb": "22071", "0x54950a14173822c3:0xf87075e13e783204": "41051"}
    base = pd.DataFrame(index=sorted(ids)); base["county_fips"] = geo.reindex(base.index).fillna(pd.Series(by_hand).reindex(base.index)); base = base.join(share, on="county_fips").dropna()
    print("any-year WPME outside the Dec 3 rating scan:", len(extra_ids), "| with ratings recovered from the exact extract:", ex.gmap_id.nunique(), "| ME in scan:", len(me_all), "| ME with baba or other dip:", len(me_all & has_dip), "| ME with baba:", len(me_all & has_baba))
    MODELS = [("Pipeline as written: WPME dish before ban / ME no food screen", med_pre, me_all), ("WPME dish before ban / ME with baba or other dip, any year", med_pre, me_all & has_dip),
              ("Dishes any year in both groups (baba or other eggplant dip)", med_any, me_all & has_dip), ("Baba any year in both groups", med_baba, me_all & has_baba), ("WPME dish any year / ME no food screen", med_any, me_all)]
    out = []
    for name, wp, me in MODELS:
        roster = base[base.index.isin(wp | me)].copy(); roster["WP"] = roster.index.isin(wp).astype(float)
        keep = set(roster.index)
        for a, b in ELIGIBLE:
            keep &= set(ratings.loc[ratings.time.between(a, b - 1), "gmap_id"])
        d = cells(ratings, roster, PANELS, keep); names, beta, V, G = stacked(d); n = d[d.window.eq(0)]
        for w, (panel, _, _) in enumerate(PANELS):
            out.append(dict(model=name, row=panel, **lin(names, beta, V, {(w, "WPZ"): 1}, G - 1), gap_at_40=beta[names.index((w, "WP"))], wpme=int(n.WP.sum()), me=int((1 - n.WP).sum()), counties=G, wpme_trump_majority=int((n.WP.eq(1) & (n.trump_share > .5)).sum()), me_trump_majority=int((n.WP.eq(0) & (n.trump_share > .5)).sum())))
        keep = set(roster.index)
        for _, a, b in PLACEBO:
            keep &= set(ratings.loc[ratings.time.between(a, b - 1), "gmap_id"])
        d = cells(ratings, roster, PLACEBO, keep); names, beta, V, G = stacked(d); n = d[d.window.eq(0)]
        for label, wts in (("Placebo cohort: prior year", {(0, "WPZ"): 1}), ("Placebo cohort: election to ban", {(1, "WPZ"): 1}), ("Placebo cohort: election minus prior year", {(1, "WPZ"): 1, (0, "WPZ"): -1})):
            out.append(dict(model=name, row=label, **lin(names, beta, V, wts, G - 1), wpme=int(n.WP.sum()), me=int((1 - n.WP).sum()), counties=G))
    res = pd.DataFrame(out); res.to_csv(OUT + "levels_with_me_food_screen.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100); pd.set_option("display.max_colwidth", 62)
    print(res.assign(estimate=res.estimate.round(4), se=res.se.round(4), p=res.p.round(4), gap_at_40=res.gap_at_40.round(3)).to_string(index=False))

if __name__ == "__main__":
    main()
