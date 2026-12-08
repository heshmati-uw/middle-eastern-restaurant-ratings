"""Tabulate archival cohort construction from the private, rebuilt input files."""

from argparse import ArgumentParser
from pathlib import Path

import pandas as pd

from audit_missing_mena_cuisines_2026_12_06 import final_sample
from prepare_three_group_figures_2026_12_04 import classify, county_crosswalk, read_checkpoints
from scan_three_group_reviews_2026_12_04 import ARCH, ELECTION, HERE, TARGETS, read_json


def report(evidence, windows, output):
    _, _, first, first_text = read_checkpoints(evidence)
    classified, earliest = classify(first, first_text, strict_other=True, wpme_requires_pre_ban=False,
                                    exclude_zaalouk=True)
    screened = classified.loc[classified.group.isin(["ME", "WPME"])]
    returns = pd.read_csv(ARCH / "inputs/medsl-countypres-2000-2016.csv").dropna(subset=["FIPS"])
    returns = returns.loc[returns.year.eq(2016)].copy()
    returns["fips"] = returns.FIPS.astype(int).astype(str).str.zfill(5).replace({"36000": "29095"})
    valid_counties = set(returns.loc[returns.candidate.eq("Donald Trump"), "fips"]) & set(
        returns.groupby("fips").candidatevotes.sum().loc[lambda data: data.gt(0)].index)
    fips = county_crosswalk().reindex(screened.index)
    final = final_sample(evidence)
    census_root = HERE / "positioning_restart"
    census = read_json(census_root / "metadata_audit.json")
    targets = TARGETS.read_text(encoding="ascii").splitlines()
    roster = pd.read_csv(census_root / "metadata_food_businesses.csv", usecols=["gmap_id", "primary_category"])
    med = roster.set_index("gmap_id").loc[targets].primary_category.str.casefold().eq("mediterranean restaurant")
    ratings, _, _, _ = read_checkpoints(windows)
    reviews = pd.DataFrame(list(ratings), columns=["gmap_id", "time", "rating"]).join(
        final.group, on="gmap_id", how="inner")
    summary = pd.DataFrame([
        {"step": "Raw listing records", "total": census["metadata_rows"]},
        {"step": "Unique restaurant listings", "total": census["restaurant_businesses"]},
        {"step": "Eligible primary labels", "ME": int((~med).sum()), "WPME": int(med.sum())},
        {"step": "Five-dish screen", **screened.group.value_counts().to_dict()},
        {"step": "Usable county return", **screened.loc[fips.isin(valid_counties)].group.value_counts().to_dict()},
        {"step": "Ratings coverage", **final.group.value_counts().to_dict()},
        {"step": "Ratings in the two windows", **reviews.group.value_counts().to_dict()},
    ])
    summary["total"] = summary.total.fillna(summary[["ME", "WPME"]].sum(axis=1))
    count_columns = ["ME", "WPME", "total"]
    summary[count_columns] = summary[count_columns].astype("Int64")
    assert summary.total.tolist() == [4989684, 622667, 7854, 3156, 3151, 1741, 62164]
    output.mkdir(parents=True, exist_ok=True)
    summary.to_csv(output / "sample_funnel.csv", index=False)
    final.groupby(["group", "primary_category"]).size().rename("restaurants").to_csv(
        output / "final_primary_categories.csv")
    qualifying = earliest.reindex(final.index).drop(columns=["hummus", "zaalouk"], errors="ignore")
    qualifying.notna().join(final.group).groupby("group").sum().to_csv(output / "final_dish_counts.csv")
    periods = reviews.time.ge(ELECTION).map({True: "post", False: "pre"})
    reviews.groupby([periods.rename("period"), "group"]).size().rename("ratings").to_csv(
        output / "ratings_by_period.csv")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for argument in ("evidence", "windows", "output"):
        parser.add_argument(argument, type=Path)
    report(**vars(parser.parse_args()))
