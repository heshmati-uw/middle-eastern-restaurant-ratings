"""Election event study using the primary symmetric-baba sample and controls."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import t

from fit_models import HERE, paper, symmetric_election_data


def run():
    data = symmetric_election_data()
    election = pd.Timestamp("2016-11-08")
    block = pd.Timedelta(days=42)
    reference = -1
    blocks = sorted(data.bin.unique())
    assert blocks == list(range(-5, 1))
    vote_share = paper.zscore(data.trump_share, "continuous")
    columns = ["lnn"]
    for period in blocks:
        if period == reference:
            continue
        level, slope = f"W_{period}", f"Z_{period}"
        data[level] = (data.WP & data.bin.eq(period)).astype(float)
        data[slope] = data[level] * vote_share
        columns.extend([level, slope])
    fit = paper.Fit(data, "y", columns, ["rid", "cbe"])
    saved = pd.read_csv(HERE / "results.csv").query(
        "model == '2016 election' and sample == 'both_groups_baba' and term == 'AfterZ'"
    ).iloc[0]
    assert fit.n == saved.periods and fit.G == saved.counties
    assert data.loc[data.WP, "gmap_id"].nunique() == saved.n_wpme
    assert data.loc[data.ME, "gmap_id"].nunique() == saved.n_me
    pre = [p for p in blocks if p < reference]
    pretrend_p = fit.joint([f"Z_{k}" for k in pre])
    joint_pretrend_p = fit.joint([f"{term}_{k}" for k in pre for term in ["W", "Z"]])
    critical = t.ppf(.975, fit.G - 1)
    rows = []
    for period in blocks:
        start = election + period * block
        estimate = dict(est=0, se=float("nan"), p=float("nan")) if period == reference else fit.lin(**{f"Z_{period}": 1})
        row = data[data.bin.eq(period)]
        half_width = critical * estimate["se"]
        rows.append(dict(block=period, start=start, end=start + block - pd.Timedelta(days=1),
                         midpoint=start + block / 2, **estimate,
                         low=estimate["est"] - half_width, high=estimate["est"] + half_width,
                         wpme=row.loc[row.WP, "gmap_id"].nunique(),
                         me=row.loc[row.ME, "gmap_id"].nunique(),
                         periods=fit.n, counties=fit.G, pretrend_p=pretrend_p,
                         pretrend_level_and_slope_p=joint_pretrend_p))
    series = pd.DataFrame(rows)
    series.to_csv(HERE / "election_pre_post_trends.csv", index=False)
    print(series.to_string(index=False))
    plot(series, election, reference, saved)


def plot(series, election, reference, saved):
    ink, muted, blue, purple = "#1B2932", "#4D616C", "#176986", "#685582"
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "DejaVu Sans"],
                         "font.size": 12, "text.color": ink, "axes.labelcolor": ink})
    fig, ax = plt.subplots(figsize=(11.5, 6.8), facecolor="white")
    fig.subplots_adjust(left=.13, right=.94, bottom=.245, top=.73)
    pre = series[series.block.lt(0)]
    post = series[series.block.ge(0)]
    ax.plot(pre.midpoint, pre.est, linewidth=1.7, color=muted, zorder=2)
    for sample, color in [(pre[pre.block.ne(reference)], muted), (post, blue)]:
        ax.errorbar(sample.midpoint, sample.est,
                    yerr=[sample.est - sample.low, sample.high - sample.est],
                    fmt="o", markersize=6.5, color=color, capsize=4, linewidth=1.45, zorder=3)
    ref = series[series.block.eq(reference)].iloc[0]
    ax.plot(ref.midpoint, 0, marker="D", markerfacecolor="white", markeredgecolor=muted,
            markeredgewidth=1.55, markersize=7, zorder=4)
    ax.axhline(0, color="#85949B", linestyle=":", linewidth=1, zorder=0)
    ax.axvline(election, color=purple, linestyle=(0, (4, 3)), linewidth=1.6)
    ax.annotate("Election · Nov 8", (election, 1), xycoords=("data", "axes fraction"),
                xytext=(5, 4), textcoords="offset points", color=purple, fontsize=10,
                weight="semibold", va="bottom")
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#E0E8EA", linewidth=.85)
    ax.set_xticks(series.midpoint)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.set_xlim(series.midpoint.min() - pd.Timedelta(days=20),
                series.midpoint.max() + pd.Timedelta(days=20))
    ax.margins(y=.11)
    ax.set_xlabel("Midpoint of six-week review block (2016)", labelpad=8)
    ax.set_ylabel("Change in WPME–ME rating gap\nper 10 points of Trump vote share", labelpad=10)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#BECACF")
    ax.tick_params(length=0, pad=7, colors=muted)
    fig.text(.04, .94, "WPME–ME rating trends around the 2016 election", fontsize=22, weight="bold")
    fig.text(.04, .883, "Both groups have a Google review mentioning baba ghanoush", color=muted)
    fig.text(.04, .816, f"Joint test of the four pre-election coefficients · p = {series.pretrend_p.iloc[0]:.4f}",
             color=ink, fontsize=12, weight="semibold")
    fig.text(.04, .127, "Rating changes are in stars. Bars show 95% county-clustered confidence intervals. The last pre-election block is the reference.",
             color=muted, fontsize=10)
    fig.text(.04, .092, "Restaurant and county-by-block fixed effects. Log review count included. Each observed restaurant-block gets equal weight.",
             color=muted, fontsize=10)
    fig.text(.04, .056, f"{saved.n_wpme:,} WPME and {saved.n_me:,} ME restaurants  ·  {saved.periods:,} restaurant-periods  ·  {saved.counties:,} counties",
             color=muted, fontsize=10)
    fig.savefig(HERE / "election_pre_post_trends.png", dpi=180, facecolor="white")


if __name__ == "__main__":
    run()
