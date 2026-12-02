"""Scan the paper's Mediterranean-first frame. Retain identifiers locally in built/.

Run python scan.py; the data root is read from the workspace configuration.
"""
from collections import Counter
import csv
from datetime import date
import gzip
import json
from multiprocessing import Pool
import os
from pathlib import Path
import re
import unicodedata

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
CACHE = BASE / "built/consistent_baba"
configured_root = os.environ.get("ME_RESTAURANT_DATA_ROOT")
if configured_root:
    DATA = Path(configured_root)
else:
    with (BASE.parents[1] / "analysis_clean/config.json").open(encoding="utf-8") as config:
        DATA = Path(json.load(config)["source_root"])
SRC = DATA / "analysis/2025-08-18-rohan/inputs"
OLD = re.compile(json.loads((BASE/"robustness/eggplant_dishes.json").read_text(encoding="utf8"))["baba_check"])
rule = json.loads((HERE/"spelling_rule.json").read_text(encoding="utf8"))
NEW = re.compile(r"\bbaba"+rule["separator"]+rule["ending"]+r"\b")
KEY = b'"gmap_id": "'
E = (date(2016,11,8)-date(1970,1,1)).days
B = (date(2017,1,27)-date(1970,1,1)).days


def setup(ids):
    global FRAME
    FRAME = ids


def extract(path):
    seen = set()
    old, new, forms, texts = Counter(), Counter(), Counter(), Counter()
    name = path.name.removeprefix("review-").removesuffix(".json.gz")
    with gzip.open(path,"rb") as raw, gzip.open(CACHE/"windows"/(name+".csv.gz"),"wt",newline="") as dest:
        writer = csv.writer(dest)
        writer.writerow(["gmap_id","time_ms","rating","user_id"])
        for line in raw:
            i = line.rfind(KEY)
            if i < 0:
                continue
            start = i+len(KEY)
            if line[start:line.find(b'"',start)] not in FRAME:
                continue
            try:
                review = json.loads(line)
            except ValueError:
                continue
            g,t,stars,u = (review.get(k) for k in ("gmap_id","time","rating","user_id"))
            if not isinstance(t,(float,int)) or stars not in (1,2,3,4,5):
                continue
            k = (g,u,int(t),stars)
            if k in seen:
                continue
            seen.add(k)
            if E-210 <= int(t)//86400000 < B+42:
                writer.writerow([g,int(t),stars,u or ""])
            text = review.get("text") or ""
            if not text.strip():
                continue
            texts[g] += 1
            text = text.lower().replace("ı","i").replace("’","'")
            text = "".join(c for c in unicodedata.normalize("NFKD",text) if not unicodedata.combining(c))
            legacy = OLD.search(re.sub(r"[-_]+"," ",text))
            corrected = NEW.search(text)
            if legacy:
                assert corrected
                old[g] += 1
            if corrected:
                new[g] += 1
                if not legacy:
                    forms[g,corrected.group()] += 1
    return texts,old,new,forms


def run():
    for ending in ["ghannoush","ganoushi","gannnouji","ghannouge","ganoosh","ghannoosh"]:
        for sep in [""," ","-","‑"]:
            assert bool(NEW.fullmatch("baba"+sep+ending)) == (ending!="ghannoosh")
    assert not NEW.search("grandbaba ghannoush") and not NEW.search("baba ghannoushing")
    (CACHE/"windows").mkdir(parents=True,exist_ok=True)
    with (BASE/"frozen/restaurants.csv").open() as src:
        s = {r["gmap_id"]:r for r in csv.DictReader(src) if r["med_first"]=="True"}
    with (BASE/"built/eggplant_mentions.csv").open() as src:
        archived = {r["gmap_id"]:r for r in csv.DictReader(src) if r["gmap_id"] in s}
    assert len(archived)==len(s)
    files = sorted(SRC.glob("review-*.json.gz"),key=lambda p:-p.stat().st_size)
    assert len(files)==52
    combined = [Counter() for _ in range(4)]
    with Pool(14,initializer=setup,initargs=({g.encode() for g in s},)) as pool:
        for n,part in enumerate(pool.imap_unordered(extract,files),1):
            for counts,sub in zip(combined,part):
                counts.update(sub)
            if n%10==0:
                print(n,"of",len(files),"archives finished",flush=True)
    texts,old,new,forms = combined
    for g in s:
        assert texts[g]==int(archived[g]["text_reviews"]) and old[g]==int(archived[g]["baba_check"]), g
    previous = {g for g in s if s[g]["wpme"]=="True" or old[g]}
    added = {g for g in s if new[g]} - previous
    assert len(previous)==2000
    with (CACHE/"classification.csv").open("w",newline="") as f:
        w = csv.writer(f)
        w.writerow(["gmap_id","old_hits","consistent_hits","previous_wpme","newly_wpme"])
        w.writerows((g,old[g],new[g],g in previous,g in added) for g in sorted(s))
    tally = Counter()
    places = {}
    for (g,spelling),n in forms.items():
        if g in added:
            tally[spelling]+=n
            places.setdefault(spelling,set()).add(g)
    with (HERE/"new_spellings_observed.csv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f)
        w.writerow(["normalized_spelling","reviews_at_new_restaurants","new_restaurants_with_spelling"])
        w.writerows((k,tally[k],len(places[k])) for k in sorted(tally,key=tally.get,reverse=True))
    print("Mediterranean-first:",len(s),"previous WPME:",len(previous),"additional WPME:",len(added),flush=True)


if __name__=="__main__":
    run()
