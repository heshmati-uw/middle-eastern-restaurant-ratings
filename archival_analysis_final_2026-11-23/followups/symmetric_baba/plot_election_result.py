"""Plot fitted WPME–ME rating changes from the symmetric-baba election model."""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd
from scipy.stats import t

from fit_models import HERE, paper, symmetric_election_data


def run(pre_blocks):
    data = symmetric_election_data()
    data = data[data.bin.ge(-pre_blocks)]
    fit = paper.Fit(data, "y", ["After", "AfterZ", "lnn"], ["rid", "cbe"])
    if pre_blocks == 5:
        saved = pd.read_csv(HERE / "election_equal_blocks_regression.csv").query("pre_blocks == 5")
    else:
        saved = pd.read_csv(HERE / f"election_{pre_blocks}_pre_regressions.csv")
    saved = saved[saved.post_blocks.eq(1)].set_index("term")
    for term in fit.cols:
        for field, value in fit.lin(**{term: 1}).items():
            assert np.isclose(value, saved.loc[term, field], atol=1e-10, rtol=0)
    assert fit.n == saved.loc["AfterZ", "periods"] and fit.G == saved.loc["AfterZ", "counties"]

    observed = data.assign(post=data.bin.eq(0)).groupby(["county_fips", "WP", "post"]).size()
    common_counties = observed.groupby(level=0).size()
    shares = data.groupby("county_fips").trump_share.first()
    low_vote, high_vote = shares.loc[common_counties.index[common_counties.eq(4)]].quantile([.05, .95])
    votes = np.linspace(low_vote, high_vote, 200)
    z = paper.zscore(votes, "continuous")
    weights = np.column_stack([np.ones(len(votes)), z, np.zeros(len(votes))])
    estimates = weights @ fit.b
    critical = t.ppf(.975, fit.G - 1)
    width = critical * np.sqrt(np.sum((weights @ fit.vc) * weights, axis=1))
    slope = saved.loc["AfterZ"]
    blue, ink, muted = "#176986", "#1B2932", "#4D616C"
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "DejaVu Sans"],
                         "font.size": 12, "text.color": ink, "axes.labelcolor": ink})
    fig, ax = plt.subplots(figsize=(11, 6.7), facecolor="white")
    fig.subplots_adjust(left=.135, right=.94, bottom=.235, top=.71)
    fig.text(.04, .94, "How the WPME–ME rating gap changed after the 2016 election", fontsize=20, weight="bold")
    fig.text(.04, .886, f"{pre_blocks} six-week blocks before the election and one after  ·  Both groups have a baba ghanoush review",
             color=muted)
    fig.text(.04, .809, f"+{slope.est:.3f} stars per 10-point increase in Trump vote share",
             fontsize=15, color=blue, weight="semibold")
    fig.text(.04, .768, f"95% CI {slope.low:.3f} to {slope.high:.3f}  ·  p = {slope.p:.4f}",
             color=muted, fontsize=11)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#DEE7EA", lw=.85)
    ax.fill_between(votes, estimates - width, estimates + width, color="#DCEEF3", zorder=1)
    ax.axhline(0, color="#687D87", linestyle=(0, (4, 3)), linewidth=1, zorder=2)
    ax.plot(votes, estimates, color=blue, linewidth=2.8, zorder=3)
    ax.set_xlim(low_vote, high_vote)
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
    ax.set_xlabel("County Trump vote share in the 2016 election", labelpad=9)
    ax.set_ylabel("Post-election change in the\nWPME–ME rating gap (stars)", labelpad=12)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#BDC9CE")
    ax.tick_params(length=0, pad=6, colors=muted)
    fig.text(.04, .126, "Line shows the fitted change in the gap. Shading shows pointwise 95% county-clustered confidence intervals.",
             fontsize=10, color=muted)
    fig.text(.04, .091, "Vote-share range covers the middle 90% of counties with reviews for both groups before and after the election.",
             fontsize=10, color=muted)
    fig.text(.04, .056, f"{int(slope.n_wpme):,} WPME and {int(slope.n_me):,} ME restaurants  ·  {fit.n:,} restaurant-periods  ·  {fit.G:,} counties",
             fontsize=10, color=muted)
    filename = "election_only_wpme_me.png" if pre_blocks == 5 else f"election_only_wpme_me_{pre_blocks}pre.png"
    fig.savefig(HERE / filename, dpi=180, facecolor="white")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pre-blocks", type=int, choices=range(2, 6), default=5)
    run(parser.parse_args().pre_blocks)
