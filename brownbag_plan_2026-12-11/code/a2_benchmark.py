"""A2 (outside benchmark) and A5 (red-county comparison against an outside group).
Needs results/A2_american_pairs.csv from build_american_pairs.py (aggregate, no restaurant IDs).
Model: change ~ group dummies + group x vote10 + change in log review count, county-clustered,
same as A1 but with American-first restaurants as a fourth group. Contrasts compare each
Middle Eastern group with the American benchmark.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import OUT, contrast, ols_cluster, ratings, vote_shares  # noqa

GROUPS = ("ME", "WPME", "MED", "AMER")
SHARES = (0.20, 0.35, 0.50, 0.65)

d3 = ratings()
a = pd.read_csv(OUT / "A2_american_pairs.csv")
a["share"] = a.county.map(vote_shares())
a = a[a.share.notna()].copy()
a["vote10"] = (a.share - 0.4) * 10
a["change"] = a.mean_post - a.mean_pre
a["dlog_n"] = np.log(a.reviews_post) - np.log(a.reviews_pre)
d = pd.concat([d3, a], ignore_index=True)
for g in GROUPS:
    d[g.lower()] = (d.group == g).astype(float)


def fit(dd):
    cols, names = [], []
    for g in GROUPS:
        cols.append(dd[g.lower()]); names.append(f"{g} at 40%")
    for g in GROUPS:
        cols.append(dd[g.lower()] * dd.vote10); names.append(f"{g} slope per 10 pts")
    cols.append(dd.dlog_n); names.append("Change in log review count")
    return ols_cluster(dd.change, np.column_stack(cols), dd.county, names)


def summarize(f, label):
    rows = [contrast(f, {f"{g} slope per 10 pts": 1}, f"{g} slope per 10 pts") for g in GROUPS]
    for g in ("ME", "WPME", "MED"):
        rows.append(contrast(f, {f"{g} slope per 10 pts": 1, "AMER slope per 10 pts": -1}, f"{g} - AMER slope"))
    for s in SHARES:
        v = (s - 0.4) * 10
        for g in GROUPS:
            rows.append(contrast(f, {f"{g} at 40%": 1, f"{g} slope per 10 pts": v}, f"{g} fitted change at {int(s*100)}%"))
        for g in ("ME", "WPME", "MED"):
            rows.append(contrast(f, {f"{g} at 40%": 1, f"{g} slope per 10 pts": v,
                                     "AMER at 40%": -1, "AMER slope per 10 pts": -v}, f"{g} - AMER at {int(s*100)}%"))
    t = pd.DataFrame(rows)
    t.insert(0, "sample", label)
    return t


dec08_counties = set(d3.county)
samples = {"All counties with an American restaurant": d,
           "Counties in the December 8 sample only": d[d.county.isin(dec08_counties)]}
out = pd.concat([summarize(fit(dd), lab) for lab, dd in samples.items()], ignore_index=True)
out.to_csv(OUT / "A2_american_benchmark.csv", index=False)

desc = []
for lab, dd in samples.items():
    g = dd.groupby("group").agg(restaurants=("change", "size"), counties=("county", "nunique"),
                                mean_change=("change", "mean"), mean_trump=("share", "mean"),
                                mean_reviews_pre=("reviews_pre", "mean")).reindex(GROUPS).reset_index()
    g.insert(0, "sample", lab)
    desc.append(g)
pd.concat(desc).to_csv(OUT / "A2_sample_by_group.csv", index=False)

# A5. Counties above 50% Trump: mean change by group, each compared with American, county-clustered.
rows = []
for lab, dd in samples.items():
    r = dd[dd.share > 0.5]
    X = np.column_stack([r[g.lower()] for g in GROUPS] + [r.dlog_n])
    names = [f"{g} mean" for g in GROUPS] + ["Change in log review count"]
    f = ols_cluster(r.change, X, r.county, names)
    for g in GROUPS:
        rows.append({"sample": lab, **contrast(f, {f"{g} mean": 1}, f"{g} change, Trump > 50%")})
    for g in ("ME", "WPME", "MED"):
        rows.append({"sample": lab, **contrast(f, {f"{g} mean": 1, "AMER mean": -1}, f"{g} - AMER, Trump > 50%")})
pd.DataFrame(rows).to_csv(OUT / "A5_red_counties_vs_american.csv", index=False)

pd.set_option("display.width", 200)
print(out[["sample", "term", "estimate", "se", "p", "n", "counties"]].round(4).to_string())
print(pd.concat(desc).round(3).to_string())
print(pd.DataFrame(rows)[["sample", "term", "estimate", "se", "p", "n"]].round(4).to_string())
