"""Show separate election rating gradients by positioning group on the 4/4 cohort."""

import numpy as np
import pandas as pd
from scipy.stats import t

from fit_models import HERE, paper, symmetric_election_data
from plot_election_windows import fit_trends, reviews


def run():
    ratings = reviews(symmetric_election_data())
    periods = range(-4, 4)
    reference = -1
    block = ratings.week // 6
    sample = ratings.loc[block.isin(periods)].assign(period=block)
    keys = ["gmap_id", "county_fips", "trump_share", "WP", "period"]
    cells = sample.groupby(keys).rating.agg(y="mean", n="size").reset_index()
    cells["state_block"] = cells.county_fips.str.zfill(5).str[:2] + "|" + cells.period.astype(str)
    cells["lnn"] = np.log(cells.n)
    vote_share = paper.zscore(cells.trump_share, "continuous")

    # The prior county-by-block model absorbs the common vote-share slope.
    # Its replication verifies that this companion uses the same outcome and sample.
    archived = pd.read_csv(HERE / "election_trends_4pre_4post.csv")
    replicated, _, _ = fit_trends(ratings, 42, periods, [reference])
    for column in ("est", "low", "high", "wpme", "me", "reviews", "observations", "counties"):
        np.testing.assert_allclose(replicated[column], archived[column], rtol=0, atol=1e-11)

    columns = {"lnn": cells.lnn}
    groups = {"WPME": cells.WP, "ME": ~cells.WP}
    for period in periods:
        if period == reference:
            continue
        in_period = cells.period.eq(period)
        columns[f"WPME_level_{period}"] = (in_period & cells.WP).astype(float)
        for group, eligible in groups.items():
            columns[f"{group}_slope_{period}"] = (in_period & eligible) * vote_share
    data = cells.join(pd.DataFrame(columns).drop(columns="lnn"))
    fit = paper.Fit(data, "y", list(columns), ["gmap_id", "state_block"])
    assert fit.n == archived.observations.iloc[0] and fit.G == archived.counties.iloc[0]
    critical = t.ppf(.975, fit.G - 1)

    rows = []
    for group in groups:
        for row in archived.itertuples():
            if row.period == reference:
                estimate = dict(est=0.0, se=np.nan, p=np.nan)
            else:
                estimate = fit.lin(**{f"{group}_slope_{row.period}": 1})
            radius = critical * estimate["se"]
            rows.append(dict(
                group=group, period=row.period, midpoint=row.midpoint, **estimate,
                low=estimate["est"] - radius, high=estimate["est"] + radius,
                restaurants=row.wpme if group == "WPME" else row.me,
            ))
    output = pd.DataFrame(rows)
    output.to_csv(HERE / "election_trends_by_positioning_4pre_4post.csv", index=False)
    print(output.to_json(orient="records"))


if __name__ == "__main__":
    run()
