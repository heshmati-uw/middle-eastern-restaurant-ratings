"""Nov 18 Trump-majority split design with a baba ghanoush mention (any year) required in BOTH groups."""
import glob, os
import numpy as np, pandas as pd
import hybrid_any_year_baba_split_2026_12_04 as h

def main():
    o = pd.read_csv(h.A + "original_primary_county_fe/restaurants.csv", low_memory=False)
    f = pd.read_csv(h.ARCH + "frozen/restaurants.csv", low_memory=False)
    c = pd.read_csv(h.ARCH + "built/consistent_baba/classification.csv", low_memory=False)
    mb = pd.read_csv(h.ARCH + "built/symmetric_baba/me_baba.csv")
    print("classification columns:", c.columns.tolist(), len(c))
    flag = [x for x in c.columns if x in ("added", "wpme", "WP", "consistent", "wpme_consistent")]
    print({x: int(c[x].sum()) for x in flag if c[x].dtype != object})
    wp_orig = set(f.loc[f.wpme == 1, "gmap_id"])
    wp_cons = wp_orig | set(c.loc[c.newly_wpme.astype(bool) | c.previous_wpme.astype(bool), "gmap_id"])
    me_nat, me_org = set(f.loc[f.me_national == 1, "gmap_id"]), set(f.loc[f.me_original == 1, "gmap_id"])
    baba = set(mb.loc[mb.eligible, "gmap_id"]); archived = set(mb.loc[mb.archived_hits > 0, "gmap_id"])
    ME = {"ME national list with baba (consistent spelling)": me_nat & baba, "ME national list with baba (archived flag)": me_nat & archived,
          "ME 20-category list with baba (consistent spelling)": me_org & baba}
    WP = {"Baba any year, original flag": wp_orig, "Baba any year, broadened and consistent spelling (abstract sample)": wp_cons}
    print({k: len(v) for k, v in {**WP, **ME}.items()})
    for x in ("county", "trump"):
        pass
    o["county"] = pd.to_numeric(o.county_fips, errors="coerce"); f["county"] = pd.to_numeric(f.county_fips, errors="coerce")
    f["trump"] = np.where(f.trump_share.notna(), (f.trump_share > 0.5).astype(float), np.nan)
    geo_c = c.assign(county=pd.to_numeric(c.county_fips, errors="coerce"), trump=np.where(c.trump_share.notna(), (c.trump_share > 0.5).astype(float), np.nan))[["gmap_id", "county", "trump"]] if {"county_fips", "trump_share"} <= set(c.columns) else None
    parts = [o[["gmap_id", "county", "trump"]], f[["gmap_id", "county", "trump"]]] + ([geo_c] if geo_c is not None else [])
    geo = pd.concat(parts).dropna().drop_duplicates("gmap_id").set_index("gmap_id")
    ids = wp_cons | me_nat | me_org
    cache = h.OUT + "reviews_exact_window_extract_baba_both_v3.csv"
    if os.path.exists(cache):
        ex = pd.read_csv(cache)
    else:
        parts = []
        for path in sorted(glob.glob(h.ARCH + "built/reviews_exact/*.csv.gz")):
            r = pd.read_csv(path); parts.append(r[r.time_ms.between(h.HIST[0], h.ms("2017-03-10") - 1) & r.gmap_id.isin(ids)])
        ex = pd.concat(parts).drop_duplicates().rename(columns={"time_ms": "time"}); ex.to_csv(cache, index=False)
    extra = wp_cons - wp_orig
    print("added WPME:", len(extra), "| with any rating in the extract:", ex[ex.gmap_id.isin(extra)].gmap_id.nunique(), "| with county/vote:", len(extra & set(geo.index)))
    hist = ex[ex.time.between(h.HIST[0], h.HIST[1] - 1)].groupby("gmap_id").rating.agg(hist_mean="mean", hist_n="size")
    out = []
    for window, w in h.WINDOWS.items():
        m = h.period_means(ex, *w).join(geo, how="inner").join(hist, how="left")
        m["log_hist"] = np.log1p(m.hist_n.fillna(0)); m["hist_missing"] = m.hist_mean.isna().astype(float)
        for wname, wset in WP.items():
            for mname, mset in ME.items():
                d = m[m.index.isin(wset | mset)].copy(); d["wp"] = d.index.isin(wset).astype(float)
                d["hist_mean"] = d.hist_mean.fillna(d.hist_mean.median())
                for spec, controls in (("County FE only", ()), ("County FE + earlier rating and review count", ("hist_mean", "hist_missing", "log_hist"))):
                    for r in h.models(d, controls):
                        r.update(window=window[:4], wpme=wname, me=mname, spec=spec); out.append(r)
    res = pd.DataFrame(out)[["window", "wpme", "me", "spec", "stratum", "estimate", "se", "p", "low", "high", "n_wpme", "n_me", "counties"]]
    res.to_csv(h.OUT + "results_baba_both_groups.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); pd.set_option("display.max_colwidth", 44)
    s = res[res.spec.eq("County FE only")].assign(estimate=lambda x: x.estimate.round(3), se=lambda x: x.se.round(3), p=lambda x: x.p.round(4)).drop(columns=["low", "high", "spec"])
    print(s.to_string(index=False))
    k = res[res.spec.ne("County FE only") & res.stratum.ne("Non-Trump")]
    print("WITH EARLIER CONTROLS:"); print(k.assign(estimate=k.estimate.round(3), p=k.p.round(4))[["window", "wpme", "me", "stratum", "estimate", "p"]].to_string(index=False))

if __name__ == "__main__":
    main()
