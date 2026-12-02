"""Date the first qualifying baba ghanoush review in the primary election cohort."""

from collections import Counter
import gzip
import json
from multiprocessing import Pool
import unicodedata

import pandas as pd

from fit_models import BASE, CACHE, HERE, symmetric_election_data
from scan import KEY, NEW, SRC


def initialize(ids):
    global RESTAURANTS
    RESTAURANTS = {g.encode(): g for g in ids}


def first_mentions(path):
    earliest, counts, seen = {}, Counter(), set()
    with gzip.open(path, "rb") as source:
        for line in source:
            i = line.rfind(KEY)
            if i < 0:
                continue
            i += len(KEY)
            restaurant = RESTAURANTS.get(line[i:line.find(b'"', i)])
            if restaurant is None:
                continue
            try:
                review = json.loads(line)
            except ValueError:
                continue
            time, stars = review.get("time"), review.get("rating")
            if not isinstance(time, (int, float)) or stars not in (1, 2, 3, 4, 5):
                continue
            time = int(time)
            key = restaurant, review.get("user_id"), time, stars
            if key in seen:
                continue
            seen.add(key)
            text = (review.get("text") or "").lower().replace("ı", "i").replace("’", "'")
            text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
            if NEW.search(text):
                counts[restaurant] += 1
                earliest[restaurant] = min(time, earliest.get(restaurant, time))
    return earliest, counts


def run():
    sample = symmetric_election_data().query("bin >= -4").drop_duplicates("gmap_id").set_index("gmap_id")
    assert (int(sample.WP.sum()), int(sample.ME.sum())) == (1363, 883)
    files = sorted(SRC.glob("review-*.json.gz"), key=lambda p: -p.stat().st_size)
    assert len(files) == 52
    earliest, counts = {}, Counter()
    print(f"Scanning {len(files)} archives for {len(sample):,} restaurants.", flush=True)
    with Pool(14, initializer=initialize, initargs=(sample.index,)) as pool:
        for n, (state_earliest, state_counts) in enumerate(pool.imap_unordered(first_mentions, files), 1):
            counts.update(state_counts)
            for restaurant, time in state_earliest.items():
                earliest[restaurant] = min(time, earliest.get(restaurant, time))
            if n % 10 == 0 or n == len(files):
                print(f"{n}/{len(files)} archives complete", flush=True)

    wpme = pd.read_csv(BASE / "built/consistent_baba/classification.csv").set_index("gmap_id").consistent_hits
    me = pd.read_csv(CACHE / "me_baba.csv").set_index("gmap_id")
    observed = pd.Series(counts).reindex(sample.index, fill_value=0)
    wpme_observed = observed.loc[sample.index[sample.WP]]
    me_observed = observed.loc[sample.index[sample.ME]]
    me = me.loc[me_observed.index]
    assert wpme_observed.eq(wpme.loc[wpme_observed.index]).all()
    new_only = me.archived_hits.eq(0)
    assert me_observed[new_only].eq(me.consistent_only_hits[new_only]).all()
    # The archived ME scan skipped expanded spellings for restaurants with a legacy hit.
    assert me_observed[~new_only].ge(me.archived_hits[~new_only]).all()
    sample["first_mention"] = pd.to_datetime(pd.Series(earliest).reindex(sample.index), unit="ms")
    sample["group"] = sample.WP.map({True: "WPME", False: "ME"})
    sample["when"] = "No matching review recovered"
    sample.loc[sample.first_mention.ge("2016-12-20"), "when"] = "After the 4/1 outcomes (Dec 20 onward)"
    sample.loc[sample.first_mention.between("2016-11-08", "2016-12-20", inclusive="left"), "when"] = "First post-election block (Nov 8–Dec 19)"
    sample.loc[sample.first_mention.lt("2016-11-08"), "when"] = "Before election day (through Nov 7)"
    order = [
        "Before election day (through Nov 7)",
        "First post-election block (Nov 8–Dec 19)",
        "After the 4/1 outcomes (Dec 20 onward)",
        "No matching review recovered",
    ]
    sample["when"] = pd.Categorical(sample.when, categories=order, ordered=True)
    summary = sample.groupby(["group", "when"], observed=False).size().rename("restaurants").reset_index()
    summary["percent"] = 100 * summary.restaurants / summary.groupby("group").restaurants.transform("sum")
    summary.to_csv(HERE / "baba_first_mention_4_1.csv", index=False)
    print(summary.to_string(index=False), flush=True)


if __name__ == "__main__":
    run()
