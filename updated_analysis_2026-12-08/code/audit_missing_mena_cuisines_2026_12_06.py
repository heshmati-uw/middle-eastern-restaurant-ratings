"""Audit secondary cuisine labels and explicit cuisine phrases in the final ratings sample."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
from threading import Thread

import pandas as pd

from archive_sources import MENA, RAW, normalize
from prepare_three_group_figures_2026_12_04 import classify, common_event_cohort, county_crosswalk, read_checkpoints
from scan_three_group_reviews_2026_12_04 import ARCH, HERE


COUNTRIES = ["Algeria", "Bahrain", "Cyprus", "Djibouti", "Iraq", "Israel", "Jordan", "Kuwait",
             "Libya", "Oman", "Palestine", "Qatar", "Saudi Arabia", "Somalia", "Sudan", "Tunisia",
             "Turkey", "United Arab Emirates"]
EXTRA = {"Djibouti": "djiboutian", "Israel": "israeli", "Turkey": "turkish"}
ALIASES = {country: (MENA.get(country) or EXTRA[country]).split("|") for country in COUNTRIES}
ALIASES["United Arab Emirates"].append("emirian")
COUNTRY_BY_ALIAS = {alias: country for country, aliases in ALIASES.items() for alias in aliases}
NAMES = {normalize(country): country for country in COUNTRIES}
NAMES.update({"turkiye": "Turkey", "uae": "United Arab Emirates", "u a e": "United Arab Emirates", "west bank": "Palestine"})
ALL_NAMES = sorted(set(COUNTRY_BY_ALIAS) | NAMES.keys(), key=len, reverse=True)
GATE = re.compile(r"\b(?:" + "|".join(map(re.escape, ALL_NAMES)) + r"|türkiye)\b", re.IGNORECASE)
DEMONYM = "|".join(map(re.escape, sorted(COUNTRY_BY_ALIAS, key=len, reverse=True)))
PLACE = "|".join(map(re.escape, sorted(NAMES, key=len, reverse=True)))
CUISINE = (r"food|cuisine|cooking|dishes?|menu|fare|flavou?rs?|specialt(?:y|ies)|restaurant|style"
           r"|coffee|tea|desserts?|sweets?|delight|baklava|(?:sh|sch)awarma|k[ae]b[ao]bs?"
           r"|falafel|hummus|bread|pita|salads?|salatim|couscous|rice|pizzas?|breakfast|pastr(?:y|ies)"
           r"|soup|stew|grill|barbecue|bbq|sandwich(?:es)?|lahmacun|pide|schnitzel|bourekas|spices?")
CUISINE_MODIFIER = re.compile(rf"\b(?P<alias>{DEMONYM})\s+(?:(?:style\s+)?(?:{CUISINE}))\b")
CUISINE_PLACE = re.compile(rf"\b(?:{CUISINE})\s+(?:from|of|inspired by)\s+(?P<place>{PLACE})\b")
SECONDARY = re.compile(rf"^(?P<alias>{DEMONYM}) restaurant$")


def final_sample(checkpoints):
    records, _, first, text = read_checkpoints(checkpoints)
    roster, _ = classify(first, text, strict_other=True, wpme_requires_pre_ban=False, exclude_zaalouk=True)
    geo = county_crosswalk()
    returns = pd.read_csv(ARCH / "inputs/medsl-countypres-2000-2016.csv",
                          usecols=["year", "FIPS", "candidate", "candidatevotes"]).dropna(subset=["FIPS"])
    returns = returns.loc[returns.year.eq(2016)].copy()
    returns["fips"] = returns.FIPS.astype(int).astype(str).str.zfill(5).replace({"36000": "29095"})
    vote_counties = set(returns.loc[returns.candidate.eq("Donald Trump"), "fips"]) & set(
        returns.groupby("fips").candidatevotes.sum().loc[lambda x: x.gt(0)].index)
    ratings = pd.DataFrame(list(records), columns=["gmap_id", "time", "rating"])
    eligible = common_event_cohort(ratings)
    sample = roster.loc[roster.index.intersection(eligible)].join(geo.rename("county"))
    sample = sample.loc[sample.group.isin(["ME", "WPME"]) & sample.county.isin(vote_counties)]
    assert sample.group.value_counts().to_dict() == {"WPME": 1079, "ME": 662}
    assert sample.county.nunique() == 336
    return sample


def listing_evidence(sample):
    metadata = pd.read_csv(HERE / "positioning_restart/metadata_food_businesses.csv",
                           usecols=["gmap_id", "name", "all_categories"]).set_index("gmap_id").loc[sample.index]
    secondary = defaultdict(set)
    for business, categories in metadata.all_categories.items():
        for label in json.loads(categories)[1:]:
            match = SECONDARY.fullmatch(normalize(label))
            if match:
                secondary[COUNTRY_BY_ALIAS[match["alias"]], sample.group[business]].add(business)
    return secondary, metadata.name.fillna("").map(normalize).to_dict()


def scan_archive(path, destination, targets, names, rg, signature):
    out = destination / (path.name + ".json")
    stat = path.stat()
    key = [signature, stat.st_size, stat.st_mtime_ns]
    if out.exists():
        previous = json.loads(out.read_text(encoding="utf-8"))
        if previous["signature"] == key:
            return previous

    process = subprocess.Popen([rg, "--no-config", "--text", "--fixed-strings", "-f", str(targets), "-"],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    failures = []

    def feed():
        try:
            with gzip.open(path, "rb") as source:
                shutil.copyfileobj(source, process.stdin, 4 * 1024 * 1024)
        except OSError as error:
            failures.append(str(error))
        finally:
            process.stdin.close()

    feeder = Thread(target=feed)
    feeder.start()
    counts, matches = Counter(), []
    for line in process.stdout:
        review = json.loads(line)
        gid, time, stars = review.get("gmap_id"), review.get("time"), review.get("rating")
        text = review.get("text")
        if (gid not in names or not isinstance(time, (int, float)) or time <= 0 or stars not in (1, 2, 3, 4, 5)
                or not isinstance(text, str) or not text.strip()):
            continue
        counts[gid] += 1
        if not GATE.search(text):
            continue
        digest = sha256((str(review.get("user_id") or "") + "\x00" + text).encode()).hexdigest()
        for clause in re.split(r"[.!?;\n]+", text):
            cleaned = normalize(clause)
            if names[gid]:
                cleaned = re.sub(rf"\b{re.escape(names[gid])}\b", " ", cleaned)
            for pattern, lookup, label in ((CUISINE_MODIFIER, COUNTRY_BY_ALIAS, "alias"),
                                           (CUISINE_PLACE, NAMES, "place")):
                for hit in pattern.finditer(cleaned):
                    matches.append([gid, int(time), digest, lookup[hit[label]], hit.group(), clause.strip()])
    feeder.join()
    error = process.stderr.read().decode(errors="replace")
    if process.wait() not in (0, 1) or failures or error:
        raise RuntimeError(f"{path.name}: {failures} {error}")
    result = dict(signature=key, text_counts=dict(counts), matches=matches)
    temporary = out.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    temporary.replace(out)
    return result


def main(out, checkpoints, workers):
    sample = final_sample(checkpoints)
    secondary, names = listing_evidence(sample)
    print("Secondary cuisine labels:", {key: len(ids) for key, ids in secondary.items()}, flush=True)
    out.mkdir(parents=True, exist_ok=True)
    targets = out / "target_ids.txt"
    targets.write_text("\n".join(sample.index) + "\n", encoding="ascii")
    signature = sha256(Path(__file__).read_bytes() + targets.read_bytes()).hexdigest()
    paths = sorted(RAW.glob("review-*.json.gz"), key=lambda p: -p.stat().st_size)
    assert len(paths) == 52
    rg = shutil.which("rg")
    if rg is None:
        raise RuntimeError("The audit requires ripgrep (rg).")
    text_counts, matches = Counter(), set()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = {pool.submit(scan_archive, path, out, targets, names, rg, signature): path for path in paths}
        for i, job in enumerate(as_completed(jobs), 1):
            result = job.result()
            text_counts.update(result["text_counts"])
            matches.update(tuple(row) for row in result["matches"])
            print(f"{i}/52 {jobs[job].name}: {sum(result['text_counts'].values()):,} text reviews", flush=True)

    evidence = pd.DataFrame(sorted(matches), columns=["gmap_id", "time", "review_key", "country", "phrase", "context"])
    evidence["group"] = evidence.gmap_id.map(sample.group)
    evidence.to_csv(out / "review_candidates_private.csv", index=False)
    evidence_counts = evidence.groupby(["country", "group"]).gmap_id.nunique()
    summary = pd.DataFrame([dict(cuisine=country, group=group,
                                 secondary_n=len(secondary[country, group]), review_phrase_n=evidence_counts.get((country, group), 0))
                            for country in COUNTRIES for group in ("ME", "WPME")])
    summary.to_csv(out / "missing_cuisine_counts.csv", index=False)
    print(f"Text reviews scanned: {sum(text_counts.values()):,} across {len(text_counts):,} restaurants.", flush=True)
    print(summary.to_string(index=False), flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--checkpoints", type=Path, default=Path("tmp/three_group_reviews_2026_12_04"))
    parser.add_argument("--workers", type=int, default=10)
    main(**vars(parser.parse_args()))
