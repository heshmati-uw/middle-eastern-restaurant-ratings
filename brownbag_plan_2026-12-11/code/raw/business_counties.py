"""County for every business in the metadata, for reviewer home counties (D1, D2, D5).

Usage: python3 -I code/raw/business_counties.py META_DIR COUNTY_ZIP PRIVATE_DIR
Same point-in-polygon rule as the December 8 build (cb_2018_us_county_500k, a point in exactly one county).
Writes business_county.pkl (business ID and county) to PRIVATE_DIR, outside the repo.
"""
import gzip
import io
import json
import sys
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
import shapefile
import shapely
from shapely.strtree import STRtree

meta_dir, zip_path, out = (Path(a) for a in sys.argv[1:4])
rows, seen = [], set()
for p in sorted(meta_dir.glob("meta-*.json.gz")):
    for line in gzip.open(p, "rt", encoding="utf-8"):
        r = json.loads(line)
        g, la, lo = r.get("gmap_id"), r.get("latitude"), r.get("longitude")
        if g and g not in seen and isinstance(la, (int, float)) and isinstance(lo, (int, float)):
            seen.add(g)
            rows.append((g, la, lo))
b = pd.DataFrame(rows, columns=["gmap_id", "lat", "lon"])
b = b[b.lat.between(-90, 90) & b.lon.between(-180, 180)]
with ZipFile(zip_path) as z:
    stem = next(n[:-4] for n in z.namelist() if n.endswith(".shp"))
    with shapefile.Reader(**{e: io.BytesIO(z.read(stem + "." + e)) for e in ("shp", "shx", "dbf")}) as rd:
        recs = list(rd.iterShapeRecords())
polys = [shapely.geometry.shape(x.shape.__geo_interface__) for x in recs]
fips = np.array([int(x.record["GEOID"]) for x in recs])
pi, ci = STRtree(polys).query(shapely.points(b.lon.to_numpy(), b.lat.to_numpy()), predicate="intersects")
m = pd.DataFrame({"gmap_id": b.gmap_id.to_numpy()[pi], "county": fips[ci]}).drop_duplicates()
m = m.drop_duplicates("gmap_id", keep=False)
m.to_pickle(out / "business_county.pkl")
print(f"{len(b):,} located businesses, {len(m):,} placed in one county")
