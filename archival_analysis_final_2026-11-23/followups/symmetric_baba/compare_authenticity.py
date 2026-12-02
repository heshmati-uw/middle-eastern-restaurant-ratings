"""Compare pre-election authenticity language in the primary election sample."""

import csv
import gzip
import re

import pandas as pd
from scipy.stats import t

from fit_models import BASE, CACHE, HERE, paper, symmetric_election_data

ELECTION_MS = int(pd.Timestamp("2016-11-08", tz="UTC").timestamp() * 1000)
CUISINES = (
    "lebanese|lebanon|persian|iranian|turkish|syrian|palestinian|egyptian|iraqi|"
    "jordanian|yemeni|yemenite|armenian|afghani?|moroccan|israeli|"
    "arab(?:ic|ian)?|middle[- ]eastern?"
)
def authenticity_pattern(cuisines):
    return re.compile(rf"authentic(?:ally)?\b[^.!?\n]{{0,40}}?\b(?:{cuisines})\b", re.I)


MENTION = authenticity_pattern(CUISINES)
NEGATION = re.compile(
    r"(?:\bnot\b|\bisn.?t\b|\bno\b|\bnothing\b|\bfar from\b|\bhardly\b|\bless\b|\bnever\b)"
    r"[^.!?]{0,25}authentic",
    re.I,
)


def review_counts(ids):
    parts = []
    paths = sorted((BASE / "built/continuum_scored").glob("*.csv.gz"))
    assert len(paths) == 52
    for path in paths:
        reviews = pd.read_csv(path, usecols=["gmap_id", "time_ms", "has_text", "score"])
        reviews = reviews[reviews.gmap_id.isin(ids) & reviews.time_ms.lt(ELECTION_MS)]
        assert reviews.loc[reviews.score.notna(), "has_text"].eq(1).all()
        parts.append(
            reviews.groupby("gmap_id").agg(
                text_reviews=("has_text", "sum"),
                scored_reviews=("score", "count"),
                score_sum=("score", "sum"),
            )
        )
    return pd.concat(parts).groupby(level=0).sum()


def pre_election_authentic_candidates(ids):
    old = sorted((BASE / "built/authentic_reviews").glob("*.csv.gz"))
    added = sorted((CACHE / "authenticity_additions").glob("*.csv.gz"))
    assert len(old) == len(added) == 52
    for path in old + added:
        with gzip.open(path, "rt", newline="", encoding="utf8") as handle:
            for row in csv.DictReader(handle):
                if row["gmap_id"] in ids and int(row["time_ms"]) < ELECTION_MS:
                    yield row


def explicit_counts(ids):
    counts = dict.fromkeys(ids, 0)
    for row in pre_election_authentic_candidates(ids):
        if MENTION.search(row["text"]) and not NEGATION.search(row["text"]):
            counts[row["gmap_id"]] += 1
    return pd.Series(counts, name="explicit_reviews").rename_axis("gmap_id")


def summarize(restaurants):
    means = []
    gaps = []
    for metric in ("dictionary_score", "explicit_per_1000", "any_explicit_percent"):
        eligible = restaurants.dropna(subset=[metric]).copy()
        for group, cells in eligible.groupby("WP", sort=False):
            means.append(dict(
                metric=metric, group="WPME" if group else "ME", mean=cells[metric].mean(),
                restaurants=len(cells), text_reviews=cells.text_reviews.sum(),
                scored_reviews=cells.scored_reviews.sum(), explicit_reviews=cells.explicit_reviews.sum(),
            ))
        eligible["intercept"] = 1.0
        eligible["wpme_indicator"] = eligible.WP.astype(float)
        fit = paper.Fit(eligible, metric, ["intercept", "wpme_indicator"], [])
        estimate = fit.lin(wpme_indicator=1)
        radius = t.ppf(.975, fit.G - 1) * estimate["se"]
        gaps.append(dict(metric=metric, **estimate, counties=fit.G,
                         low=estimate["est"] - radius, high=estimate["est"] + radius))
    return pd.DataFrame(means), pd.DataFrame(gaps)


def run():
    cohort = symmetric_election_data().query("bin >= -4")
    cohort = cohort.drop_duplicates("gmap_id").set_index("gmap_id")
    assert len(cohort) == 2246 and cohort.WP.sum() == 1363 and cohort.ME.sum() == 883
    ids = set(cohort.index)
    counts = review_counts(ids)
    restaurants = cohort.join(counts).join(explicit_counts(ids))
    for column in counts:
        restaurants[column] = restaurants[column].fillna(0)
    assert restaurants.explicit_reviews.le(restaurants.text_reviews).all()
    restaurants["dictionary_score"] = restaurants.score_sum.div(restaurants.scored_reviews.where(lambda n: n.gt(0)))
    eligible = restaurants.text_reviews.gt(0)
    restaurants["explicit_per_1000"] = 1000 * restaurants.explicit_reviews.div(restaurants.text_reviews.where(eligible))
    restaurants["any_explicit_percent"] = 100 * restaurants.explicit_reviews.gt(0).where(eligible)
    means, gaps = summarize(restaurants)
    means.to_csv(HERE / "authenticity_4_1_summary.csv", index=False)
    gaps.to_csv(HERE / "authenticity_4_1_gaps.csv", index=False)
    print(means.to_string(index=False))
    print(gaps.to_string(index=False))


if __name__ == "__main__":
    run()
