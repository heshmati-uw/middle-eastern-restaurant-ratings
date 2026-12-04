"""Independent rebuild of the pooled election-window levels regression (Election to the Ban Is the Main Window).

Reads the per-shard checkpoints written by the December 3 raw scans (dish dates and ratings), rebuilds the
common cohort and the three pooled outcomes, and refits the stacked regression with its own estimator.
"""
import glob, json, math, os
import numpy as np, pandas as pd
import hybrid_any_year_baba_split_2026_12_04 as h

CK = h.A + "full_roster_eggplant_ban_2026_12_03/local_archive_checkpoints/"
REF = h.A + "full_roster_eggplant_ban_2026_12_03/pre_ban/election_through_ban_levels/"
OUT = h.A + "reproduce_election_to_post_ban_2026_12_04/"
BAN, ELECTION = h.ms("2017-01-27"), h.ms("2016-11-08")
ELIGIBLE = [(h.ms("2016-10-11"), ELECTION), (ELECTION, BAN), (BAN, h.ms("2017-03-10"))]
PANELS = [("A. Election to ban", h.ms("2017-01-27")), ("B. Through four weeks after ban", h.ms("2017-02-24")), ("C. Through six weeks after ban", h.ms("2017-03-10"))]


def f_p(F, d1, d2):
    return h.betai(d2 / 2, d1 / 2, d2 / (d2 + d1 * F))


def build():
    fl = pd.DataFrame([x for p in glob.glob(CK + "review-*.json") for x in json.load(open(p))["dip_dates"]], columns=["gmap_id", "dish", "first_ms"])
    folder = CK + "ratings_446_before_112_after/"
    targets = set(open(folder + "target_ids.txt").read().split())
    wp = set(fl.loc[fl.first_ms < BAN, "gmap_id"]) & targets
    ratings = pd.DataFrame([x[:3] for p in glob.glob(folder + "review-*.json") for x in json.load(open(p))["ratings"]], columns=["gmap_id", "time", "rating"]).drop_duplicates()
    el = pd.read_csv(h.ARCH + "inputs/medsl-countypres-2000-2016.csv", low_memory=False)
    el = el[el.year.eq(2016) & el.FIPS.notna()].copy()
    el["county_fips"] = el.FIPS.astype(int).astype(str).str.zfill(5).replace({"36000": "29095"})
    share = (el[el.candidate.eq("Donald Trump")].groupby("county_fips").candidatevotes.sum() / el.groupby("county_fips").candidatevotes.sum()).rename("trump_share").dropna()
    geo = pd.read_csv(h.A + "expanded_positioning/metadata_with_geography.csv", usecols=["gmap_id", "county_fips"], dtype={"county_fips": str})
    geo = geo[geo.gmap_id.isin(targets)].drop_duplicates("gmap_id").set_index("gmap_id")
    roster = pd.DataFrame({"gmap_id": sorted(targets)}).set_index("gmap_id").join(geo)
    roster["county_fips"] = roster.county_fips.str.split(".").str[0].str.zfill(5)
    missing = roster.index[roster.county_fips.isna()]
    for path, col in ((h.A + "original_primary_county_fe/restaurants.csv", "county_fips"), (h.ARCH + "frozen/restaurants.csv", "county_fips"), (h.ARCH + "built/county_fips.csv", "county_fips")):
        try:
            alt = pd.read_csv(path, low_memory=False, dtype={col: str}).drop_duplicates("gmap_id").set_index("gmap_id")[col].str.split(".").str[0].str.zfill(5)
            roster["county_fips"] = roster.county_fips.fillna(alt.reindex(roster.index))
        except Exception as error:
            print("no fallback from", path.split("/")[-2], type(error).__name__)
    # The four Tunisian listings below have valid coordinates and no stored county. The December 3 code assigns them by
    # point-in-polygon lookup against the Census file kept in Dropbox. Here the county is entered from the coordinates
    # (San Francisco, Hollywood, Uptown New Orleans, downtown Portland); the exact match to the saved estimates checks it.
    by_hand = {"0x80858094439acddf:0x698cf43d4c42b19c": "06075", "0x80c2bedc19375347:0x8606b3854c996d3b": "06037",
               "0x8620a5162e8420cd:0x9bbc6332b078babb": "22071", "0x54950a14173822c3:0xf87075e13e783204": "41051"}
    roster["county_fips"] = roster.county_fips.fillna(pd.Series(by_hand).reindex(roster.index))
    print("county missing in crosswalk:", len(missing), "| still missing after fallbacks:", int(roster.county_fips.isna().sum()))
    roster = roster.join(share, on="county_fips"); roster["WP"] = roster.index.isin(wp).astype(float)
    print("scan targets", len(targets), "| WPME", len(wp), "| ME", len(targets - wp), "| with county", int(roster.county_fips.notna().sum()), "| with vote share", int(roster.trump_share.notna().sum()), "| ratings", len(ratings))
    valid = roster[roster.trump_share.notna()]
    keep = set(valid.index)
    for a, b in ELIGIBLE:
        keep &= set(ratings.loc[ratings.time.between(a, b - 1), "gmap_id"])
    cohort = valid.loc[sorted(keep)]
    print("common cohort: WPME", int(cohort.WP.sum()), "| ME", int((1 - cohort.WP).sum()), "| counties", cohort.county_fips.nunique())
    rows = []
    for w, (name, stop) in enumerate(PANELS):
        r = ratings[ratings.time.between(ELECTION, stop - 1) & ratings.gmap_id.isin(keep)]
        c = r.groupby("gmap_id").rating.agg(y="mean", n="size").join(cohort)
        c["window"], c["panel"] = w, name; rows.append(c.reset_index()); print(name, "| reviews", len(r), "| restaurants", len(c))
    d = pd.concat(rows, ignore_index=True)
    d["Z"] = (d.trump_share - 0.40) / 0.10; d["lnn"] = np.log(d.n); d["WPZ"] = d.WP * d.Z
    return d


def fit(d):
    names, X = [], []
    for w in range(3):
        on = d.window.eq(w).to_numpy(float)
        for v in ("WP", "WPZ", "lnn"):
            names.append((w, v)); X.append(d[v].to_numpy(float) * on)
    X = np.column_stack(X); y = d.y.to_numpy(float)
    cell = (d.county_fips + "|" + d.window.astype(str)).to_numpy(); g = d.county_fips.to_numpy()
    Xd = X - pd.DataFrame(X).groupby(cell).transform("mean").to_numpy(); yd = y - pd.Series(y).groupby(cell).transform("mean").to_numpy()
    bread = np.linalg.inv(Xd.T @ Xd); beta = bread @ Xd.T @ yd; u = yd - Xd @ beta
    S = pd.DataFrame(Xd * u[:, None]).groupby(g).sum().to_numpy()
    G, N, K, nfe = S.shape[0], len(y), X.shape[1], len(set(cell))
    V = bread @ (S.T @ S) @ bread * G / (G - 1) * (N - 1) / (N - K - nfe)
    info = dict(N=N, counties=G, fe_levels=nfe, within_R2=1 - (u @ u) / (yd @ yd), R2=1 - (u @ u) / ((y - y.mean()) @ (y - y.mean())))
    return names, beta, V, info


def lin(names, beta, V, weights, df):
    a = np.array([weights.get(k, 0.0) for k in names]); est = a @ beta; se = math.sqrt(a @ V @ a); c = h.t_crit(df)
    return dict(estimate=est, se=se, t=est / se, p=h.t_p(est / se, df), low=est - c * se, high=est + c * se)


def main():
    d = build(); d.drop(columns=["gmap_id"]).to_csv(OUT + "restaurant_window_rows_no_ids.csv", index=False)
    names, beta, V, info = fit(d); df = info["counties"] - 1
    label = {"WP": "WPME (gap at 40% Trump share)", "WPZ": "WPME x Trump share (per 10 pts)", "lnn": "log(review count)"}
    out = []
    for w, (panel, _) in enumerate(PANELS):
        sub = d[d.window.eq(w)]
        for v in ("WP", "WPZ", "lnn"):
            out.append(dict(panel=panel, term=label[v], **lin(names, beta, V, {(w, v): 1}, df), restaurants=len(sub), wpme=int(sub.WP.sum()), me=int((1 - sub.WP).sum()), reviews=int(sub.n.sum())))
    res = pd.DataFrame(out); res.to_csv(OUT + "full_regression_results.csv", index=False)
    tests = [dict(test=f"{PANELS[a][0][0]} minus {PANELS[b][0][0]}", **lin(names, beta, V, {(a, "WPZ"): 1, (b, "WPZ"): -1}, df)) for a, b in ((1, 0), (2, 0), (2, 1))]
    R = np.array([[1.0 if k == (1, "WPZ") else -1.0 if k == (0, "WPZ") else 0.0 for k in names], [1.0 if k == (2, "WPZ") else -1.0 if k == (0, "WPZ") else 0.0 for k in names]])
    F = (R @ beta) @ np.linalg.inv(R @ V @ R.T) @ (R @ beta) / 2
    gaps = [dict(panel=PANELS[w][0], trump_share=s, **lin(names, beta, V, {(w, "WP"): 1, (w, "WPZ"): (s - 40) / 10}, df)) for w in range(3) for s in (20, 30, 40, 50, 60, 70)]
    pd.DataFrame(tests).to_csv(OUT + "endpoint_tests.csv", index=False); pd.DataFrame(gaps).to_csv(OUT + "fitted_gaps_by_trump_share.csv", index=False)
    pd.set_option("display.width", 220); pd.set_option("display.max_columns", 30); pd.set_option("display.float_format", lambda v: f"{v:.6f}")
    print(info)
    print(res.drop(columns=["restaurants"]).to_string(index=False))
    print(pd.DataFrame(tests).to_string(index=False)); print("joint equality F", round(F, 4), "p", round(f_p(F, 2, df), 6))
    print(pd.DataFrame(gaps)[["panel", "trump_share", "estimate", "se", "p"]].to_string(index=False))
    print("group means by window:"); print(d.groupby(["panel", "WP"]).agg(mean_rating=("y", "mean"), mean_reviews=("n", "mean"), restaurants=("y", "size")).reset_index().to_string(index=False))
    print(pd.read_csv(REF + "election_to_post_ban_common_adjusted_ratings.csv").head(3).to_string())
    ref = pd.read_csv(REF + "election_to_post_ban_common_models.csv")
    mine = res[res.term.str.startswith("WPME x")].reset_index(drop=True)
    print("MATCH to saved models: max abs diff estimate", float((mine.estimate - ref.est).abs().max()), "| se", float((mine.se - ref.se).abs().max()), "| p", float((mine.p - ref.p).abs().max()))
    figure(d, names, beta, mine)
    return d, names, beta, V, info


def figure(d, names, beta, slopes):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    edges = np.array([0, .2, .3, .4, .5, .6, 1.0000001]); d = d.copy(); d["bin"] = np.digitize(d.trump_share, edges) - 1
    first = d[d.window.eq(0)]; anchor = first.groupby("bin").trump_share.mean().to_numpy(); zb = (anchor - .4) / .1; ref_lnn = d.lnn.mean()
    X = np.column_stack([d[v].to_numpy(float) * d.window.eq(w).to_numpy(float) for w in range(3) for v in ("WP", "WPZ", "lnn")]); y = d.y.to_numpy(float)
    cell = (d.county_fips + "|" + d.window.astype(str)).to_numpy()
    Xd = X - pd.DataFrame(X).groupby(cell).transform("mean").to_numpy(); yd = y - pd.Series(y).groupby(cell).transform("mean").to_numpy()
    counties = sorted(d.county_fips.unique()); pos = {c: i for i, c in enumerate(counties)}; ci = d.county_fips.map(pos).to_numpy(); C = len(counties)
    A = np.zeros((C, 9, 9)); np.add.at(A, ci, Xd[:, :, None] * Xd[:, None, :]); b = np.zeros((C, 9)); np.add.at(b, ci, Xd * yd[:, None])
    stats = np.zeros((C, 3, 5))  # per county and window: n, sum y, sum WP, sum WPZ, sum lnn
    np.add.at(stats, (ci, d.window.to_numpy()), np.column_stack([np.ones(len(d)), y, d.WP, d.WPZ, d.lnn]))
    cbin = d.groupby("county_fips").bin.first().reindex(counties).to_numpy()

    def predict(m):
        coef = np.linalg.solve(np.tensordot(m, A, 1), m @ b).reshape(3, 3); out = np.full((3, 6, 2), np.nan)
        for k in range(6):
            tot = np.tensordot(m * (cbin == k), stats, 1)
            for w in range(3):
                n, sy, swp, swpz, sl = tot[w]
                for g in (0, 1):
                    out[w, k, g] = sy / n + coef[w, 0] * (g - swp / n) + coef[w, 1] * (g * zb[k] - swpz / n) + coef[w, 2] * (ref_lnn - sl / n)
        return out

    point = predict(np.ones(C)); rng = np.random.default_rng(20261203); draws = np.empty((4000, 3, 6, 2))
    members = [np.flatnonzero(cbin == k) for k in range(6)]
    for i in range(4000):
        m = np.zeros(C)
        for idx in members:
            np.add.at(m, rng.choice(idx, size=len(idx), replace=True), 1)
        draws[i] = predict(m)
    low, high = np.percentile(draws, [2.5, 97.5], axis=0)
    rows = [dict(period=w, group="WPME" if g else "ME", bin=k, vote_share_pct=100 * anchor[k], adjusted_rating=point[w, k, g], low=low[w, k, g], high=high[w, k, g]) for w in range(3) for k in range(6) for g in (1, 0)]
    mine = pd.DataFrame(rows); mine.to_csv(OUT + "adjusted_ratings.csv", index=False)
    saved = pd.read_csv(REF + "election_to_post_ban_common_adjusted_ratings.csv").merge(mine, on=["period", "group", "bin"], suffixes=("_saved", ""))
    print("anchors", np.round(100 * anchor, 3).tolist(), "| reference log reviews", ref_lnn, "| rows matched", len(saved))
    print("MATCH to saved adjusted ratings: max abs diff point", float((saved.adjusted_rating - saved.adjusted_rating_saved).abs().max()), "| band low", float((saved.low - saved.low_saved).abs().max()), "| band high", float((saved.high - saved.high_saved).abs().max()))
    titles = ["A. Election to the ban\nNov 8, 2016 to Jan 26, 2017", "B. Through four weeks after the ban\nNov 8, 2016 to Feb 23, 2017", "C. Through six weeks after the ban\nNov 8, 2016 to Mar 9, 2017"]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), sharey=True)
    for w, ax in enumerate(axes):
        for g, color, style, name in ((1, "#1f5fa8", "-", "WPME"), (0, "#7a1f3d", "--", "ME")):
            ax.fill_between(100 * anchor, low[w, :, g], high[w, :, g], color=color, alpha=.13, linewidth=0)
            ax.plot(100 * anchor, point[w, :, g], style, color=color, marker="o", markersize=4, linewidth=1.8, label=name)
        r = slopes.iloc[w]
        ax.set_title(titles[w], fontsize=10, loc="left"); ax.set_xlabel("2016 county Trump vote share (%)")
        ax.text(.03, .04, f"WPME x Trump share: {r.estimate:+.3f} per 10 pts (p = {r.p:.3f})", transform=ax.transAxes, fontsize=9)
        ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", alpha=.25)
    axes[0].set_ylabel("Adjusted mean rating (stars)"); axes[0].legend(frameon=False, loc="upper left")
    fig.tight_layout(); fig.savefig(OUT + "election_to_post_ban_common_vote_share_rebuilt.png", dpi=200)


if __name__ == "__main__":
    main()
