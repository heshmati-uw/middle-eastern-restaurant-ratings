"""Build six-week ratings cells from the final sample and manuscript windows."""

from argparse import ArgumentParser
from pathlib import Path

import pandas as pd

from audit_missing_mena_cuisines_2026_12_06 import final_sample
from prepare_122_day_figures_2026_12_04 import restaurant_block_ratings
from prepare_three_group_figures_2026_12_04 import read_checkpoints
from scan_three_group_reviews_2026_12_04 import BAN, DAY, ELECTION, ELECTION_START, ELECTION_STOP


def prepare(evidence, windows, output):
    sample = final_sample(evidence).sort_index()
    sample["restaurant"] = range(1, len(sample) + 1)
    ratings, _, _, _ = read_checkpoints(windows)
    reviews = pd.DataFrame(sorted(ratings), columns=["gmap_id", "time", "rating"]).join(
        sample.group, on="gmap_id", how="inner")
    assert len(reviews) == 62164
    assert reviews.groupby("group").size().to_dict() == {"ME": 24915, "WPME": 37249}

    cells = pd.concat([
        restaurant_block_ratings(reviews, ELECTION_START, ELECTION, 42),
        restaurant_block_ratings(reviews, ELECTION, BAN, 42, anchor_at_start=True),
        restaurant_block_ratings(reviews, BAN, ELECTION_STOP, 42, anchor_at_start=True),
    ]).reset_index().join(sample[["restaurant", "county"]], on="gmap_id")
    dates = sorted(cells.start.unique())
    assert len(dates) == 6
    cells["block"] = cells.start.map({date: i for i, date in enumerate(dates, -3)})
    assert cells.restaurant.nunique() == 1741 and cells.reviews.sum() == len(reviews)
    assert cells.groupby("restaurant").block.nunique().min() >= 3
    cells["days"] = (cells.end - cells.start) // DAY
    cells["midpoint"] = cells.start + (cells.end - cells.start - DAY) // 2
    for date in ("start", "end", "midpoint"):
        cells[date] = pd.to_datetime(cells[date], unit="ms", utc=True).dt.date
    output.mkdir(parents=True, exist_ok=True)
    cells.drop(columns="gmap_id").to_csv(output / "restaurant_six_week_blocks.csv", index=False)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("evidence", "windows", "output"):
        parser.add_argument(name, type=Path)
    prepare(**vars(parser.parse_args()))
