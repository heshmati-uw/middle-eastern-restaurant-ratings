"""Refit the election model with five post-election blocks or balanced windows."""
import argparse
import numpy as np
import pandas as pd

from fit_models import HERE, paper, result, symmetric_election_data
from plot_election_windows import ELECTION, reviews


def run(balanced, baseline_blocks):
    primary = symmetric_election_data()
    ratings = reviews(primary)
    keys = ["gmap_id", "county_fips", "trump_share", "WP", "ME", "bin"]
    cells = ratings.assign(bin=ratings.week // 6).groupby(keys).rating.agg(y="mean", n="size").reset_index()
    cells["cb"] = cells.county_fips + "|" + cells.bin.astype(str)
    cells["lnn"] = np.log(cells.n)
    cells["american"] = False
    cells["After"] = (cells.WP & cells.bin.ge(0)).astype(float)
    cells["AfterZ"] = cells.After * paper.zscore(cells.trump_share, "continuous")
    assert set(cells.bin) == set(range(-5, 5))
    assert set(cells.gmap_id) == set(primary.gmap_id)
    terms = ["After", "AfterZ", "lnn"]
    saved = pd.read_csv(HERE / "election_equal_blocks_regression.csv")
    if balanced:
        extended = pd.read_csv(HERE / "election_extended_post_regression.csv").query("post_blocks == 5")
        saved = pd.concat([saved, extended], ignore_index=True)
    elif baseline_blocks < 5:
        equal_windows = pd.read_csv(HERE / "election_balanced_window_regressions.csv").query("pre_blocks == @baseline_blocks")
        saved = pd.concat([saved, equal_windows], ignore_index=True)
    saved = saved.set_index(["pre_blocks", "post_blocks", "term"])
    windows = [(k, k) for k in range(1, 6)] if balanced else [(baseline_blocks, 1), (baseline_blocks, baseline_blocks)]
    rows = []
    for pre_blocks, post_blocks in windows:
        data = cells[cells.bin.between(-pre_blocks, post_blocks - 1)]
        fit = paper.Fit(data, "y", terms, ["gmap_id", "cb"])
        for term in terms:
            row = result(fit, data, "gap", "2016 election", term, {term: 1}, "both_groups_baba")
            key = (pre_blocks, post_blocks, term)
            if key in saved.index:
                for field in ["est", "se", "low", "high", "p", "periods", "counties", "n_wpme", "n_me"]:
                    assert abs(row[field] - saved.loc[key, field]) < 1e-8, field
            rows.append(dict(pre_blocks=pre_blocks, post_blocks=post_blocks,
                             pre_start=(ELECTION - pd.Timedelta(days=42 * pre_blocks)).date(),
                             pre_end=(ELECTION - pd.Timedelta(days=1)).date(), post_start=ELECTION.date(),
                             post_end=(ELECTION + pd.Timedelta(days=42 * post_blocks - 1)).date(),
                             reviews=int(data.n.sum()), **row))
    output = pd.DataFrame(rows)
    if balanced:
        filename = "election_balanced_window_regressions.csv"
    elif baseline_blocks == 5:
        filename = "election_extended_post_regression.csv"
    else:
        filename = f"election_{baseline_blocks}_pre_regressions.csv"
    output.to_csv(HERE / filename, index=False)
    print(output[output.term.eq("AfterZ")].to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    windows = parser.add_mutually_exclusive_group()
    windows.add_argument("--balanced", action="store_true", help="fit all 1–5 block pairs")
    windows.add_argument("--pre-blocks", type=int, choices=range(2, 6), default=5,
                         help="fit one post block and a matching number of post blocks")
    args = parser.parse_args()
    run(args.balanced, args.pre_blocks)
