"""Extract dish evidence and ratings or score reviews in two 122-day election windows."""

from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
from threading import Thread
import unicodedata


HERE = Path(__file__).resolve().parent
ARCH = HERE.parent / "reference"
TARGETS = HERE / "full_roster_eggplant_ban_2026_12_03/local_archive_checkpoints/target_ids.txt"
DAY = 86_400_000


def utc(value):
    return int(datetime.fromisoformat(value).replace(tzinfo=timezone.utc).timestamp() * 1000)


ELECTION, BAN = utc("2016-11-08"), utc("2017-01-27")
RATING_START, RATING_STOP = utc("2016-10-11"), BAN + 42 * DAY
ELECTION_START, ELECTION_STOP = ELECTION - 122 * DAY, ELECTION + 122 * DAY


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dish_patterns():
    previous = read_json(ARCH / "robustness/eggplant_dishes.json")
    baba = read_json(ARCH / "followups/consistent_baba/spelling_rule.json")
    return {
        "baba ghanoush": r"\bbaba\s*" + baba["ending"] + r"\b|\bبابا\s*غ(?:ا)?نو[جش]\b",
        "kashk-e bademjan": previous["core"]["kashk_bademjan"].replace("badmjan)", "badmjan|bedamjan|bedemjan)"),
        "mutabbal": r"\b(?:mutabbal|mutabal|moutabal|moutabbal|mtabbal|m tabbal|metabal|moutabel|mutabel|mutaball|moutaball|moutabbel|mutabbel|mutabball)\b|\bمتبل\b",
        "zaalouk": r"\b(?:zaalouk|zaalook|zalouk|zaaluk|za alouk)\b|\bزعلوك\b",
        "mirza ghasemi": previous["core"]["mirza_ghasemi"],
        "borani bademjan": r"\bborani(?:e|ye|\s+e|\s+ye)?\s*(?:bademjan|badenjan|bademjoon|badinjan|bedamjan)\b|\bبرانی\s*بادمجان\b",
        "hummus": r"\b(?:hou?m{1,2}(?:us|ous|os|mus)|hum{1,2}ous|hummous|hummus|hommos|hommus|hommous|hoummous)\b|\bحمص\b",
    }


GATE = re.compile(r"baba|kashk|mutab|moutab|m\s*tab|metab|zaal|zalou|za\s+al|mirza|boran|h(?:u|ou?)m|بابا|کشک|متبل|میرزا|برانی|زعلوك|حمص", re.I)
OTHER_VEGETABLE = re.compile(r"\b(?:beet(?:root)?|carrot|cauliflower|zucchini|courgette|squash|pumpkin|potato|spinach)(?:\s+(?:roasted|smoked))?\s*$")


def dish_mentions(text, patterns):
    if text.isascii() and not GATE.search(text):
        return
    value = unicodedata.normalize("NFKD", text.casefold().replace("ı", "i"))
    value = "".join(c for c in value if not unicodedata.combining(c))
    value = " ".join(re.sub(r"[\W_]+", " ", value).split())
    for dish, pattern in patterns.items():
        for hit in pattern.finditer(value):
            if dish in {"mutabbal", "zaalouk"} and OTHER_VEGETABLE.search(value[max(0, hit.start() - 30):hit.start()]):
                continue
            yield dish
            break


def scan(job):
    path, out, pattern_strings, weights, rg, signature, periods = job
    signature = [signature, path.stat().st_size, path.stat().st_mtime_ns]
    if out.exists():
        prior = read_json(out)
        if prior["signature"] == signature:
            return path.name, prior["rows"]
    patterns = {dish: re.compile(pattern) for dish, pattern in pattern_strings.items()}
    terms = re.compile(r"\b(?:" + "|".join(re.escape(term).replace(r"\ ", r"\s+") for term in weights) + r")\b")
    ids = set(TARGETS.read_text(encoding="ascii").splitlines())
    selector = subprocess.Popen(
        [rg, "--text", "--fixed-strings", "--no-filename", "--no-line-number", "-f", str(TARGETS)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    errors = []

    def feed():
        try:
            with gzip.open(path, "rb") as stream:
                shutil.copyfileobj(stream, selector.stdin, length=4 * 1024 * 1024)
        except OSError as error:
            errors.append(str(error))
        finally:
            selector.stdin.close()

    thread = Thread(target=feed)
    thread.start()
    ratings, scored, earliest, text_seen, seen = set(), [], {}, {}, set()
    rows = 0
    for line in selector.stdout:
        rows += 1
        review = json.loads(line)
        gid, stamp, stars = review.get("gmap_id"), review.get("time"), review.get("rating")
        if gid not in ids or not isinstance(stamp, (int, float)) or stamp <= 0 or stars not in (1, 2, 3, 4, 5):
            continue
        stamp = int(stamp)
        rating_start, rating_stop = (ELECTION_START, ELECTION_STOP) if periods else (RATING_START, RATING_STOP)
        if rating_start <= stamp < rating_stop:
            ratings.add((gid, stamp, stars))
        elif periods:
            continue
        written = review.get("text")
        if not isinstance(written, str) or not written.strip():
            continue
        if not periods:
            text_seen[gid] = min(stamp, text_seen.get(gid, stamp))
            for dish in dish_mentions(written, patterns):
                key = (gid, dish)
                earliest[key] = min(stamp, earliest.get(key, stamp))
            if stamp >= BAN:
                continue
        key = (gid, stamp, stars, review.get("user_id"))
        if key in seen:
            continue
        seen.add(key)
        words = written.lower().replace("‑", "-").replace("‐", "-")
        matches = [" ".join(m.group().split()) for m in terms.finditer(words)]
        if matches:
            score = sum(weights[m] for m in matches) / (50 * len(matches)) - 1
            scored.append((gid, stamp, score))
    thread.join()
    error_text = selector.stderr.read().decode(errors="replace")
    if selector.wait() not in (0, 1) or errors or error_text:
        raise RuntimeError(f"{path.name}: {errors} {error_text}")
    temporary = out.with_suffix(".tmp")
    temporary.write_text(json.dumps(dict(signature=signature, rows=rows, ratings=sorted(ratings),
        scores=scored, first=[(*key, value) for key, value in earliest.items()],
        first_text=list(text_seen.items())), ensure_ascii=False), encoding="utf-8")
    temporary.replace(out)
    return path.name, rows


def main(root, destination, workers, periods=False):
    files = sorted((root / "analysis/2025-08-18-rohan/inputs").glob("review-*.json.gz"),
                   key=lambda path: -path.stat().st_size)
    assert len(files) == 52, len(files)
    weights = {k.lower(): v for k, v in read_json(ARCH / "followups/authenticity_dictionary.json").items()}
    assert len(weights) == 90
    patterns = {} if periods else dish_patterns()
    rg = shutil.which("rg")
    assert rg
    signature = sha256(Path(__file__).read_bytes() + TARGETS.read_bytes()
                       + json.dumps([patterns, weights, periods], sort_keys=True).encode()).hexdigest()
    destination.mkdir(parents=True, exist_ok=True)
    jobs = [(path, destination / (path.name + ".json"), patterns, weights, rg, signature, periods)
            for path in files]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for n, future in enumerate(as_completed([pool.submit(scan, job) for job in jobs]), 1):
            name, rows = future.result()
            print(f"{n}/52 {name}: {rows:,} candidate rows", flush=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--workers", type=int, default=10)
    parser.add_argument("--periods", action="store_true", help="Extract ratings and scores for the two election windows.")
    main(**vars(parser.parse_args()))
