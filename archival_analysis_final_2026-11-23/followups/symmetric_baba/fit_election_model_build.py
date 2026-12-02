"""Fit nested election models on the same baba-screened restaurant-periods."""
import numpy as np
import pandas as pd
from scipy.stats import t

from fit_models import HERE, paper, symmetric_election_data


def run():
    data = symmetric_election_data()
    data["intercept"] = 1.0
    data["post"] = data.bin.eq(0).astype(float)
    data["wpme"] = data.WP.astype(float)
    data["vote"] = paper.zscore(data.trump_share, "continuous")
    data["wpme_vote"] = data.wpme * data.vote
    data["post_vote"] = data.post * data.vote
    main_terms = ["After", "AfterZ"]
    specifications = [
        ("Pooled OLS", ["intercept", *main_terms, "wpme", "post", "vote", "wpme_vote", "post_vote"], []),
        ("Restaurant FE", main_terms + ["post", "post_vote"], ["rid"]),
        ("Add county × block FE", main_terms, ["rid", "cbe"]),
        ("Full model", main_terms + ["lnn"], ["rid", "cbe"]),
    ]
    baseline = pd.read_csv(HERE / "election_equal_blocks_regression.csv").query(
        "term == 'AfterZ' and pre_blocks == 5 and post_blocks == 1"
    ).iloc[0]
    rows = []
    for number, (name, terms, fe) in enumerate(specifications, 1):
        fit = paper.Fit(data, "y", terms, fe)
        estimate = fit.lin(AfterZ=1)
        radius = t.ppf(.975, fit.G - 1) * estimate["se"]
        rows.append(dict(column=number, model=name, **estimate,
                         low=estimate["est"] - radius, high=estimate["est"] + radius,
                         controls="lnn" in terms, restaurant_fe="rid" in fe, county_block_fe="cbe" in fe,
                         restaurant_blocks=fit.n, restaurants=data.gmap_id.nunique(),
                         wpme_restaurants=data.loc[data.WP, "gmap_id"].nunique(),
                         me_restaurants=data.loc[data.ME, "gmap_id"].nunique(),
                         counties=fit.G, reviews=int(data.n.sum())))
    result = pd.DataFrame(rows)
    full = result.iloc[-1]
    for metric in ["est", "se", "p", "low", "high"]:
        assert np.isclose(full[metric], baseline[metric], atol=1e-10, rtol=0)
    assert result.restaurant_blocks.eq(baseline.periods).all() and result.counties.eq(baseline.counties).all()
    result.to_csv(HERE / "election_model_build.csv", index=False)
    print(result.to_string(index=False))


if __name__ == "__main__":
    run()
