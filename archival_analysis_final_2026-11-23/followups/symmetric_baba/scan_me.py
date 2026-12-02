"""Apply the consistent baba ghanoush rule to explicitly ME-labeled restaurants."""
from collections import Counter
import csv
import gzip
import json
from multiprocessing import Pool
from pathlib import Path
import re
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "consistent_baba"))
from scan import BASE, KEY, NEW, OLD, SRC

CACHE = BASE / "built/symmetric_baba"


def setup(ids):
    global FRAME
    FRAME = {g.encode(): g for g in ids}


def extract(path):
    seen = set()
    mentions = Counter()
    with gzip.open(path, "rb") as raw:
        for line in raw:
            i = line.rfind(KEY)
            if i < 0:
                continue
            start = i + len(KEY)
            place = FRAME.get(line[start:line.find(b'"', start)])
            if place is None:
                continue
            try:
                review = json.loads(line)
            except ValueError:
                continue
            time, stars = review.get("time"), review.get("rating")
            if not isinstance(time, (float, int)) or stars not in (1, 2, 3, 4, 5):
                continue
            key = place, review.get("user_id"), int(time), stars
            if key in seen:
                continue
            seen.add(key)
            text = (review.get("text") or "").lower().replace("ı", "i").replace("’", "'")
            text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
            if NEW.search(text):
                assert not OLD.search(re.sub(r"[-_]+", " ", text)), place
                mentions[place] += 1
    return mentions


def run():
    with (BASE / "frozen/restaurants.csv").open(encoding="utf8") as f:
        me = {r["gmap_id"]: r["baba"] == "True" for r in csv.DictReader(f) if r["me_national"] == "True"}
    with (BASE / "built/eggplant_mentions.csv").open(encoding="utf8") as f:
        old = {r["gmap_id"]: int(r["baba_check"]) for r in csv.DictReader(f) if r["gmap_id"] in me}
    assert set(old) == set(me)
    assert all(old[place] > 0 for place, original_baba in me.items() if original_baba)
    # Every archived match passes the consistent rule. Scan the rest for the wider separator variants.
    remaining = {g for g, count in old.items() if count == 0}
    files = sorted(SRC.glob("review-*.json.gz"), key=lambda p: -p.stat().st_size)
    assert len(files) == 52
    new = Counter()
    with Pool(14, initializer=setup, initargs=(remaining,)) as pool:
        for n, part in enumerate(pool.imap_unordered(extract, files), 1):
            new.update(part)
            if n % 10 == 0:
                print(n, "of", len(files), "review archives finished", flush=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    with (CACHE / "me_baba.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["gmap_id", "archived_hits", "consistent_only_hits", "eligible"])
        writer.writerows((g, old[g], new[g], bool(old[g] or new[g])) for g in sorted(me))
    print("National ME", len(me), "archived baba matches", len(me) - len(remaining),
          "additional matches", len(new), flush=True)


if __name__ == "__main__":
    run()
