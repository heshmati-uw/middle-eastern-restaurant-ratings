"""Build the rating study's private restaurant roster and county linkage from Dropbox."""

from argparse import ArgumentParser
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile

import numpy as np
import pandas as pd
import shapefile
import shapely
from shapely.strtree import STRtree

from archive_sources import CATEGORY, normalize
from scan_three_group_reviews_2026_12_04 import ARCH, HERE, TARGETS


def county_fips(restaurants, boundaries):
    with ZipFile(boundaries) as source:
        stem = next(name[:-4] for name in source.namelist() if name.endswith(".shp"))
        with shapefile.Reader(**{
            ext: io.BytesIO(source.read(stem + "." + ext)) for ext in ("shp", "shx", "dbf")
        }) as reader:
            records = list(reader.iterShapeRecords())
    polygons = [shapely.geometry.shape(item.shape.__geo_interface__) for item in records]
    fips = np.array([str(item.record["GEOID"]).zfill(5) for item in records])
    located = restaurants.latitude.between(-90, 90) & restaurants.longitude.between(-180, 180)
    points = shapely.points(restaurants.loc[located, "longitude"], restaurants.loc[located, "latitude"])
    point_index, county_index = STRtree(polygons).query(list(points), predicate="intersects")
    matches = pd.DataFrame({
        "gmap_id": restaurants.loc[located, "gmap_id"].to_numpy()[point_index],
        "county_fips": fips[county_index],
    }).drop_duplicates()
    return matches.drop_duplicates(subset="gmap_id", keep=False)


def build(root, reuse_census):
    census_dir = HERE / "positioning_restart"
    census_dir.mkdir(exist_ok=True)
    metadata_inputs = root / "analysis/2025-08-18-rohan/inputs"
    if not reuse_census:
        assert len(list(metadata_inputs.glob("meta-*.json.gz"))) == 52
        settings = {
            "source_root": root.as_posix(),
            "me_categories": json.loads((ARCH / "legacy_me_categories.json").read_text(encoding="utf-8-sig")),
        }
        (HERE / "config.json").write_text(json.dumps(settings), encoding="utf-8")
        subprocess.run([sys.executable, str(HERE / "positioning_restart_restaurant_census.py")], check=True)
    census = pd.read_csv(census_dir / "metadata_food_businesses.csv", low_memory=False)
    assert len(census) == 622667 and census.gmap_id.is_unique
    eligible = census.primary_category.map(normalize).str.fullmatch(CATEGORY)
    candidates = census.loc[eligible].copy()
    wpme = candidates.primary_category.str.casefold().eq("mediterranean restaurant")
    assert (int(wpme.sum()), int((~wpme).sum())) == (5442, 2412)
    TARGETS.parent.mkdir(parents=True, exist_ok=True)
    TARGETS.write_text("".join(gid + "\n" for gid in sorted(candidates.gmap_id)), encoding="ascii")
    geography = HERE / "expanded_positioning"
    geography.mkdir(exist_ok=True)
    boundaries = metadata_inputs.parent / "lat to fips/cb_2018_us_county_500k.zip"
    county_fips(candidates, boundaries).to_csv(geography / "metadata_with_geography.csv", index=False)
    archived_crosswalk = root / "analysis/final_2026_11_23/built/county_fips.csv"
    (ARCH / "built").mkdir(exist_ok=True)
    shutil.copyfile(archived_crosswalk, ARCH / "built/county_fips.csv")
    print(f"Built {len(candidates):,} eligible primary-category listings.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, default=os.environ.get("DEC08_DROPBOX_ROOT"), nargs="?")
    parser.add_argument("--reuse-census", action="store_true", help="Reuse a verified private census CSV.")
    args = parser.parse_args()
    if args.root is None:
        parser.error("Pass the shared Dropbox project root or set DEC08_DROPBOX_ROOT.")
    build(args.root.resolve(), args.reuse_census)
