"""Extract explicit authenticity review text for primary WPME restaurants outside the old cache."""
from concurrent.futures import ProcessPoolExecutor, as_completed
import csv
import gzip
import json

from fit_models import CACHE, paper, symmetric_election_data
from scan import SRC

CACHE_PATH = CACHE / "authenticity_additions"
KEY = b'"gmap_id": "'


def extract(path, ids):
    seen = set()
    dest = CACHE_PATH / path.name.replace("review-", "").replace(".json.gz", ".csv.gz")
    with gzip.open(path, "rb") as source, gzip.open(dest, "wt", encoding="utf8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["gmap_id", "time_ms", "rating", "user_id", "text"])
        for line in source:
            i = line.rfind(KEY)
            if i < 0:
                continue
            i += len(KEY)
            if line[i:line.find(b'"', i)] not in ids:
                continue
            try:
                review = json.loads(line)
            except ValueError:
                continue
            g, t, rating, user = (review.get(k) for k in ("gmap_id", "time", "rating", "user_id"))
            if not isinstance(t, (float, int)) or rating not in (1, 2, 3, 4, 5):
                continue
            key = g, user, int(t), rating
            if key in seen:
                continue
            seen.add(key)
            text = review.get("text") or ""
            if "authentic" in text.lower():
                writer.writerow([g, int(t), rating, user or "", text.replace("\r", " ").replace("\n", " ")])
    return len(seen)


def run():
    primary = symmetric_election_data().query("bin >= -4")
    master = paper.S.set_index("gmap_id")
    candidates = master.loc[primary.gmap_id.unique()]
    ids = {g.encode() for g in candidates.index[~(candidates.wpme | candidates.me_national | candidates.me_original)]}
    print("Restaurants requiring authenticity text extraction:", len(ids), flush=True)
    files = sorted(SRC.glob("review-*.json.gz"),
                   key=lambda p: -p.stat().st_size)
    assert len(files) == 52
    CACHE_PATH.mkdir(parents=True, exist_ok=True)
    seen = 0
    with ProcessPoolExecutor(max_workers=14) as pool:
        work = [pool.submit(extract, path, ids) for path in files]
        for n, future in enumerate(as_completed(work), 1):
            seen += future.result()
            if n % 10 == 0:
                print(f"{n} of {len(files)} archives complete", flush=True)
    print(f"Finished all {len(files)} archives ({seen:,} eligible rating records scanned)", flush=True)


if __name__ == "__main__":
    run()
