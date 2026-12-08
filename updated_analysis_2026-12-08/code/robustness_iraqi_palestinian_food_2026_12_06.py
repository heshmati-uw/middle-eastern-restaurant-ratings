"""Expand the shared five-dish eligibility screen with explicit Iraqi or Palestinian food cues."""

from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
from pathlib import Path
import shutil

import pandas as pd

import audit_missing_mena_cuisines_2026_12_06 as audit
from prepare_122_day_figures_2026_12_04 import restaurant_pairs
from prepare_three_group_figures_2026_12_04 import classify, common_event_cohort, county_crosswalk, read_checkpoints
from scan_three_group_reviews_2026_12_04 import ARCH, HERE, TARGETS


def cohorts(evidence):
    ratings, _, first, text = read_checkpoints(evidence)
    rows = pd.DataFrame(list(ratings), columns=["gmap_id", "time", "rating"])
    common = common_event_cohort(rows).intersection(TARGETS.read_text(encoding="ascii").splitlines())
    metadata = pd.read_csv(HERE / "positioning_restart/metadata_food_businesses.csv",
                           usecols=["gmap_id", "primary_category", "name"]).set_index("gmap_id").reindex(common)
    metadata["group"] = metadata.primary_category.str.casefold().eq("mediterranean restaurant").map({True: "WPME", False: "ME"})
    metadata = metadata.join(county_crosswalk().rename("county"))
    votes = pd.read_csv(ARCH / "inputs/medsl-countypres-2000-2016.csv").dropna(subset="FIPS")
    votes = votes.loc[votes.year.eq(2016)].copy()
    votes["fips"] = votes.FIPS.astype(int).astype(str).str.zfill(5).replace({"36000": "29095"})
    valid = set(votes.loc[votes.candidate.eq("Donald Trump"), "fips"]) & set(
        votes.groupby("fips").candidatevotes.sum().loc[lambda total: total.gt(0)].index)
    metadata = metadata.loc[metadata.county.isin(valid)]
    old, _ = classify(first, text, strict_other=True, wpme_requires_pre_ban=False, exclude_zaalouk=True)
    original = metadata.loc[metadata.index.intersection(old.index[old.group.isin(["ME", "WPME"])])]
    assert original.group.value_counts().to_dict() == {"WPME": 1079, "ME": 662}
    assert original.county.nunique() == 336
    return original, metadata.drop(index=original.index)


def extract(out, original, candidates, workers):
    out.mkdir(parents=True, exist_ok=True)
    print("Original sample:", original.group.value_counts().to_dict(), flush=True)
    print("Additional ratings-eligible restaurants to screen:", candidates.group.value_counts().to_dict(), flush=True)
    targets = out / "target_ids.txt"
    targets.write_text("\n".join(sorted(candidates.index)) + "\n", encoding="ascii")
    names = candidates.name.fillna("").map(audit.normalize).to_dict()
    signature = sha256(Path(audit.__file__).read_bytes() + targets.read_bytes()).hexdigest()
    sources = sorted(audit.RAW.glob("review-*.json.gz"), key=lambda p: -p.stat().st_size)
    assert len(sources) == 52
    rg = shutil.which("rg")
    if rg is None:
        raise RuntimeError("The review scan requires ripgrep (rg).")
    rows = set()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = {pool.submit(audit.scan_archive, path, out, targets, names, rg, signature): path for path in sources}
        for n, job in enumerate(as_completed(jobs), 1):
            result = job.result()
            rows.update(tuple(row) for row in result["matches"] if row[3] in {"Palestine", "Iraq"})
            print(f"{n}/52 {jobs[job].name}", flush=True)
    reviews = pd.DataFrame(sorted(rows), columns=["gmap_id", "time", "review_key", "country", "phrase", "context"])
    reviews = reviews.join(candidates[["name", "group"]], on="gmap_id")
    reviews.to_csv(out / "candidate_reviews_private.csv", index=False)
    print("Candidate restaurants with a mention:", reviews.groupby(["country", "group"]).gmap_id.nunique().to_dict(), flush=True)


def assemble(out, original, candidates, audited, windows):
    decisions = pd.read_csv(audited)
    assert not decisions.duplicated(["gmap_id", "country"]).any()
    assert set(decisions.country) <= {"Palestine", "Iraq"}
    assert set(decisions.gmap_id) <= set(candidates.index)
    shortlist = pd.read_csv(out / "candidate_reviews_private.csv")
    assert set(zip(decisions.gmap_id, decisions.country)) <= set(zip(shortlist.gmap_id, shortlist.country))
    retained = candidates.loc[sorted(set(decisions.gmap_id))]
    expanded = pd.concat([original, retained])
    ratings, _, _, _ = read_checkpoints(windows)
    pairs = restaurant_pairs(list(ratings), expanded, "rating")
    assert len(pairs) == len(expanded)
    pairs.to_csv(out / "ratings_pairs.csv", index=False)
    membership = decisions.join(candidates.group, on="gmap_id")
    print("Added by evidence:", membership.groupby(["group", "country"]).gmap_id.nunique().to_dict(), flush=True)
    print("Unique additions:", retained.group.value_counts().to_dict(), flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--evidence", type=Path, default=Path("tmp/three_group_reviews_2026_12_04"))
    parser.add_argument("--windows", type=Path, default=Path("tmp/three_group_122_day_reviews_2026_12_04"))
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--audited", type=Path, help="CSV with gmap_id and country for context-verified matches.")
    args = parser.parse_args()
    original, candidates = cohorts(args.evidence)
    if args.audited:
        assemble(args.out, original, candidates, args.audited, args.windows)
    else:
        extract(args.out, original, candidates, args.workers)
