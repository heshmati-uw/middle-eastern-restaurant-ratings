"""Count explicit secondary cuisine categories among WPME in the primary election sample."""

from collections import Counter, defaultdict
import gzip
import json

import pandas as pd

from fit_models import BASE, HERE, symmetric_election_data
from scan import KEY, SRC

RULES = HERE / "secondary_cuisine_categories.json"


def read_category_lists(wpme):
    ids = {restaurant.encode(): restaurant for restaurant in wpme}
    lists = defaultdict(set)
    files = sorted(SRC.glob("meta-*.json.gz"))
    assert len(files) == 52
    for path in files:
        with gzip.open(path, "rb") as source:
            for line in source:
                i = line.rfind(KEY)
                if i < 0:
                    continue
                i += len(KEY)
                restaurant = ids.get(line[i:line.find(b'"', i)])
                if restaurant is None:
                    continue
                data = json.loads(line)
                categories = tuple(str(label).strip().casefold() for label in (data.get("category") or []))
                if categories and categories[0] == wpme[restaurant]:
                    lists[restaurant].add(categories[1:])
    return lists


def run():
    main = symmetric_election_data().query("bin >= -4 and WP").drop_duplicates("gmap_id").set_index("gmap_id")
    frozen = pd.read_csv(BASE / "frozen/restaurants.csv").set_index("gmap_id")
    primary = frozen.loc[main.index, "first_category"].str.strip().str.casefold().to_dict()
    assert len(primary) == 1363 and set(primary.values()) == {"mediterranean restaurant"}
    allowed = json.loads(RULES.read_text(encoding="utf-8"))["WPME_qualifying_secondary_categories"]
    labels = {category.casefold(): category for category in allowed}
    lists = read_category_lists(primary)
    status, mentions = Counter(), Counter()
    for restaurant in primary:
        if not lists[restaurant]:
            status["Missing matching category record"] += 1
            continue
        classifications = {frozenset(labels[c] for c in categories if c in labels) for categories in lists[restaurant]}
        assert len(classifications) == 1, "Conflicting explicit labels in duplicate category records"
        (explicit,) = classifications
        status["Has explicit secondary label" if explicit else "No explicit secondary label"] += 1
        mentions.update(explicit)
    labels_summary = pd.DataFrame([
        dict(secondary_status=label, restaurants=status[label], percent=100 * status[label] / len(primary))
        for label in ("Has explicit secondary label", "No explicit secondary label", "Missing matching category record")
    ])
    labels_summary.to_csv(HERE / "wpme_secondary_categories_4_1.csv", index=False)
    frequencies = pd.DataFrame(mentions.most_common(), columns=["secondary_label", "restaurants"])
    frequencies = frequencies.sort_values(["restaurants", "secondary_label"], ascending=[False, True])
    frequencies.to_csv(HERE / "wpme_secondary_label_frequencies_4_1.csv", index=False)
    print(labels_summary.to_string(index=False))
    print(frequencies.head(10).to_string(index=False))


if __name__ == "__main__":
    run()
