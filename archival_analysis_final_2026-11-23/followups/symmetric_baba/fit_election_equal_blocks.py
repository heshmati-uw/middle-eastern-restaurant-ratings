"""Compare the main election model under the original and equal six-week windows."""
import pandas as pd

from fit_models import HERE, paper, result, symmetric_election_data


def run():
    election = pd.Timestamp("2016-11-08")
    all_periods = symmetric_election_data()
    saved = pd.read_csv(HERE / "results.csv").query(
        "model == '2016 election' and sample == 'both_groups_baba'"
    ).set_index("term")
    terms = ["After", "AfterZ", "lnn"]
    rows = []
    for pre_blocks in [5, 1]:
        data = all_periods[all_periods.bin.between(-pre_blocks, 0)]
        assert set(data.bin) == set(range(-pre_blocks, 1))
        fit = paper.Fit(data, "y", terms, ["rid", "cbe"])
        paired = data.groupby("gmap_id").bin.agg(["min", "max"])
        groups = data.drop_duplicates("gmap_id").set_index("gmap_id").WP
        paired_groups = groups.loc[paired.index[paired["min"].lt(0) & paired["max"].eq(0)]]
        for term in terms:
            row = result(fit, data, "gap", "2016 election", term, {term: 1}, "both_groups_baba")
            if pre_blocks == 5:
                for metric in ["est", "se", "p", "periods", "counties", "n_wpme", "n_me"]:
                    assert abs(row[metric] - saved.loc[term, metric]) < 1e-10, metric
            rows.append(dict(pre_blocks=pre_blocks, post_blocks=1,
                             pre_start=(election - pd.Timedelta(days=42 * pre_blocks)).date(),
                             pre_end=(election - pd.Timedelta(days=1)).date(),
                             post_start=election.date(), post_end=(election + pd.Timedelta(days=41)).date(),
                             **row, reviews=int(data.n.sum()), paired_wpme=int(paired_groups.sum()),
                             paired_me=int((~paired_groups).sum())))
    out = pd.DataFrame(rows)
    out.to_csv(HERE / "election_equal_blocks_regression.csv", index=False)
    print(out.to_string(index=False))


if __name__ == "__main__":
    run()
