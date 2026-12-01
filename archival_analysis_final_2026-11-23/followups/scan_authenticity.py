"""Score every review of Mediterranean-first and ME-national businesses. Raw text stays local."""
import csv
import gzip
import heapq
import json
import random
import re
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
OUT = BASE / "built" / "continuum_scored"
SCORES = {k.lower(): v for k, v in json.loads((HERE / "authenticity_dictionary.json").read_text()).items()}
assert len(SCORES) == 90
WORD = re.compile(r"\b\w+(?:['’]\w+)*\b", re.UNICODE)
TERMS = re.compile(r"\b(?:" + "|".join(re.escape(k).replace(r"\ ", r"\s+") for k in SCORES) + r")\b")
KEY = b'"gmap_id": "'

def scan(path):
    with (BASE / "frozen/restaurants.csv").open(encoding="utf8",newline="") as source:
        ids = {r["gmap_id"].encode() for r in csv.DictReader(source) if "True" in (r["med_first"], r["me_national"])}
    rng = random.Random("2026-12-01/" + path.name)
    audit, seen = [], set()
    target = OUT / path.name.replace("review-", "").replace(".json.gz", ".csv.gz")
    audit_path = OUT / (target.name + ".audit.json")
    if target.exists() and audit_path.exists():
        return json.loads(audit_path.read_text(encoding="utf8"))
    part = target.with_suffix(".part")
    with gzip.open(path,"rb") as source, gzip.open(part,"wt",encoding="utf8",newline="") as dest:
        w = csv.writer(dest)
        w.writerow(["gmap_id","time_ms","rating","has_text","words","hits","score"])
        for line in source:
            i = line.rfind(KEY)
            if i < 0:
                continue
            start = i + len(KEY)
            if line[start:line.find(b'"', start)] not in ids:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            t, stars, gid = r.get("time"), r.get("rating"), r["gmap_id"]
            if not isinstance(t,(int,float)) or stars not in (1,2,3,4,5):
                continue
            k = (gid, r.get("user_id"), int(t), stars)
            if k in seen:
                continue
            seen.add(k)
            txt = (r.get("text") or "").strip()
            normalized = txt.lower().replace("‑","-").replace("‐","-")
            n, total = 0, 0
            for m in TERMS.finditer(normalized):
                term = " ".join(m.group().split())
                total += SCORES[term]
                n += 1
                priority = rng.random()
                if len(audit) < 50 or priority > audit[0][0]:
                    row = (priority,term,normalized[max(0,m.start()-130):m.start()],normalized[m.end():m.end()+130])
                    if len(audit) < 50:
                        heapq.heappush(audit,row)
                    else:
                        heapq.heapreplace(audit,row)
            w.writerow([gid,int(t),stars,int(bool(txt)),len(WORD.findall(txt)),n,total/(50*n)-1 if n else ""])
    part.replace(target)
    audit_path.write_text(json.dumps(audit),encoding="utf8")
    return audit

if __name__ == "__main__":
    files = sorted((Path(sys.argv[1]) / "analysis/2025-08-18-rohan/inputs").glob("review-*.json.gz"),key=lambda p:-p.stat().st_size)
    assert len(files) == 52
    OUT.mkdir(parents=True, exist_ok=True)
    samples = []
    with ProcessPoolExecutor(int(sys.argv[2])) as pool:
        jobs = {pool.submit(scan,path):path for path in files}
        for done in as_completed(jobs):
            samples.extend(done.result())
            print(jobs[done].name,flush=True)
    sample = heapq.nlargest(50,samples)
    with (BASE/"built/continuum_audit_local.csv").open("w",encoding="utf8",newline="") as dest:
        w = csv.writer(dest)
        w.writerow(["case","term","before","after"])
        w.writerows((i,*r[1:]) for i,r in enumerate(sample,1))
