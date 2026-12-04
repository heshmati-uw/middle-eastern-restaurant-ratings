"""Nov 18 Trump-majority split design. WPME: baba or another eggplant dip in any year. ME: food screen (same dishes, baba, or hummus/baba)."""
import glob, json, math, os
import numpy as np, pandas as pd
import hybrid_any_year_baba_split_2026_12_04 as h

CK = h.A + "full_roster_eggplant_ban_2026_12_03/local_archive_checkpoints/"
HISTORY = ["hist_mean", "hist_missing", "log_hist"]
SNAPSHOT = ["price_two", "price_high", "price_unknown", "dine_in_listed", "takeout_listed", "delivery_listed", "service_unknown", "alcohol_listed", "alcohol_unknown"]
SPECS = [("County FE only", []), ("+ earlier rating and reviews", HISTORY), ("+ price, service, alcohol", HISTORY + SNAPSHOT)]


def table(d, controls, target):
    """All coefficients for one model, with N, counties and within R2."""
    cols = ["wp"] + (["wp_T"] if target == "wp_T" else []) + controls + ([c + "_T" for c in controls] if target == "wp_T" else [])
    d = d.copy()
    for c in controls:
        d[c + "_T"] = d[c] * d.trump
    d["wp_T"] = d.wp * d.trump
    X = d[cols].to_numpy(float); y = d["change"].to_numpy(float); g = d["county"].to_numpy()
    X = X - pd.DataFrame(X).groupby(g).transform("mean").to_numpy(); y = y - pd.Series(y).groupby(g).transform("mean").to_numpy()
    keep = [j for j in range(X.shape[1]) if np.abs(X[:, j]).max() > 1e-12]
    X = X[:, keep]; names = [cols[j] for j in keep]
    bread = np.linalg.pinv(X.T @ X); beta = bread @ X.T @ y; u = y - X @ beta
    S = pd.DataFrame(X * u[:, None]).groupby(g).sum().to_numpy(); G, N, K = S.shape[0], len(y), X.shape[1] + 1
    V = bread @ (S.T @ S) @ bread * G / (G - 1) * (N - 1) / (N - K); se = np.sqrt(np.diag(V))
    out = pd.DataFrame({"term": names, "estimate": beta, "se": se, "t": beta / se, "p": [h.t_p(b / s, G - 1) for b, s in zip(beta, se)]})
    return out, dict(N=N, counties=G, within_R2=1 - (u @ u) / (y @ y), n_wpme=int(d.wp.sum()), n_me=int((1 - d.wp).sum()))


def shared(d):
    both = d.groupby("county").wp.agg(["min", "max"])
    return d[d.county.isin(both.index[(both["min"] == 0) & (both["max"] == 1)])].copy()


def main():
    o = pd.read_csv(h.A + "original_primary_county_fe/restaurants.csv", low_memory=False)
    f = pd.read_csv(h.ARCH + "frozen/restaurants.csv", low_memory=False)
    e = pd.read_csv(h.ARCH + "built/eggplant_mentions.csv").set_index("gmap_id")
    mb = pd.read_csv(h.ARCH + "built/symmetric_baba/me_baba.csv")
    fl = pd.DataFrame([x for p in glob.glob(CK + "review-*.json") for x in json.load(open(p))["dip_dates"]], columns=["gmap_id", "dish", "first_ms"])
    dips = set(fl.gmap_id)
    has_baba = set(f.loc[f.baba == 1, "gmap_id"]) | set(e.index[e.baba_check > 0]) | set(mb.loc[mb.eligible, "gmap_id"])
    has_dip = has_baba | set(e.index[(e[["kashk_bademjan", "mirza_ghasemi", "mutabbal", "borani_bademjan", "zaalouk"]] > 0).any(axis=1)])
    me20, menat = set(f.loc[f.me_original == 1, "gmap_id"]), set(f.loc[f.me_national == 1, "gmap_id"])
    ME = {"ME 20-category list, baba or other eggplant dip": me20 & has_dip, "ME 20-category list, baba": me20 & has_baba, "ME 20-category list, hummus or baba": me20,
          "ME national list, baba or other eggplant dip": menat & has_dip}
    print({k: len(v) for k, v in ME.items()}, "| WPME", len(dips))

    o["county"] = pd.to_numeric(o.county_fips, errors="coerce"); f["county"] = pd.to_numeric(f.county_fips, errors="coerce")
    f["trump"] = np.where(f.trump_share.notna(), (f.trump_share > 0.5).astype(float), np.nan)
    geo = pd.concat([o[["gmap_id", "county", "trump"]], f.loc[~f.gmap_id.isin(o.gmap_id), ["gmap_id", "county", "trump"]]]).dropna().drop_duplicates("gmap_id").set_index("gmap_id")
    at = pd.concat([pd.read_csv(h.A + p, low_memory=False) for p in ("full_pre_election_core/attribute_matching/restaurant_attributes.csv", "raw_wpme_cuisine_cues_2026_11_20/revised_cuisine_rules/restaurant_attributes.csv")]).drop_duplicates("gmap_id").set_index("gmap_id")
    tier = pd.to_numeric(at.price_tier, errors="coerce")
    attrs = pd.DataFrame({"price_two": (tier == 2).astype(float), "price_high": (tier >= 3).astype(float), "price_unknown": tier.isna().astype(float),
                          "service_unknown": (at.service_recorded != 1).astype(float), "alcohol_unknown": (at.offerings_recorded != 1).astype(float),
                          "dine_in_listed": (at.dine_in == 1).astype(float), "takeout_listed": (at.takeout == 1).astype(float), "delivery_listed": (at.delivery == 1).astype(float), "alcohol_listed": (at.alcohol == 1).astype(float)})

    ex_w = pd.read_csv(h.OUT + "reviews_exact_window_extract_eggplant.csv"); ex_t = pd.read_csv(h.OUT + "reviews_exact_window_extract_baba_both_v3.csv")
    outside = dips - set(f.gmap_id)
    extra = pd.DataFrame([x[:3] for p in glob.glob(CK + "ratings_112_days_per_side/review-*.json") for x in json.load(open(p))["ratings"] if x[0] in outside], columns=["gmap_id", "time", "rating"])
    rd = lambda p: pd.read_csv(h.A + p, usecols=["review_hash", "gmap_id", "time", "rating"]).drop_duplicates("review_hash")[["gmap_id", "time", "rating"]]
    p4, p6 = rd("original_primary_county_fe/individual_reviews.csv"), rd("raw_wpme_cuisine_cues_2026_11_20/six_week_raw_outcomes/individual_reviews.csv")
    turkish = ex_t[~ex_t.gmap_id.isin(set(o.gmap_id))]
    src = {"4 wk": pd.concat([p4, turkish]), "6 wk": pd.concat([p6[~p6.gmap_id.isin(dips)], ex_w, extra[~extra.gmap_id.isin(set(ex_w.gmap_id))], turkish])}
    hist_src = pd.concat([p4, turkish])
    hist = hist_src[hist_src.time.between(h.HIST[0], h.HIST[1] - 1)].groupby("gmap_id").rating.agg(hist_mean="mean", hist_n="size")

    def frame(m):
        m = m.join(geo, how="inner").join(hist, how="left").join(attrs, how="left")
        m["log_hist"] = np.log1p(m.hist_n.fillna(0)); m["hist_missing"] = m.hist_mean.isna().astype(float)
        for c in ("price_unknown", "service_unknown", "alcohol_unknown"):
            m[c] = m[c].fillna(1.0)
        return m.fillna({c: 0.0 for c in SNAPSHOT})

    # check: the constructed controls reproduce the Nov 18 all-controls estimate (+0.3343, p = .0256; direct +0.3896, p = .0090)
    arch = pd.read_csv(h.A + "original_primary_county_fe/restaurant_changes.csv", low_memory=False)
    arch = arch[(arch.event == "Ban") & arch.paired & arch.county_valid & arch.group_hummus_or_baba.isin(["WPME", "ME"])]
    a = frame(arch.set_index("gmap_id")[["change"]].assign(wp=(arch.group_hummus_or_baba.values == "WPME").astype(float)))
    a["hist_mean"] = a.hist_mean.fillna(4.6); a = shared(a)
    t1, _ = table(a[a.trump == 1], HISTORY + SNAPSHOT, "wp"); t2, _ = table(a, HISTORY + SNAPSHOT, "wp_T")
    print("CHECK Nov 18 all controls:", t1.set_index("term").loc["wp", ["estimate", "p"]].round(4).tolist(), t2.set_index("term").loc["wp_T", ["estimate", "p"]].round(4).tolist())

    rows, full = [], {}
    for window, key in (("4 wk", "4 wk (Dec 26-Jan 22 vs Jan 30-Feb 26)"), ("6 wk", "6 wk (Dec 16-Jan 26 vs Jan 27-Mar 9)")):
        m = frame(h.period_means(src[window], *h.WINDOWS[key]))
        for mname, mset in ME.items():
            d = m[m.index.isin(dips | mset)].copy(); d["wp"] = d.index.isin(dips).astype(float)
            d["hist_mean"] = d.hist_mean.fillna(d.hist_mean.median()); d = shared(d)
            for spec, controls in SPECS:
                for stratum, sub, target in (("Trump-majority", d[d.trump == 1], "wp"), ("Non-Trump", d[d.trump == 0], "wp"), ("Trump minus non-Trump", d, "wp_T")):
                    t, info = table(sub, controls, target); r = t.set_index("term").loc[target]
                    rows.append(dict(window=window, me=mname, spec=spec, stratum=stratum, estimate=r.estimate, se=r.se, p=r.p, **info))
                    full[(window, mname, spec, stratum)] = t
            if mname.startswith("ME 20-category list, baba or other"):
                print("PRE/POST MEANS", window, d.groupby(["trump", "wp"])[["mean_pre", "mean_post", "change"]].mean().round(3).reset_index().values.tolist())
    res = pd.DataFrame(rows); res.to_csv(h.OUT + "results_dishes_both_groups.csv", index=False)
    pd.concat([t.assign(window=k[0], me=k[1], spec=k[2], stratum=k[3]) for k, t in full.items()]).to_csv(h.OUT + "results_dishes_both_groups_all_coefficients.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300); pd.set_option("display.max_colwidth", 48)
    s = res.assign(estimate=res.estimate.round(3), se=res.se.round(3), p=res.p.round(4), within_R2=res.within_R2.round(4))
    print(s[s.me.str.startswith("ME 20-category list, baba or other")].drop(columns="me").to_string(index=False))
    print(s[~s.me.str.startswith("ME 20-category list, baba or other") & s.stratum.ne("Non-Trump") & s.spec.eq("County FE only")].drop(columns=["spec", "within_R2", "N"]).to_string(index=False))
    for st in ("Trump-majority", "Trump minus non-Trump"):
        print("FULL", st); print(full[("4 wk", "ME 20-category list, baba or other eggplant dip", "+ price, service, alcohol", st)].round(4).to_string(index=False))

if __name__ == "__main__":
    main()
