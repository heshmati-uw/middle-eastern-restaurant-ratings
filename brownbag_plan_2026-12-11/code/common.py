"""Shared helpers for the December 11 brown-bag follow-up runs.

OLS with county-clustered CR1 standard errors, matching the December 8 R code
(updated_analysis_2026-12-08/code/plot_122_day_figures_2026_12_04.R):
V = bread * meat * bread * G/(G-1) * (N-1)/(N-K), two-sided t tests with G-1 df.
SciPy is not required. The t distribution uses a regularized incomplete beta.
"""
import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DEC08 = ROOT / "updated_analysis_2026-12-08"
NOV23 = ROOT / "archival_analysis_final_2026-11-23"
OUT = Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(exist_ok=True)


def _betacf(a, b, x, itmax=500, eps=3e-16):
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, itmax + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def betainc(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lbt) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lbt) * _betacf(b, a, 1 - x) / b


def t_p(t, df):
    """Two-sided p-value for a t statistic."""
    return betainc(df / 2.0, 0.5, df / (df + t * t))


def t_crit(df, level=0.975):
    lo, hi = 0.0, 50.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if 1 - t_p(mid, df) / 2 < level:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def ols_cluster(y, X, cluster, names=None, fe=None):
    """OLS with CR1 cluster SEs. fe: optional array of fixed-effect ids to absorb (nested in clusters or not)."""
    y = np.asarray(y, float)
    X = np.asarray(X, float)
    cluster = np.asarray(cluster)
    n = len(y)
    k_fe = 0
    if fe is not None:
        fe = pd.factorize(np.asarray(fe))[0]
        k_fe = fe.max() + 1
        means_x = np.zeros((k_fe, X.shape[1]))
        np.add.at(means_x, fe, X)
        cnt = np.bincount(fe).astype(float)
        X = X - (means_x / cnt[:, None])[fe]
        means_y = np.bincount(fe, weights=y) / cnt
        y = y - means_y[fe]
    XtX_inv = np.linalg.pinv(X.T @ X)
    beta = XtX_inv @ X.T @ y
    u = y - X @ beta
    codes = pd.factorize(cluster)[0]
    g = codes.max() + 1
    scores = np.zeros((g, X.shape[1]))
    np.add.at(scores, codes, X * u[:, None])
    # Same small-sample factor as county_change_fit in the Dec 8 R code: (N-1)/(N-G_fe-K)
    k = X.shape[1] + k_fe
    V = XtX_inv @ (scores.T @ scores) @ XtX_inv * g / (g - 1) * (n - 1) / (n - k)
    return {"beta": beta, "V": V, "G": g, "n": n, "names": names or [f"x{i}" for i in range(X.shape[1])]}


def table(fit, terms=None):
    rows = []
    df = fit["G"] - 1
    crit = t_crit(df)
    for i, name in enumerate(fit["names"]):
        if terms is not None and name not in terms:
            continue
        b, se = fit["beta"][i], math.sqrt(fit["V"][i, i])
        rows.append({"term": name, "estimate": b, "se": se, "low": b - crit * se, "high": b + crit * se,
                     "p": t_p(b / se, df), "n": fit["n"], "counties": fit["G"]})
    return pd.DataFrame(rows)


def contrast(fit, weights, label):
    w = np.zeros(len(fit["names"]))
    for name, val in weights.items():
        w[fit["names"].index(name)] = val
    b = float(w @ fit["beta"])
    se = math.sqrt(float(w @ fit["V"] @ w))
    df = fit["G"] - 1
    crit = t_crit(df)
    return {"term": label, "estimate": b, "se": se, "low": b - crit * se, "high": b + crit * se,
            "p": t_p(b / se, df), "n": fit["n"], "counties": fit["G"]}


def vote_shares(year=2016, candidate="Donald Trump"):
    e = pd.read_csv(DEC08 / "reference/inputs/medsl-countypres-2000-2016.csv")
    e = e[(e["year"] == year) & e["FIPS"].notna()].copy()
    e.loc[e["FIPS"] == 36000, "FIPS"] = 29095
    total = e.groupby("FIPS")["candidatevotes"].sum()
    cand = e[e["candidate"] == candidate].groupby("FIPS")["candidatevotes"].sum()
    total = total[(total > 0) & total.index.isin(cand.index)]
    s = cand.reindex(total.index) / total
    s.index = s.index.astype(int)
    return s


def republican_share(year):
    e = pd.read_csv(DEC08 / "reference/inputs/medsl-countypres-2000-2016.csv")
    e = e[(e["year"] == year) & e["FIPS"].notna()].copy()
    e.loc[e["FIPS"] == 36000, "FIPS"] = 29095
    total = e.groupby("FIPS")["candidatevotes"].sum()
    rep = e[e["party"] == "republican"].groupby("FIPS")["candidatevotes"].sum()
    total = total[(total > 0) & total.index.isin(rep.index)]
    s = rep.reindex(total.index) / total
    s.index = s.index.astype(int)
    return s


def ratings(groups=("ME", "WPME", "MED")):
    d = pd.read_csv(DEC08 / "model_inputs/ratings_pairs.csv")
    d = d[d["group"].isin(groups)].copy()
    share = vote_shares()
    d["share"] = d["county"].map(share)
    d = d[d["share"].notna()].copy()
    d["vote10"] = (d["share"] - 0.4) * 10
    d["change"] = d["mean_post"] - d["mean_pre"]
    d["dlog_n"] = np.log(d["reviews_post"]) - np.log(d["reviews_pre"])
    for g in ("ME", "WPME", "MED"):
        d[g.lower()] = (d["group"] == g).astype(float)
    return d.reset_index(drop=True)


def county_covariates():
    r = pd.read_csv(NOV23 / "frozen/restaurants.csv", dtype={"county_fips": str})
    cols = ["log_pop", "log_density", "mena", "college", "foreign", "population"]
    c = r.dropna(subset=["county_fips"]).groupby("county_fips")[cols].first()
    c.index = c.index.astype(int)
    return c
