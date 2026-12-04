"""Change version of the chosen specification: WPME dish before the ban / ME with baba or another eggplant dip (any year).

Two periods per restaurant (pre, post). rating = restaurant FE + county-by-period FE + b*WPME*Post + theta*WPME*Post*Z + g*log(reviews).
Estimated in first differences with county FE, which is the same model. County-clustered, sandwich x G/(G-1), t df = G-1
(the event-model convention in common.Fit).
"""
import glob, json, math
import numpy as np, pandas as pd
import hybrid_any_year_baba_split_2026_12_04 as h
from levels_with_me_food_screen_2026_12_04 import stacked, lin, cells, CK, OUT, BAN, ELECTION, ELIGIBLE

ms = h.ms
POSTS = {"A. Election to ban": ms("2017-01-27"), "B. Through 4 wk after ban": ms("2017-02-24"), "C. Through 6 wk after ban": ms("2017-03-10")}
PRES = {"122 days before the election (Jul 9 to Nov 7, 2016)": (ms("2016-07-09"), ELECTION), "Four 6-wk periods before the election (May 24 to Nov 7, 2016)": (ms("2016-05-24"), ELECTION),
        "Full year before the election (Nov 8, 2015 to Nov 7, 2016)": (ms("2015-11-08"), ELECTION), "Same months a year earlier (Nov 8, 2015 to Mar 9, 2016)": (ms("2015-11-08"), ms("2016-03-10")),
        "4 wk before the election (Oct 11 to Nov 7, 2016)": (ms("2016-10-11"), ELECTION)}


def change(d):
    """d: one row per restaurant with dy, dlnn, WP, WPZ, county_fips."""
    X = d[["WP", "WPZ", "dlnn"]].to_numpy(float); y = d.dy.to_numpy(float); g = d.county_fips.to_numpy()
    X = X - pd.DataFrame(X).groupby(g).transform("mean").to_numpy(); y = y - pd.Series(y).groupby(g).transform("mean").to_numpy()
    bread = np.linalg.inv(X.T @ X); b = bread @ X.T @ y; u = y - X @ b
    S = pd.DataFrame(X * u[:, None]).groupby(g).sum().to_numpy(); G = S.shape[0]
    V = bread @ (S.T @ S) @ bread * G / (G - 1); se = np.sqrt(np.diag(V)); c = h.t_crit(G - 1)
    return pd.DataFrame({"term": ["WPME x Post (gap change at 40% Trump share)", "WPME x Post x Trump share (per 10 pts)", "log(review count)"], "estimate": b, "se": se,
                         "t": b / se, "p": [h.t_p(v / s, G - 1) for v, s in zip(b, se)], "low": b - c * se, "high": b + c * se}), G, 1 - (u @ u) / (y @ y)


def main(save=True):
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
    roster["WP"] = roster.index.isin(wp).astype(float)
    cohort = set(roster.index)
    for a, b in ELIGIBLE:
        cohort &= set(ratings.loc[ratings.time.between(a, b - 1), "gmap_id"])
    print("levels cohort: WPME", int(roster.loc[sorted(cohort)].WP.sum()), "ME", int((1 - roster.loc[sorted(cohort)].WP).sum()))
    out, full = [], {}
    for pname, (p0, p1) in PRES.items():
        for qname, q1 in POSTS.items():
            d = cells(ratings, roster, [("pre", p0, p1), ("post", ELECTION, q1)], cohort)
            both = d.groupby(level=0).window.nunique(); d = d[d.index.isin(both.index[both.eq(2)])]
            pre, post = d[d.window.eq(0)], d[d.window.eq(1)].reindex(d[d.window.eq(0)].index)
            w = pre[["county_fips", "WP", "WPZ", "trump_share"]].copy(); w["dy"] = post.y - pre.y; w["dlnn"] = post.lnn - pre.lnn
            t, G, r2 = change(w); names, beta, V, _ = stacked(d)
            lv = [lin(names, beta, V, {(k, "WPZ"): 1}, G - 1) for k in (0, 1)]
            r = t.iloc[1]
            out.append(dict(pre=pname, post=qname, change_slope=r.estimate, se=r.se, p=r.p, low=r.low, high=r.high, gap_change_at_40=t.iloc[0].estimate, gap_change_p=t.iloc[0].p, pre_level_slope=lv[0]["estimate"], pre_level_p=lv[0]["p"],
                            post_level_slope=lv[1]["estimate"], post_level_p=lv[1]["p"], wpme=int(w.WP.sum()), me=int((1 - w.WP).sum()), counties=G, pre_reviews=int(pre.n.sum()), post_reviews=int(post.n.sum()), within_R2=r2))
            full[(pname, qname)] = t
            if pname.startswith("122") and qname.startswith("C"):
                m = d.assign(tm=np.where(d.trump_share > .5, "Trump-majority", "Other")).groupby(["tm", "WP", "window"]).y.agg(["mean", "size"]).round(3)
                print("RAW MEANS (window 0 = pre, 1 = post)"); print(m.to_string())
    res = pd.DataFrame(out)
    if save:
        res.to_csv(OUT + "change_for_chosen_spec.csv", index=False)
        pd.concat([t.assign(pre=k[0], post=k[1]) for k, t in full.items()]).to_csv(OUT + "change_for_chosen_spec_all_coefficients.csv", index=False)
    pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 30); pd.set_option("display.max_rows", 60)
    s = res.copy(); s["pre"] = s.pre.str.split("(").str[0].str.strip(); s["post"] = s.post.str[:1]
    print(s.drop(columns=["low", "high", "within_R2", "pre_reviews", "post_reviews"]).round(4).to_string(index=False))
    print(full[("122 days before the election (Jul 9 to Nov 7, 2016)", "C. Through 6 wk after ban")].round(4).to_string(index=False))
    print(res[res.pre.str.startswith("122") & res.post.str.startswith("C")][["pre_reviews", "post_reviews", "within_R2", "counties"]].round(4).to_string(index=False))

if __name__ == "__main__":
    main()
