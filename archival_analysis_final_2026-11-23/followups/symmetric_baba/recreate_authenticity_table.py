"""Recreate the explicit cuisine-authenticity table using pre-election reviews."""

from collections import Counter

import pandas as pd

from compare_authenticity import (
    CUISINES, NEGATION, authenticity_pattern, pre_election_authentic_candidates, review_counts,
)
from fit_models import HERE, symmetric_election_data

ROWS = {
    "Any Middle Eastern cuisine": CUISINES,
    "Middle Eastern": r"middle[- ]eastern?",
    "Lebanese": r"lebanese|lebanon",
    "Turkish": r"turkish",
    "Arab or Arabic": r"arab(?:ic|ian)?",
    "Persian or Iranian": r"persian|iranian",
    "Mediterranean": r"mediterr?anean",
    "Greek": r"greek",
}


def run():
    cohort = (symmetric_election_data().query("bin >= -4")
              .drop_duplicates("gmap_id").set_index("gmap_id")[["WP"]])
    assert len(cohort) == 2246
    counts = review_counts(set(cohort.index))
    observed = cohort.join(counts[["text_reviews"]]).query("text_reviews > 0")
    assert observed.WP.sum() == 1342 and (~observed.WP).sum() == 868
    patterns = {name: authenticity_pattern(words) for name, words in ROWS.items()}
    by_phrase = {name: Counter() for name in ROWS}
    seen = set()
    for row in pre_election_authentic_candidates(set(observed.index)):
        text = row["text"]
        if NEGATION.search(text):
            continue
        matched = [name for name, pattern in patterns.items() if pattern.search(text)]
        if not matched:
            continue
        key = tuple(row[k] for k in ("gmap_id", "time_ms", "rating", "user_id"))
        if key in seen:
            continue
        seen.add(key)
        for name in matched:
            by_phrase[name][row["gmap_id"]] += 1

    rows = []
    for phrase, hits in by_phrase.items():
        for is_wpme, group in ((True, "WPME"), (False, "ME")):
            exposure = observed.loc[observed.WP.eq(is_wpme), "text_reviews"]
            matched = exposure.index.to_series().map(hits).fillna(0).astype(int)
            assert matched.le(exposure).all()
            rows.append(dict(
                phrase=phrase, group=group, reviews=int(matched.sum()),
                restaurants=int(matched.gt(0).sum()),
                percent_restaurants=100 * matched.gt(0).mean(),
                mentions_per_1000=1000 * matched.div(exposure).mean(),
                restaurants_with_text=len(exposure),
            ))
    output = pd.DataFrame(rows)
    prior = pd.read_csv(HERE / "authenticity_4_1_summary.csv").query("metric == 'explicit_per_1000'").set_index("group")
    any_cuisine = output[output.phrase.eq("Any Middle Eastern cuisine")].set_index("group")
    assert any_cuisine.reviews.eq(prior.explicit_reviews).all()
    assert any_cuisine.mentions_per_1000.sub(prior["mean"]).abs().max() < 1e-10
    output.to_csv(HERE / "authenticity_table_3_pre_election.csv", index=False)
    print(output.to_json(orient="records"))


if __name__ == "__main__":
    run()
