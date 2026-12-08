"""Assemble the three mutually exclusive positioning groups from review checkpoints."""

from argparse import ArgumentParser
from pathlib import Path

import pandas as pd

from scan_three_group_reviews_2026_12_04 import ARCH, BAN, DAY, ELECTION, HERE, TARGETS, read_json


GROUPS = ["ME", "WPME", "Other MED"]
BABA = "baba ghanoush"


def read_checkpoints(checkpoints):
    files = sorted(checkpoints.glob("review-*.json.gz.json"))
    assert len(files) == 52, len(files)
    ratings, scores, first, first_text = set(), [], [], []
    for path in files:
        result = read_json(path)
        ratings.update(tuple(row) for row in result["ratings"])
        scores.extend(result["scores"])
        first.extend(result["first"])
        first_text.extend(result["first_text"])
    return ratings, scores, first, first_text


def classify(first, first_text, strict_other=False, me_requires_pre_ban=False,
             wpme_requires_pre_ban=True, exclude_zaalouk=False):
    ids = set(TARGETS.read_text(encoding="ascii").splitlines())
    roster = pd.read_csv(HERE / "positioning_restart/metadata_food_businesses.csv",
                         usecols=["gmap_id", "primary_category"]).set_index("gmap_id").loc[sorted(ids)]
    med = roster.primary_category.str.casefold().eq("mediterranean restaurant")
    assert (int(med.sum()), int((~med).sum())) == (5442, 2412)
    mentions = pd.DataFrame(first, columns=["gmap_id", "dish", "time"]).groupby(["gmap_id", "dish"]).time.min()
    earliest = mentions.unstack().reindex(roster.index)
    first_written = pd.DataFrame(first_text, columns=["gmap_id", "time"]).groupby("gmap_id").time.min()
    excluded = ["hummus"]
    if exclude_zaalouk:
        excluded.append("zaalouk")
    first_dip = earliest.drop(columns=excluded, errors="ignore").min(axis=1)
    any_dip = first_dip.notna()
    pre_ban_dip = first_dip.lt(BAN)
    me_dip = pre_ban_dip if me_requires_pre_ban else any_dip
    wpme_dip = pre_ban_dip if wpme_requires_pre_ban else any_dip
    roster["group"] = pd.NA
    roster.loc[~med & me_dip, "group"] = "ME"
    roster.loc[med & wpme_dip, "group"] = "WPME"
    no_food_evidence = first_dip.isna() if strict_other else earliest[BABA].isna()
    other = med & roster.group.isna() & no_food_evidence & first_written.reindex(roster.index).lt(BAN)
    roster.loc[other, "group"] = "Other MED"
    valid = roster.dropna(subset="group").copy()
    assert earliest.loc[other, BABA].isna().all()
    return valid, earliest


def county_crosswalk():
    geo = pd.read_csv(HERE / "expanded_positioning/metadata_with_geography.csv",
                      usecols=["gmap_id", "county_fips"], dtype={"county_fips": str})
    archive_geo = pd.read_csv(ARCH / "built/county_fips.csv", dtype=str,
                              usecols=["gmap_id", "county_fips"])
    crosswalk = pd.concat([geo, archive_geo], ignore_index=True).dropna(subset="county_fips")
    crosswalk["county"] = crosswalk.county_fips.str.split(".").str[0].str.zfill(5)
    crosswalk = crosswalk[crosswalk.county.str.fullmatch(r"\d{5}")]
    return crosswalk.drop_duplicates("gmap_id").set_index("gmap_id").county


def common_event_cohort(star):
    # The manuscript cohort requires ratings in the four weeks before the
    # election, between the election and ban, and in the six weeks after the ban.
    star = star[star.time.ge(ELECTION - 28 * DAY) & star.time.lt(BAN + 42 * DAY)]
    periods = pd.Series(0, index=star.index).mask(star.time.ge(ELECTION), 1).mask(star.time.ge(BAN), 2)
    seen = star.assign(period=periods).groupby("gmap_id").period.nunique()
    return seen.index[seen.eq(3)]


def prepare(checkpoints, output):
    ratings, scores, first, first_text = read_checkpoints(checkpoints)
    valid, earliest = classify(first, first_text)
    output.mkdir(parents=True, exist_ok=True)
    coverage = []
    for group in GROUPS:
        select = valid.index[valid.group.eq(group)]
        for dish in (BABA, "hummus"):
            coverage.append(dict(group=group, dish=dish, tagged=int(earliest.loc[select, dish].notna().sum()),
                                 classified=len(select)))
    pd.DataFrame(coverage).to_csv(output / "dish_counts.csv", index=False)

    valid["county"] = county_crosswalk().reindex(valid.index)
    print("Known geography by positioning:", valid.groupby("group").county.agg(["count", "size"]).to_dict(), flush=True)

    star = pd.DataFrame(sorted(ratings), columns=["gmap_id", "time", "rating"])
    star = star.join(valid[["group", "county"]], on="gmap_id", how="inner").dropna(subset="county")
    star["week"] = (star.time - BAN) // (7 * DAY)
    study = star[star.week.between(-4, 3)].copy()
    study["post"] = study.week.ge(0)
    side_count = study.groupby("gmap_id").post.nunique()
    study = study[study.gmap_id.isin(side_count.index[side_count.eq(2)])]
    cells = study.groupby(["gmap_id", "group", "county", "week"], as_index=False).rating.agg(
        mean_rating="mean", reviews="size")
    cells["restaurant"] = pd.factorize(cells.gmap_id)[0] + 1
    cells.drop(columns="gmap_id").to_csv(output / "weekly_cells.csv", index=False)

    cohort = valid.loc[common_event_cohort(star), ["group", "county"]]
    dictionary = pd.DataFrame(scores, columns=["gmap_id", "time", "score"])
    dictionary = dictionary.join(cohort, on="gmap_id", how="inner")
    out = []
    for end, label in [(ELECTION, "Pre-election"), (BAN, "Pre-ban")]:
        scored = dictionary[dictionary.time.lt(end)].groupby(
            ["gmap_id", "group", "county"], as_index=False).score.agg(mean_score="mean", scored_reviews="size")
        scored["period"] = label
        out.append(scored.drop(columns="gmap_id"))
    pd.concat(out, ignore_index=True).to_csv(output / "authenticity_cells.csv", index=False)
    print("Dishes:", pd.DataFrame(coverage).to_dict("records"), flush=True)
    print("Three-window cohort:", cohort.group.value_counts().to_dict(), flush=True)
    print("Weekly cohort:", cells.groupby("group").restaurant.nunique().to_dict(), flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("checkpoints", type=Path)
    parser.add_argument("output", type=Path)
    prepare(**vars(parser.parse_args()))
