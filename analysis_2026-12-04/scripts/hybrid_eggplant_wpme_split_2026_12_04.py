"""Nov 18 Trump-majority split design. WPME needs baba or another eggplant dip (Dec 3 full-roster scan); ME has no food screen."""
import glob, json, os
import numpy as np, pandas as pd
import hybrid_any_year_baba_split_2026_12_04 as h

CK = h.A + "full_roster_eggplant_ban_2026_12_03/local_archive_checkpoints/"
BAN = h.ms("2017-01-27")

def main():
    o = pd.read_csv(h.A + "original_primary_county_fe/restaurants.csv", low_memory=False)
    f = pd.read_csv(h.ARCH + "frozen/restaurants.csv", low_memory=False)
    fl = pd.DataFrame([x for p in glob.glob(CK + "review-*.json") for x in json.load(open(p))["dip_dates"]], columns=["gmap_id", "dish", "first_ms"])
    top = set(open(CK + "target_ids.txt").read().split())
    baba = set(fl[fl.dish.eq("baba ghanoush")].gmap_id); dips = set(fl.gmap_id); pre = set(fl[fl.first_ms < BAN].gmap_id)
    pre_baba = set(fl[fl.dish.eq("baba ghanoush") & (fl.first_ms < BAN)].gmap_id)
    me20 = set(o.loc[o.group_legacy_baba == "ME", "gmap_id"])
    WP = {"Baba, any year": baba, "Baba or other eggplant dip, any year": dips, "Other eggplant dip only (no baba)": dips - baba,
          "Baba before the ban": pre_baba, "Baba or other eggplant dip before the ban": pre}
    ME = {"ME 20-category list, no food screen": me20, "ME list without Halal/Kebab/Shawarma, no food screen": me20 & (top - set(o[o.primary_category.str.casefold().eq("mediterranean restaurant")].gmap_id))}
    print({k: len(v) for k, v in {**WP, **ME}.items()})
    geo = o.assign(county=pd.to_numeric(o.county_fips, errors="coerce"))[["gmap_id", "county", "trump"]].dropna().set_index("gmap_id")
    cache = h.OUT + "reviews_exact_window_extract_eggplant.csv"
    if os.path.exists(cache):
        ex = pd.read_csv(cache)
    else:
        parts = []
        for path in sorted(glob.glob(h.ARCH + "built/reviews_exact/*.csv.gz")):
            r = pd.read_csv(path); parts.append(r[r.time_ms.between(h.HIST[0], h.ms("2017-03-10") - 1) & r.gmap_id.isin(dips)])
        ex = pd.concat(parts).drop_duplicates().rename(columns={"time_ms": "time"}); ex.to_csv(cache, index=False)
    outside = dips - set(f.gmap_id)
    extra = pd.DataFrame([x[:3] for p in glob.glob(CK + "ratings_112_days_per_side/review-*.json") for x in json.load(open(p))["ratings"] if x[0] in outside], columns=["gmap_id", "time", "rating"])
    p4 = pd.read_csv(h.A + "original_primary_county_fe/individual_reviews.csv", usecols=["review_hash", "gmap_id", "time", "rating"]).drop_duplicates("review_hash")[["gmap_id", "time", "rating"]]
    p6 = pd.read_csv(h.A + "raw_wpme_cuisine_cues_2026_11_20/six_week_raw_outcomes/individual_reviews.csv", usecols=["review_hash", "gmap_id", "time", "rating"]).drop_duplicates("review_hash")[["gmap_id", "time", "rating"]]
    six = pd.concat([p6[p6.gmap_id.isin(me20)], ex, extra[~extra.gmap_id.isin(set(ex.gmap_id))]])
    print("WPME outside the Nov 23 frame:", len(outside), "| of these with 6-wk ratings recovered:", extra.gmap_id.nunique())
    a = h.period_means(p4[p4.gmap_id.isin(dips)], *h.WINDOWS["4 wk (Dec 26-Jan 22 vs Jan 30-Feb 26)"]); b = h.period_means(six[six.gmap_id.isin(dips)], *h.WINDOWS["4 wk (Dec 26-Jan 22 vs Jan 30-Feb 26)"])
    j = a.join(b, lsuffix="_a", rsuffix="_b", how="outer")
    print("CHECK 4-wk WPME changes, Nov 18 extraction vs exact extract: both", int(j[["change_a", "change_b"]].notna().all(axis=1).sum()), "| only Nov 18", int((j.change_a.notna() & j.change_b.isna()).sum()), "| only exact", int((j.change_a.isna() & j.change_b.notna()).sum()), "| max abs diff", round((j.change_a - j.change_b).abs().max(), 6))
    hist = p4[p4.time.between(h.HIST[0], h.HIST[1] - 1)].groupby("gmap_id").rating.agg(hist_mean="mean", hist_n="size")
    out = []
    for window, w in h.WINDOWS.items():
        m = h.period_means(p4 if window.startswith("4") else six, *w).join(geo, how="inner").join(hist, how="left")
        m["log_hist"] = np.log1p(m.hist_n.fillna(0)); m["hist_missing"] = m.hist_mean.isna().astype(float)
        for wname, wset in WP.items():
            for mname, mset in ME.items():
                d = m[m.index.isin(wset | mset)].copy(); d["wp"] = d.index.isin(wset).astype(float)
                d["hist_mean"] = d.hist_mean.fillna(d.hist_mean.median())
                for spec, controls in (("County FE only", ()), ("County FE + earlier rating and review count", ("hist_mean", "hist_missing", "log_hist"))):
                    for r in h.models(d, controls):
                        r.update(window=window[:4], wpme=wname, me=mname, spec=spec); out.append(r)
    res = pd.DataFrame(out)[["window", "wpme", "me", "spec", "stratum", "estimate", "se", "p", "low", "high", "n_wpme", "n_me", "counties"]]
    res.to_csv(h.OUT + "results_eggplant_wpme_only.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); pd.set_option("display.max_colwidth", 44)
    s = res.assign(estimate=res.estimate.round(3), se=res.se.round(3), p=res.p.round(4)).drop(columns=["low", "high"])
    s["me"] = s.me.str.replace(", no food screen", "").str.replace("ME list without Halal/Kebab/Shawarma", "ME no HKS").str.replace("ME 20-category list", "ME20")
    print(s[s.spec.eq("County FE only") & s.stratum.ne("Non-Trump")].drop(columns="spec").to_string(index=False))
    k = s[s.spec.ne("County FE only") & s.stratum.ne("Non-Trump") & s.wpme.str.startswith("Baba or other eggplant dip")]
    print("WITH EARLIER CONTROLS"); print(k[["window", "wpme", "me", "stratum", "estimate", "p"]].to_string(index=False))

if __name__ == "__main__":
    main()
