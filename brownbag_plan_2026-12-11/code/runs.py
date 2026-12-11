"""Brown-bag follow-up runs that the repo files allow, in the order of PLAN.md.

Run from this folder: python3 -I code/runs.py
Inputs: ../updated_analysis_2026-12-08/model_inputs (restaurant-level pre/post means),
MEDSL county returns, and the November 23 frozen county covariates.
Outputs: results/*.csv. No review text, reviewer IDs or business names are read or written.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa

GROUPS = ["ME", "WPME", "MED"]
SHARES = [0.20, 0.35, 0.50, 0.65]
out = {}


def save(name, df):
    df.to_csv(OUT / f"{name}.csv", index=False)
    out[name] = df


def holm(p):
    p = np.asarray(p, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    m = len(p)
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p[i]))
        adj[i] = running
    return adj


# ---------- 0. Reproduce December 8 ----------
d2 = ratings(("ME", "WPME"))
X = np.column_stack([np.ones(len(d2)), d2.wpme, d2.vote10, d2.dlog_n, d2.wpme * d2.vote10])
base = ols_cluster(d2.change, X, d2.county, ["Intercept", "WPME at 40%", "Trump10 (ME slope)", "Change in log review count", "WPME x Trump10"])
t0 = table(base)
arch = pd.read_csv(DEC08 / "results/baseline/122_day_two_group_rating_regression_no_county_fe.csv")
assert np.allclose(t0.estimate.values, arch.estimate.values, atol=1e-10)
assert np.allclose(t0.se.values, arch.se.values, atol=1e-10)
assert np.allclose(t0.p.values, arch.p.values, atol=1e-8)
save("00_reproduce_dec08", t0)

d3 = ratings(GROUPS)


def group_slope_fit(d, outcome, control=True):
    cols, names = [], []
    for g in GROUPS:
        cols.append(d[g.lower()]); names.append(f"{g} at 40%")
    for g in GROUPS:
        cols.append(d[g.lower()] * d.vote10); names.append(f"{g} slope per 10 pts")
    if control:
        cols.append(d.dlog_n); names.append("Change in log review count")
    return ols_cluster(d[outcome], np.column_stack(cols), d.county, names)


def slopes_and_fitted(fit, label):
    rows = [contrast(fit, {f"{g} slope per 10 pts": 1}, f"{g} slope per 10 pts") for g in GROUPS]
    rows += [contrast(fit, {"WPME slope per 10 pts": 1, "ME slope per 10 pts": -1}, "WPME - ME slope"),
             contrast(fit, {"MED slope per 10 pts": 1, "ME slope per 10 pts": -1}, "MED - ME slope"),
             contrast(fit, {"WPME slope per 10 pts": 1, "MED slope per 10 pts": -1}, "WPME - MED slope")]
    for s in SHARES:
        v = (s - 0.4) * 10
        for g in GROUPS:
            rows.append(contrast(fit, {f"{g} at 40%": 1, f"{g} slope per 10 pts": v}, f"{g} fitted change at {int(s*100)}%"))
        rows.append(contrast(fit, {"WPME at 40%": 1, "WPME slope per 10 pts": v, "ME at 40%": -1, "ME slope per 10 pts": -v},
                             f"WPME - ME at {int(s*100)}%"))
    t = pd.DataFrame(rows)
    t.insert(0, "model", label)
    return t


# ---------- A1 / B2. Group-specific slopes, three groups ----------
a1 = group_slope_fit(d3, "change")
t = slopes_and_fitted(a1, "A1 rating change, volume control")
t["p_holm_group_slopes"] = np.nan
idx = t.term.isin([f"{g} slope per 10 pts" for g in GROUPS])
t.loc[idx, "p_holm_group_slopes"] = holm(t.loc[idx, "p"])
save("A1_B2_group_slopes", t)

# Sample counts and Trump-share spread by group
desc = d3.groupby("group").agg(restaurants=("change", "size"), counties=("county", "nunique"),
                               mean_change=("change", "mean"), mean_trump=("share", "mean"),
                               sd_trump=("share", "std")).reindex(GROUPS).reset_index()
save("A1_sample_by_group", desc)

# ---------- A3. Trump-share quartiles ----------
qcuts = np.quantile(d3.share, [0.25, 0.5, 0.75])
d3["quartile"] = np.searchsorted(qcuts, d3.share, side="right") + 1
rows = []
for control in (False, True):
    cols, names = [], []
    for g in GROUPS:
        for q in range(1, 5):
            cols.append(d3[g.lower()] * (d3.quartile == q)); names.append(f"{g} Q{q}")
    if control:
        cols.append(d3.dlog_n); names.append("Change in log review count")
    f = ols_cluster(d3.change, np.column_stack(cols), d3.county, names)
    lab = "volume control" if control else "raw means"
    for q in range(1, 5):
        lo = qcuts[q - 2] if q > 1 else d3.share.min()
        hi = qcuts[q - 1] if q < 4 else d3.share.max()
        for g in GROUPS:
            r = contrast(f, {f"{g} Q{q}": 1}, f"{g} Q{q}")
            r.update(n_group=int(((d3.quartile == q) & (d3.group == g)).sum()))
            rows.append(r)
        r = contrast(f, {f"WPME Q{q}": 1, f"ME Q{q}": -1}, f"WPME - ME Q{q}")
        r.update(n_group=np.nan); rows.append(r)
        for rr in rows[-4:]:
            rr.update(spec=lab, quartile=q, trump_low=round(lo, 3), trump_high=round(hi, 3))
save("A3_quartiles", pd.DataFrame(rows)[["spec", "quartile", "trump_low", "trump_high", "term", "estimate", "se", "low", "high", "p", "n_group", "n", "counties"]])

# ---------- A4. County and state fixed effects (two groups) ----------
rows = []
Xc = np.column_stack([d2.wpme, d2.dlog_n, d2.wpme * d2.vote10])
fc = ols_cluster(d2.change, Xc, d2.county, ["WPME at 40%", "Change in log review count", "WPME x Trump10"], fe=d2.county)
both = d2.groupby("county").wpme.agg(lambda s: s.nunique() == 2).sum()
for r in table(fc).to_dict("records"):
    r.update(model="county FE", counties_with_both_groups=int(both)); rows.append(r)
state = d2.county // 1000
Xs = np.column_stack([d2.wpme, d2.vote10, d2.dlog_n, d2.wpme * d2.vote10])
fs = ols_cluster(d2.change, Xs, d2.county, ["WPME at 40%", "Trump10 (ME slope)", "Change in log review count", "WPME x Trump10"], fe=state)
for r in table(fs).to_dict("records"):
    r.update(model="state FE", counties_with_both_groups=int(both)); rows.append(r)
save("A4_fixed_effects", pd.DataFrame(rows)[["model", "term", "estimate", "se", "low", "high", "p", "n", "counties", "counties_with_both_groups"]])

# ---------- C1. Review volume as outcome ----------
c1 = group_slope_fit(d3, "dlog_n", control=False)
save("C1_volume_outcome", slopes_and_fitted(c1, "C1 change in log review count"))

# ---------- K8. December 8 model without volume control ----------
X = np.column_stack([np.ones(len(d2)), d2.wpme, d2.vote10, d2.wpme * d2.vote10])
k8 = ols_cluster(d2.change, X, d2.county, ["Intercept", "WPME at 40%", "Trump10 (ME slope)", "WPME x Trump10"])
k8t = table(k8); k8t.insert(0, "model", "K8 two groups, no volume control")
k8b = slopes_and_fitted(group_slope_fit(d3, "change", control=False), "K8 three groups, no volume control")
save("K8_no_volume_control", pd.concat([k8t, k8b], ignore_index=True))

# ---------- E2, E5, E6. County moderators beside Trump share ----------
cov = county_covariates()
r12, r16 = republican_share(2012), republican_share(2016)
swing = (r16 - r12.reindex(r16.index)) * 10
d2e = d2.copy()
d2e = d2e.join(cov, on="county")
d2e["swing10"] = d2e.county.map(swing)
d2e["college10"] = d2e.college / 10
d2e["foreign10"] = d2e.foreign / 10
mods = {"E2 ME ancestry (pct pts)": ["mena"], "E5 swing 2012-16 (per 10 pts)": ["swing10"],
        "E6 college, foreign-born (per 10 pts), log density": ["college10", "foreign10", "log_density"]}
rows, corr = [], []
for label, zs in list(mods.items()) + [("E all moderators", ["mena", "swing10", "college10", "foreign10", "log_density"])]:
    dd = d2e.dropna(subset=zs).copy()
    for z in zs:
        dd[z + "_c"] = dd[z] - dd[z].mean()
    for with_trump in (False, True):
        cols = [np.ones(len(dd)), dd.wpme, dd.dlog_n]
        names = ["Intercept", "WPME at mean", "Change in log review count"]
        if with_trump:
            cols += [dd.vote10, dd.wpme * dd.vote10]; names += ["Trump10", "WPME x Trump10"]
        for z in zs:
            cols += [dd[z + "_c"], dd.wpme * dd[z + "_c"]]; names += [z, f"WPME x {z}"]
        f = ols_cluster(dd.change, np.column_stack(cols), dd.county, names)
        tt = table(f, [n for n in names if n.startswith("WPME x")])
        tt.insert(0, "with_trump", with_trump); tt.insert(0, "model", label)
        rows.append(tt)
for z in ["mena", "swing10", "college10", "foreign10", "log_density"]:
    corr.append({"moderator": z, "corr_with_trump_share": d2e[[z, "share"]].dropna().corr().iloc[0, 1],
                 "mean": d2e[z].mean(), "sd": d2e[z].std(), "missing": int(d2e[z].isna().sum())})
e = pd.concat(rows, ignore_index=True)
e["p_holm_family"] = np.nan
fam = (e.model != "E all moderators") & (e.with_trump)
e.loc[fam, "p_holm_family"] = holm(e.loc[fam, "p"])
save("E2_E5_E6_moderators", e)
save("E_moderator_descriptives", pd.DataFrame(corr))

# ---------- K4. Pre-period rating and reversion ----------
dk = d2.copy()
dk["pre_c"] = dk.mean_pre - dk.mean_pre.mean()
X = np.column_stack([np.ones(len(dk)), dk.wpme, dk.vote10, dk.dlog_n, dk.wpme * dk.vote10, dk.pre_c, dk.wpme * dk.pre_c])
k4 = ols_cluster(dk.change, X, dk.county, ["Intercept", "WPME at 40%", "Trump10 (ME slope)", "Change in log review count",
                                           "WPME x Trump10", "Pre-period mean (centered)", "WPME x pre-period mean"])
k4t = table(k4)
pre_gap = ols_cluster(dk.mean_pre, np.column_stack([np.ones(len(dk)), dk.wpme, dk.vote10, dk.wpme * dk.vote10]), dk.county,
                      ["Intercept", "WPME at 40%", "Trump10 (ME slope)", "WPME x Trump10"])
pg = table(pre_gap); pg["term"] = "Pre-period level: " + pg["term"]
save("K4_pre_period_rating", pd.concat([k4t, pg], ignore_index=True))

# ---------- I2. Authenticity score change by Trump share ----------
a = pd.read_csv(DEC08 / "model_inputs/authenticity_pairs.csv")
a["share"] = a.county.map(vote_shares())
a = a[a.share.notna()].copy()
a["vote10"] = (a.share - 0.4) * 10
a["change"] = a.mean_post - a.mean_pre
a["dlog_n"] = np.log(a.reviews_post) - np.log(a.reviews_pre)
for g in GROUPS:
    a[g.lower()] = (a.group == g).astype(float)
save("I2_authenticity_by_trump", slopes_and_fitted(group_slope_fit(a, "change"), "I2 change in authenticity score"))

# ---------- J1. Entry by label (Nov 23 frozen files) ----------
r = pd.read_csv(NOV23 / "frozen/restaurants.csv", dtype={"county_fips": str})
fr = pd.read_csv(NOV23 / "frozen/first_review.csv", parse_dates=["first_review_date"])
r = r.merge(fr, on="gmap_id", how="left")
r = r[(r.wpme == 1) | (r.me_national == 1)].copy()
r = r[(r.wpme + r.me_national) == 1]
r = r.dropna(subset=["first_review_date", "trump_share", "county_fips"])
r = r[(r.first_review_date >= "2015-07-01") & (r.first_review_date < "2018-07-01")].copy()
r["post"] = (r.first_review_date >= "2016-11-08").astype(float)
r["vote10"] = (r.trump_share - 0.4) * 10
r["quarter"] = r.first_review_date.dt.to_period("Q").astype(str)
q = r.groupby("quarter").agg(entrants=("wpme", "size"), wpme_share=("wpme", "mean")).reset_index()
X = np.column_stack([np.ones(len(r)), r.post, r.vote10, r.post * r.vote10])
j1 = ols_cluster(r.wpme, X, r.county_fips, ["Intercept (pre, 40%)", "Post-election entrant", "Trump10", "Post x Trump10"])
j1t = table(j1)
j1t.insert(0, "note", "Linear probability that an entrant is WPME rather than ME. Entry = first review. Labels from 2021 snapshot, Nov 23 definitions.")
save("J1_entry_model", j1t)
save("J1_entry_by_quarter", q)

print("done:", ", ".join(out))
