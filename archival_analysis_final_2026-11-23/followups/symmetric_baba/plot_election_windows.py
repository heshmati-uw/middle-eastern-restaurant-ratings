"""Weekly and extended six-week trends for the primary election cohort."""
import argparse

import numpy as np
import pandas as pd
from scipy.stats import t

from fit_models import HERE, paper, symmetric_election_data

ELECTION = pd.Timestamp("2016-11-08")
BAN = pd.Timestamp("2017-01-27")
BLUE = "#176986"
MUTED = "#4D616C"
PURPLE = "#685582"


def reviews(primary):
    files = sorted((paper.BUILT / "reviews_exact").glob("*.csv.gz"))
    assert len(files) == 52
    cohort = primary[["gmap_id", "county_fips", "trump_share", "WP", "ME"]].drop_duplicates()
    assert cohort.gmap_id.is_unique
    ids = set(cohort.gmap_id)
    start, end = [(ELECTION + pd.Timedelta(days=k)).value // 10**6 for k in [-210, 210]]
    selected = []
    for path in files:
        records = pd.read_csv(path)
        selected.append(records[records.time_ms.between(start, end, inclusive="left") & records.gmap_id.isin(ids)])
    rating = pd.concat(selected, ignore_index=True).drop_duplicates()
    day = (pd.to_datetime(rating.time_ms, unit="ms") - ELECTION).dt.days
    rating["week"] = day // 7
    check = rating[rating.week.lt(6)].assign(bin=rating.week // 6)
    collapsed = check.groupby(["gmap_id", "bin"]).rating.agg(["mean", "size"]).sort_index()
    original = primary.set_index(["gmap_id", "bin"]).sort_index()
    assert collapsed.index.equals(original.index)
    np.testing.assert_array_equal(collapsed["size"], original.n)
    np.testing.assert_allclose(collapsed["mean"], original.y, rtol=0, atol=1e-12)
    return rating.merge(cohort, on="gmap_id", validate="many_to_one")


def fit_trends(rating, days, periods, base_periods):
    data = rating[rating.week.floordiv(days // 7).isin(periods)].copy()
    data["period"] = data.week // (days // 7)
    keys = ["gmap_id", "county_fips", "trump_share", "WP", "period"]
    cells = data.groupby(keys).rating.agg(y="mean", n="size").reset_index()
    cells["cb"] = cells.county_fips + "|" + cells.period.astype(str)
    cells["lnn"] = np.log(cells.n)
    vote = paper.zscore(cells.trump_share, "continuous")
    names = ["lnn"]
    interactions = {}
    for k in periods:
        if k == -1:
            continue
        interactions[f"W{k}"] = (cells.WP & cells.period.eq(k)).astype(float)
        interactions[f"Z{k}"] = interactions[f"W{k}"] * vote
        names.extend([f"W{k}", f"Z{k}"])
    cells = pd.concat([cells, pd.DataFrame(interactions)], axis=1)
    fit = paper.Fit(cells, "y", names, ["gmap_id", "cb"])
    assert fit.G == data.county_fips.nunique()
    pre_p = fit.joint([f"Z{k}" for k in periods if k < -1])
    critical = t.ppf(.975, fit.G - 1)

    def contrast(targets):
        weights = {f"Z{k}": -1 / len(base_periods) for k in base_periods if k != -1}
        for k in targets:
            if k != -1:
                term = f"Z{k}"
                weights[term] = weights.get(term, 0) + 1 / len(targets)
        if not any(weights.values()):
            return {"est": 0., "se": np.nan, "low": np.nan, "high": np.nan, "p": np.nan}
        estimate = fit.lin(**weights)
        width = critical * estimate["se"]
        return dict(**estimate, low=estimate["est"] - width, high=estimate["est"] + width)

    rows = []
    for k in periods:
        row = cells[cells.period.eq(k)]
        start = ELECTION + pd.Timedelta(days=k * days)
        rows.append(dict(period=k, start=start, end=start + pd.Timedelta(days=days - 1),
                         midpoint=start + pd.Timedelta(days=days / 2),
                         **contrast([k]), wpme=row.loc[row.WP, "gmap_id"].nunique(),
                         me=row.loc[~row.WP, "gmap_id"].nunique(), reviews=int(row.n.sum()),
                         joint_pre_p=pre_p, observations=fit.n, counties=fit.G))
    population = cells.drop_duplicates("gmap_id").WP.value_counts()
    return pd.DataFrame(rows), contrast([k for k in periods if 0 <= k < 42 // days]), population


def plot(series, average, population, weekly):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(13.2, 6.5), facecolor="white")
    fig.subplots_adjust(left=.115, right=.955, bottom=.235, top=.73)
    before = series[series.period.lt(0)]
    after = series[series.period.ge(0)]
    if weekly:
        ax.axvspan(ELECTION - pd.Timedelta(days=42), ELECTION, color="#EDF2F3", zorder=0)
    for side, color in [(before, MUTED), (after, BLUE)]:
        ax.plot(side.midpoint, side.est, lw=1.25, color=color, zorder=2)
        estimates = side[side.se.notna()]
        ax.errorbar(estimates.midpoint, estimates.est,
                    yerr=[estimates.est - estimates.low, estimates.high - estimates.est],
                    fmt="o", color=color, markersize=3.8 if weekly else 6, linewidth=1.05,
                    capsize=2 if weekly else 4, zorder=3)
    if not weekly:
        ref = before.iloc[-1]
        ax.plot(ref.midpoint, 0, marker="D", markerfacecolor="white", markeredgecolor=MUTED, markersize=7, zorder=4)
    if weekly:
        target = after.loc[after.start.eq(pd.Timestamp("2016-11-29"))].iloc[0]
        ax.annotate(f"{target.est:+.3f} stars", (target.midpoint, target.est),
                    xytext=(12, 9), textcoords="offset points", fontsize=11,
                    color=BLUE, weight="semibold", va="bottom", zorder=5,
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": 2})
    events = [(ELECTION, "Election · Nov 8")]
    if not weekly:
        events.append((BAN, "Travel ban · Jan 27"))
    for day, label in events:
        ax.axvline(day, color=PURPLE, linestyle=(0, (4, 3)), linewidth=1.4)
        ax.annotate(label, (day, 1), xycoords=("data", "axes fraction"), xytext=(5, 5),
                    textcoords="offset points", color=PURPLE, fontsize=10, weight="semibold", va="bottom")
    ax.axhline(0, color="#84949A", linestyle=":", linewidth=1, zorder=1)
    ax.grid(axis="y", color="#DFE7EA", linewidth=.8)
    ax.set_axisbelow(True)
    ax.set_ylabel("Change in WPME–ME rating gap (stars)\nper 10 points of Trump vote share", labelpad=8)
    ax.set_xlabel("Midpoint of " + ("weekly" if weekly else "six-week") + " review period", labelpad=10)
    ax.set_xticks(series.midpoint)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.set_xlim(series.start.min(), series.end.max() + pd.Timedelta(days=1))
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#BDC9CE")
    ax.tick_params(length=0, pad=7, colors=MUTED)
    title = ("Weekly WPME–ME rating trends around the 2016 election" if weekly
             else f"WPME–ME rating trends across {len(before)} six-week blocks on each side")
    fig.text(.04, .934, title, fontsize=21, weight="bold")
    subtitle = "Six weeks on each side. " if weekly else ""
    fig.text(.04, .879, subtitle + "Both groups have a review mentioning baba ghanoush.", color=MUTED)
    fig.text(.04, .815,
             f"First six weeks after election {average['est']:+.3f} stars (p = {average['p']:.4f})   ·   Joint pretrend test p = {series.joint_pre_p.iloc[0]:.4f}",
             fontsize=12, weight="semibold")
    reference = "Average of the final six pre-election weeks (shaded)" if weekly else "Final six-week pre-election block (open diamond)"
    fig.text(.04, .126, f"Reference. {reference}. Bars show 95% county-clustered confidence intervals.", color=MUTED, fontsize=10)
    fig.text(.04, .092, "Restaurant and county-by-period fixed effects. Log review count included. Equal weight per observed restaurant-period.",
             color=MUTED, fontsize=10)
    fig.text(.04, .057,
             f"{population[True]:,} WPME and {population[False]:,} ME restaurants  ·  {series.observations.iloc[0]:,} restaurant-periods  ·  {series.counties.iloc[0]:,} counties",
             color=MUTED, fontsize=10)
    if weekly:
        filename = "election_weekly_equal_windows"
    elif len(before) == 5:
        filename = "election_extended_six_week_trends"
    else:
        filename = f"election_trends_{len(before)}pre_{len(after)}post"
    series.to_csv(HERE / f"{filename}.csv", index=False)
    fig.savefig(HERE / f"{filename}.png", dpi=180, facecolor="white")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--six-week-blocks", type=int, choices=[4, 5],
                        help="plot only the specified number of six-week blocks per side")
    args = parser.parse_args()
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "DejaVu Sans"], "font.size": 11})
    source = reviews(symmetric_election_data())
    blocks = args.six_week_blocks or 5
    windows = [(42, range(-blocks, blocks), [-1])]
    if not args.six_week_blocks:
        windows.append((7, range(-6, 6), range(-6, 0)))
    for days, periods, base in windows:
        series, average, population = fit_trends(source, days, periods, base)
        if days == 42 and blocks == 4:
            saved = pd.read_csv(HERE / "election_4_pre_regressions.csv").query(
                "post_blocks == 4 and term == 'AfterZ'"
            ).iloc[0]
            assert (series.observations == saved.periods).all() and (series.counties == saved.counties).all()
            assert (population[True], population[False]) == (saved.n_wpme, saved.n_me)
            assert series.reviews.sum() == saved.reviews
        print(days, "days", average, "\n", series.to_string(index=False), flush=True)
        plot(series, average, population, weekly=days == 7)
