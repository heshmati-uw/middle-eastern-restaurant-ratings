"""Estimate adjusted star-rating levels by positioning in the 4/4 election sample."""

import numpy as np
import pandas as pd

from fit_models import HERE, paper
from summarize_election_rating_levels import rating_blocks


def standardized_means(weights, xx, xy, target_n, target_wp, target_y):
    coefficient_count = xy.shape[1]
    matrices = (weights @ xx.reshape(len(xx), -1)).reshape(-1, coefficient_count, coefficient_count)
    coefficients = np.linalg.solve(matrices, (weights @ xy)[..., None])[..., 0]
    n = weights @ target_n
    base_mean = (weights @ target_y) / n
    wpme_share = (weights @ target_wp) / n
    # In the pooled mean, each county-block effect and log review count already have
    # their target value. Change only the positioning indicator for each prediction.
    slopes = coefficients[:, :n.shape[1]]
    me = base_mean - wpme_share * slopes
    wpme = base_mean + (1 - wpme_share) * slopes
    return np.stack([me, wpme], axis=-1), coefficients


def run():
    cells, archived = rating_blocks()
    cells["county_block"] = cells.county_fips + "|" + cells.period.astype(str)
    periods = archived.index.tolist()
    names = {period: f"WPME × block {period}" for period in periods}
    regressors = pd.get_dummies(cells.period, dtype=float).mul(cells.WP, axis=0).rename(columns=names)
    regressors["Log review count"] = np.log(cells.reviews)
    design = cells.join(regressors)
    fit = paper.Fit(design, "mean_rating", regressors.columns, ["county_block"], dof_adjust=True)

    within_x = (regressors - regressors.groupby(cells.county_block).transform("mean")).to_numpy()
    within_y = (cells.mean_rating - cells.groupby("county_block").mean_rating.transform("mean")).to_numpy()
    county_rows = cells.groupby("county_fips", sort=True).indices
    county_products = [(within_x[idx].T @ within_x[idx], within_x[idx].T @ within_y[idx])
                       for idx in county_rows.values()]
    xx, xy = (np.stack(parts) for parts in zip(*county_products))

    # For each block, standardize both groups to the same mix of county-blocks and
    # review counts. Keep county-blocks with both groups in the prediction target.
    common = cells.groupby("county_block").WP.transform("nunique").eq(2)
    support = cells.loc[common].groupby(["county_fips", "period"]).agg(
        n=("gmap_id", "size"), wp=("WP", "sum"), y=("mean_rating", "sum")
    )
    index = pd.MultiIndex.from_product([county_rows.keys(), periods], names=support.index.names)
    support = support.reindex(index, fill_value=0)
    target_n, target_wp, target_y = [support[c].to_numpy().reshape(len(county_rows), len(periods))
                                     for c in ["n", "wp", "y"]]
    args = xx, xy, target_n, target_wp, target_y
    means, coefficients = standardized_means(np.ones((1, len(county_rows))), *args)
    np.testing.assert_allclose(coefficients[0], fit.b, rtol=1e-10, atol=1e-12)
    np.testing.assert_allclose(means[0, :, 1] - means[0, :, 0], fit.b[:-1], atol=1e-12)

    # Resample complete counties and recompute the standardization in each draw.
    draws = np.random.default_rng(78652).multinomial(
        len(county_rows), np.full(len(county_rows), 1 / len(county_rows)), size=2000
    )
    simulated, _ = standardized_means(draws, *args)
    low, high = np.quantile(simulated, [.025, .975], axis=0)
    reference = periods.index(-1)
    changes = means[0] - means[0, reference, :]
    simulated_changes = simulated - simulated[:, [reference], :]
    change_low, change_high = np.quantile(simulated_changes, [.025, .975], axis=0)
    summary = []
    change_summary = []
    for block, period in enumerate(periods):
        for category, group in enumerate(["ME", "WPME"]):
            summary.append(dict(
                group=group, period=period, midpoint=archived.loc[period, "midpoint"],
                mean=means[0, block, category], low=low[block, category], high=high[block, category],
                standardization_restaurant_blocks=int(target_n[:, block].sum()),
                standardization_counties=int((target_n[:, block] > 0).sum()),
                regression_restaurant_blocks=fit.n, regression_counties=fit.G,
            ))
            change_summary.append(dict(
                group=group, period=period, midpoint=archived.loc[period, "midpoint"],
                change=changes[block, category],
                low=change_low[block, category] if block != reference else np.nan,
                high=change_high[block, category] if block != reference else np.nan,
            ))
    levels = pd.DataFrame(summary).sort_values(["group", "period"])
    relative_levels = pd.DataFrame(change_summary).sort_values(["group", "period"])
    levels.to_csv(HERE / "election_adjusted_rating_levels_4pre_4post.csv", index=False)
    relative_levels.to_csv(HERE / "election_adjusted_rating_changes_4pre_4post.csv", index=False)
    coefficients = pd.DataFrame([dict(term=name, **fit.lin(**{name: 1})) for name in regressors])
    coefficients.to_csv(HERE / "election_adjusted_rating_coefficients_4pre_4post.csv", index=False)
    print(relative_levels.to_json(orient="records"))


if __name__ == "__main__":
    run()
