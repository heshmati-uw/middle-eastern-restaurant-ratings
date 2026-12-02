"""Summarize observed six-week ratings by positioning group on the 4/4 cohort."""

import numpy as np
import pandas as pd
from scipy.stats import t

from fit_models import HERE, symmetric_election_data
from plot_election_windows import reviews


def rating_blocks():
    ratings = reviews(symmetric_election_data())
    periods = ratings.week // 6
    sample = ratings.loc[periods.between(-4, 3)].assign(period=periods)
    cells = (sample.groupby(["period", "WP", "gmap_id", "county_fips"]).rating
             .agg(mean_rating="mean", reviews="size").reset_index())
    archived = pd.read_csv(HERE / "election_trends_4pre_4post.csv").set_index("period")
    assert len(cells) == archived.observations.iloc[0]
    assert cells.county_fips.nunique() == archived.counties.iloc[0]
    np.testing.assert_array_equal(cells.groupby("period").reviews.sum(), archived.reviews)
    return cells, archived


def run():
    cells, archived = rating_blocks()
    rows = []
    for (period, is_wpme), group in cells.groupby(["period", "WP"]):
        group_name = "WPME" if is_wpme else "ME"
        n = len(group)
        assert n == archived.loc[period, group_name.lower()]
        mean = group.mean_rating.mean()
        residuals = (group.mean_rating - mean).groupby(group.county_fips).sum()
        counties = len(residuals)
        se = np.sqrt((residuals ** 2).sum() * counties / (counties - 1)) / n
        radius = t.ppf(.975, counties - 1) * se
        rows.append(dict(
            group=group_name, period=period, midpoint=archived.loc[period, "midpoint"],
            mean=mean, low=mean - radius, high=mean + radius,
            restaurants=n, reviews=group.reviews.sum(), counties=counties,
        ))
    output = pd.DataFrame(rows).sort_values(["group", "period"])
    output.to_csv(HERE / "election_raw_ratings_4pre_4post.csv", index=False)
    print(output.to_json(orient="records"))


if __name__ == "__main__":
    run()
