"""Nov 18 Trump-majority split design with the Nov 23 WPME rule (Mediterranean-first, baba in any year).

Restaurant-level post-minus-pre mean rating change, county FE on counties holding both groups,
equal restaurant weights, county-clustered CR1 (K = non-FE coefficients + 1, t df = counties - 1).
"""
import glob, math, os
import numpy as np, pandas as pd

BASE = os.path.expanduser("~/mnt/middleeastern-yelp")
A = BASE + "/analysis_clean/"
ARCH = BASE + "/archival_followups_repo/archival_analysis_final_2026-11-23/"
OUT = A + "hybrid_any_year_baba_split_2026_12_04/"
ms = lambda s: int(pd.Timestamp(s).value // 10**6)
WINDOWS = {"4 wk (Dec 26-Jan 22 vs Jan 30-Feb 26)": (ms("2016-12-26"), ms("2017-01-23"), ms("2017-01-30"), ms("2017-02-27")),
           "6 wk (Dec 16-Jan 26 vs Jan 27-Mar 9)": (ms("2016-12-16"), ms("2017-01-27"), ms("2017-01-27"), ms("2017-03-10"))}
HIST = (ms("2016-10-10"), ms("2016-11-07"))


def betacf(a, b, x):
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > 1e-300 else 1e-300); h = d
    for m in range(1, 400):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d; d = 1 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1 + aa / c; c = c if abs(c) > 1e-300 else 1e-300; h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d; d = 1 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1 + aa / c; c = c if abs(c) > 1e-300 else 1e-300
        de = d * c; h *= de
        if abs(de - 1) < 1e-14: break
    return h


def betai(a, b, x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    return bt * betacf(a, b, x) / a if x < (a + 1) / (a + b + 2) else 1 - bt * betacf(b, a, 1 - x) / b


def t_p(t, df):
    return betai(df / 2, 0.5, df / (df + t * t))


def t_crit(df):
    lo, hi = 0.0, 50.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_p(mid, df) > 0.05 else (lo, mid)
    return lo


def fit(d, cols, target):
    d = d.copy()
    X = d[cols].to_numpy(float); y = d["change"].to_numpy(float)
    g = d["county"].to_numpy()
    for arr in (X, y[:, None]):
        arr -= pd.DataFrame(arr).groupby(g).transform("mean").to_numpy()
    keep = [j for j in range(X.shape[1]) if np.abs(X[:, j]).max() > 1e-12]
    X = X[:, keep]; names = [cols[j] for j in keep]
    bread = np.linalg.pinv(X.T @ X); beta = bread @ X.T @ y; u = y - X @ beta
    S = pd.DataFrame(X * u[:, None]).groupby(g).sum().to_numpy()
    G, N, K = S.shape[0], len(y), X.shape[1] + 1
    V = bread @ (S.T @ S) @ bread * G / (G - 1) * (N - 1) / (N - K)
    j = names.index(target); se = math.sqrt(V[j, j]); df = G - 1
    return dict(estimate=beta[j], se=se, p=t_p(beta[j] / se, df), low=beta[j] - t_crit(df) * se,
                high=beta[j] + t_crit(df) * se, counties=G, restaurants=N)


def models(d, controls=()):
    """d: one row per paired restaurant with change, county, trump (0/1), wp (0/1) and controls."""
    both = d.groupby("county").wp.agg(["min", "max"])
    d = d[d.county.isin(both.index[(both["min"] == 0) & (both["max"] == 1)])].copy()
    rows = []
    for name, sub in (("Trump-majority", d[d.trump == 1]), ("Non-Trump", d[d.trump == 0])):
        if sub.county.nunique() < 2:
            continue
        r = fit(sub, ["wp", *controls], "wp"); r.update(stratum=name, n_wpme=int(sub.wp.sum()), n_me=int((1 - sub.wp).sum())); rows.append(r)
    if len(rows) < 2:
        return rows
    d["wp_T"] = d.wp * d.trump
    extra = []
    for c in controls:
        d[c + "_T"] = d[c] * d.trump; extra.append(c + "_T")
    r = fit(d, ["wp", "wp_T", *controls, *extra], "wp_T"); r.update(stratum="Trump minus non-Trump", n_wpme=int(d.wp.sum()), n_me=int((1 - d.wp).sum())); rows.append(r)
    return rows


def period_means(rev, pre0, pre1, post0, post1):
    pre = rev[rev.time.between(pre0, pre1 - 1)].groupby("gmap_id").rating.agg(["mean", "size"])
    post = rev[rev.time.between(post0, post1 - 1)].groupby("gmap_id").rating.agg(["mean", "size"])
    m = pre.join(post, lsuffix="_pre", rsuffix="_post", how="inner")
    m["change"] = m.mean_post - m.mean_pre
    return m


def main():
    o = pd.read_csv(A + "original_primary_county_fe/restaurants.csv", low_memory=False)
    f = pd.read_csv(ARCH + "frozen/restaurants.csv", low_memory=False, dtype={"county_fips": str})
    o["county"] = pd.to_numeric(o.county_fips, errors="coerce"); f["county"] = pd.to_numeric(f.county_fips, errors="coerce")
    f["trump"] = np.where(f.trump_share.notna(), (f.trump_share > 0.5).astype(float), np.nan)
    geo = pd.concat([o[["gmap_id", "county", "trump"]], f.loc[~f.gmap_id.isin(o.gmap_id), ["gmap_id", "county", "trump"]]]).dropna().drop_duplicates("gmap_id").set_index("gmap_id")
    chk = o.merge(f[["gmap_id", "county", "trump"]], on="gmap_id", suffixes=("", "_f")).dropna(subset=["county", "county_f"])
    print("county agreement, Nov 18 frame vs frozen:", round((chk.county == chk.county_f).mean(), 4), "| Trump agreement:", round((chk.trump == chk.trump_f).mean(), 4), "| n", len(chk))

    wp_any = set(f.loc[f.wpme == 1, "gmap_id"]); wp_legacy = set(o.loc[o.group_legacy_baba == "WPME", "gmap_id"])
    ME = {"ME 20-category list, no food screen (Nov 18)": set(o.loc[o.group_legacy_baba == "ME", "gmap_id"]),
          "ME 20-category list within hummus/baba frame (Nov 23 original)": set(f.loc[f.me_original == 1, "gmap_id"]),
          "ME national list within hummus/baba frame (Nov 23 main)": set(f.loc[f.me_national == 1, "gmap_id"])}
    WP = {"Any-year baba (all 1,737)": wp_any, "Legacy flag subset (1,299)": wp_legacy, "Added by any-year rule (438)": wp_any - wp_legacy}

    # ---- ratings -------------------------------------------------------------------------------
    cache = OUT + "reviews_exact_window_extract.csv"
    frame_ids = wp_any | ME["ME national list within hummus/baba frame (Nov 23 main)"] | ME["ME 20-category list within hummus/baba frame (Nov 23 original)"]
    if os.path.exists(cache):
        ex = pd.read_csv(cache)
    else:
        parts = []
        for path in sorted(glob.glob(ARCH + "built/reviews_exact/*.csv.gz")):
            r = pd.read_csv(path)
            parts.append(r[r.time_ms.between(HIST[0], ms("2017-03-10") - 1) & r.gmap_id.isin(frame_ids)])
        ex = pd.concat(parts).drop_duplicates().rename(columns={"time_ms": "time"}); ex.to_csv(cache, index=False)
    p4 = pd.read_csv(A + "original_primary_county_fe/individual_reviews.csv", usecols=["review_hash", "gmap_id", "time", "rating"]).drop_duplicates("review_hash")
    p6 = pd.read_csv(A + "raw_wpme_cuisine_cues_2026_11_20/six_week_raw_outcomes/individual_reviews.csv", usecols=["review_hash", "gmap_id", "time", "rating"]).drop_duplicates("review_hash")
    six_targets = set(open(A + "raw_wpme_cuisine_cues_2026_11_20/six_week_raw_outcomes/target_ids.txt").read().split())
    in_ex = set(frame_ids)

    def reviews(window):
        """Nov 18 raw extraction where it covers the restaurant, the exact extract otherwise."""
        if window.startswith("4"):
            base, covered = p4, set(o.gmap_id)
        else:
            base, covered = p6, six_targets
        return pd.concat([base[base.gmap_id.isin(covered)][["gmap_id", "time", "rating"]], ex[~ex.gmap_id.isin(covered)][["gmap_id", "time", "rating"]]])

    # ---- checks --------------------------------------------------------------------------------
    arch = pd.read_csv(A + "original_primary_county_fe/restaurant_changes.csv", low_memory=False)
    arch = arch[(arch.event == "Ban") & arch.paired & arch.county_valid]
    for col, label in (("group_hummus_or_baba", "hummus or baba"), ("group_legacy_baba", "legacy baba")):
        d = arch[arch[col].isin(["WPME", "ME"])].assign(wp=lambda x: (x[col] == "WPME").astype(float), county=lambda x: x.county_fips)
        print("CHECK archived", label, [(r["stratum"], round(r["estimate"], 4), round(r["se"], 4), round(r["p"], 4), r["n_wpme"], r["n_me"], r["counties"]) for r in models(d)])
    for window, w in WINDOWS.items():
        a = period_means(reviews(window), *w); b = period_means(ex, *w)
        both = a.join(b, lsuffix="_a", rsuffix="_b", how="inner")
        print("CHECK sources agree,", window, "| restaurants in both", len(both), "| max abs diff in change", round((both.change_a - both.change_b).abs().max(), 6), "| share identical", round(((both.change_a - both.change_b).abs() < 1e-9).mean(), 4))

    # ---- estimates -----------------------------------------------------------------------------
    hist_all = pd.concat([p4[["gmap_id", "time", "rating"]], ex[~ex.gmap_id.isin(set(o.gmap_id))][["gmap_id", "time", "rating"]]])
    hist = hist_all[hist_all.time.between(HIST[0], HIST[1] - 1)].groupby("gmap_id").rating.agg(hist_mean="mean", hist_n="size")
    out = []
    for window, w in WINDOWS.items():
        m = period_means(reviews(window), *w).join(geo, how="inner").join(hist, how="left")
        m["hist_n"] = m.hist_n.fillna(0); m["log_hist"] = np.log1p(m.hist_n); m["hist_missing"] = m.hist_mean.isna().astype(float)
        for wname, wset in WP.items():
            for mname, mset in ME.items():
                d = m[m.index.isin(wset | mset)].copy(); d["wp"] = d.index.isin(wset).astype(float)
                if wname != "Any-year baba (all 1,737)" and not mname.startswith("ME 20-category list, no"):
                    continue
                d["hist_mean"] = d.hist_mean.fillna(d.hist_mean.median())
                for spec, controls in (("County FE only", ()), ("County FE + earlier rating and review count", ("hist_mean", "hist_missing", "log_hist"))):
                    for r in models(d, controls):
                        r.update(window=window, wpme=wname, me=mname, spec=spec); out.append(r)
    res = pd.DataFrame(out)[["window", "wpme", "me", "spec", "stratum", "estimate", "se", "p", "low", "high", "n_wpme", "n_me", "counties", "restaurants"]]
    res.to_csv(OUT + "results.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); pd.set_option("display.max_colwidth", 46)
    show = res.assign(estimate=res.estimate.round(3), se=res.se.round(3), p=res.p.round(4)).drop(columns=["low", "high", "restaurants"])
    show["me"] = show.me.str.replace("ME 20-category list", "ME20").str.replace("within hummus/baba frame", "in frame")
    print(show.to_string(index=False))


if __name__ == "__main__":
    main()
