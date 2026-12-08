"""Prepare paired restaurant outcomes for the two 122-day election windows."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

import pandas as pd

from prepare_three_group_figures_2026_12_04 import (
    classify, common_event_cohort, county_crosswalk, read_checkpoints,
)
from scan_three_group_reviews_2026_12_04 import (
    BAN, DAY, ELECTION, ELECTION_START, ELECTION_STOP, RATING_START, RATING_STOP,
)


def restaurant_pairs(reviews, cohort, value):
    data = pd.DataFrame(reviews, columns=["gmap_id", "time", value])
    data = data.join(cohort[["group", "county"]], on="gmap_id", how="inner")
    data.loc[data.group.eq("Other MED"), "group"] = "MED"
    data["period"] = data.time.ge(ELECTION).map({False: "pre", True: "post"})
    summary = data.groupby(["gmap_id", "group", "county", "period"])[value].agg(
        mean="mean", reviews="size").unstack("period")
    paired = summary.dropna().reset_index()
    paired.columns = [part if not period else f"{part}_{period}" for part, period in paired.columns]
    return paired.drop(columns="gmap_id")


def restaurant_block_ratings(data, start, stop, days, *, anchor_at_start=False):
    period = data.loc[data.time.ge(start) & data.time.lt(stop)].copy()
    length = days * DAY
    if anchor_at_start:
        period["start"] = start + ((period.time - start) // length) * length
        period["end"] = (period.start + length).clip(upper=stop)
    else:
        period["end"] = stop - ((stop - 1 - period.time) // length) * length
        period["start"] = (period.end - length).clip(lower=start)
    return period.groupby(["start", "end", "group", "gmap_id"]).rating.agg(
        mean_rating="mean", reviews="size")


def weekly_rating_means(ratings, cohort):
    groups = cohort.loc[cohort.group.isin(["ME", "WPME"]), "group"]
    data = ratings.join(groups, on="gmap_id", how="inner")
    windows = (ELECTION_START, ELECTION, BAN, ELECTION_STOP)
    summaries = []
    for start, stop in zip(windows, windows[1:]):
        by_restaurant = restaurant_block_ratings(data, start, stop, 7)
        summaries.append(by_restaurant.groupby(level=["start", "end", "group"]).agg(
            mean_rating=("mean_rating", "mean"), restaurants=("reviews", "size"),
            reviews=("reviews", "sum")).reset_index())
    result = pd.concat(summaries, ignore_index=True)
    assert result.reviews.sum() == len(data)
    result["days"] = (result.end - result.start) // DAY
    result["midpoint"] = result.start + (result.end - result.start - DAY) // 2
    for field in ("start", "end", "midpoint"):
        result[field] = pd.to_datetime(result[field], unit="ms", utc=True).dt.date
    return result


def event_study_ratings(ratings, cohort, earliest, exclude_zaalouk):
    sample = cohort.loc[cohort.group.isin(["ME", "WPME"])].copy()
    sample["restaurant"] = range(1, len(sample) + 1)
    dishes = [dish for dish in earliest.columns
              if dish != "hummus" and not (exclude_zaalouk and dish == "zaalouk")]
    sample["first_dish"] = earliest[dishes].min(axis=1).reindex(sample.index)
    assert sample.first_dish.notna().all()
    data = ratings.join(sample.group, on="gmap_id", how="inner")
    result = []
    for event, start, shock, stop in (
        ("Election", ELECTION_START, ELECTION, BAN),
        ("Travel ban", ELECTION, BAN, ELECTION_STOP),
    ):
        pre = restaurant_block_ratings(data, start, shock, 14)
        post = restaurant_block_ratings(data, shock, stop, 14, anchor_at_start=True)
        blocks = pd.concat([pre, post]).reset_index().join(
            sample[["restaurant", "county", "first_dish"]], on="gmap_id")
        blocks["event"] = event
        blocks["pre_event_dish"] = blocks.first_dish.lt(shock).astype(int)
        starts = sorted(blocks.start.unique())
        block_index = {date: i for i, date in enumerate(starts, start=-sum(date < shock for date in starts))}
        blocks["block"] = blocks.start.map(block_index)
        assert blocks.restaurant.nunique() == len(sample)
        assert blocks.groupby("restaurant").block.agg("min").lt(0).all()
        assert blocks.groupby("restaurant").block.agg("max").ge(0).all()
        assert blocks.reviews.sum() == data.time.between(start, stop - 1).sum()
        for field in ("start", "end"):
            blocks[field] = pd.to_datetime(blocks[field], unit="ms", utc=True).dt.date
        result.append(blocks.drop(columns=["gmap_id", "first_dish"]))
    return pd.concat(result, ignore_index=True)


def prepare(evidence, windows, out, symmetric_pre_ban=False, symmetric_any_year=False,
            exclude_zaalouk=False, weekly_ratings=False, event_study=False):
    old_ratings, old_scores, first, first_text = read_checkpoints(evidence)
    ratings, scores, _, _ = read_checkpoints(windows)
    assert all(ELECTION_START <= row[1] < ELECTION_STOP for row in ratings)
    assert all(ELECTION_START <= row[1] < ELECTION_STOP for row in scores)
    assert old_ratings == {row for row in ratings if RATING_START <= row[1] < RATING_STOP}
    assert Counter(tuple(row) for row in old_scores if row[1] >= ELECTION_START) == Counter(
        tuple(row) for row in scores if row[1] < BAN)
    print("Overlapping raw rating and authenticity records match the previous review extraction.")

    roster, earliest = classify(first, first_text, strict_other=True,
                                me_requires_pre_ban=symmetric_pre_ban,
                                wpme_requires_pre_ban=not symmetric_any_year,
                                exclude_zaalouk=exclude_zaalouk)
    roster["county"] = county_crosswalk().reindex(roster.index)
    roster = roster.dropna(subset="county")
    rating_records = pd.DataFrame(list(ratings), columns=["gmap_id", "time", "rating"])
    rating_records = rating_records[rating_records.gmap_id.isin(roster.index)]
    cohort = roster.loc[common_event_cohort(rating_records)]
    print("Eligible restaurant counts:", cohort.group.value_counts().to_dict())
    out.mkdir(parents=True, exist_ok=True)
    if weekly_ratings:
        weekly_rating_means(rating_records, cohort).to_csv(out / "weekly_rating_means.csv", index=False)
    if event_study:
        event_study_ratings(rating_records, cohort, earliest, exclude_zaalouk).to_csv(
            out / "restaurant_event_blocks.csv", index=False)
    for name, source, value in (("ratings", list(ratings), "rating"), ("authenticity", scores, "score")):
        pairs = restaurant_pairs(source, cohort, value)
        if name == "ratings":
            assert len(pairs) == len(cohort)
        print(name, pairs.groupby("group")[["reviews_pre", "reviews_post"]].agg(["size", "sum"]).to_string())
        pairs.to_csv(out / f"{name}_pairs.csv", index=False)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for argument in ("evidence", "windows", "out"):
        parser.add_argument(argument, type=Path)
    timing = parser.add_mutually_exclusive_group()
    timing.add_argument("--symmetric-pre-ban", action="store_true",
                        help="Require a dish mention before the ban in both ME and WPME.")
    timing.add_argument("--symmetric-any-year", action="store_true",
                        help="Accept a dish mention in any review year in both ME and WPME.")
    parser.add_argument("--exclude-zaalouk", action="store_true",
                        help="Omit zaalouk from the qualifying dish screen in both groups.")
    parser.add_argument("--weekly-ratings", action="store_true",
                        help="Also aggregate weekly ratings for the final ME and WPME cohorts.")
    parser.add_argument("--event-study", action="store_true",
                        help="Also build the restaurant-by-two-week panel for both events.")
    prepare(**vars(parser.parse_args()))
