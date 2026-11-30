"""Raw pass for the eggplant-dish robustness check: which businesses have at least one review (any year) naming each dish.

Usage: python scan_eggplant_dishes.py <project root> <archival folder> [workers]
Reads:  <project root>/analysis/2025-08-18-rohan/inputs/review-<State>.json.gz   (same raw files as 03_extract_reviews.py)
        <project root>/analysis/2025-08-18-rohan/categorized output/all-states.csv (master frame: businesses with a hummus or baba mention)
        eggplant_dishes.json (next to this script)
Writes: <archival folder>/built/eggplant_mentions.csv  one row per frame business: reviews with text, and the number of reviews naming
                                                        each dish (plus baba_check, a re-match of baba ghanoush to compare with review_baba)
        <archival folder>/built/eggplant_audit.csv     up to 20 short snippets per dish, to check for false matches by eye
Both stay in built/ (the audit holds review text). Same de-duplication rule as 03_extract_reviews.py.
"""
import sys, gzip, json, csv, re, random, pathlib, unicodedata
from collections import Counter, defaultdict
from multiprocessing import Pool
import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent
ROOT, ANALYSIS = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
WORKERS = int(sys.argv[3]) if len(sys.argv) > 3 else 16
SRC, BUILT = ROOT / "analysis/2025-08-18-rohan/inputs", ANALYSIS / "built"
FRAME = ROOT / "analysis/2025-08-18-rohan/categorized output/all-states.csv"
KEY = b'"gmap_id": "'
D = json.loads((HERE / "eggplant_dishes.json").read_text())
PATTERNS = {"baba_check": D["baba_check"], **D["core"], **D["extended"]}
RX = {k: re.compile(v) for k, v in PATTERNS.items()}
AUDIT_PER_FILE = 5


def norm(text):
    """Lowercase, dotless i -> i, strip accents, hyphens/underscores -> spaces. Persian/Arabic letters pass through."""
    t = text.lower().replace("ı", "i").replace("’", "'")
    t = "".join(ch for ch in unicodedata.normalize("NFKD", t) if not unicodedata.combining(ch))
    return re.sub(r"[-_]+", " ", t)


def scan(path):
    ids = {x.encode() for x in pd.read_csv(FRAME, usecols=["gmap_id"], low_memory=False).gmap_id}
    seen, n_text, hits, audit = set(), Counter(), defaultdict(Counter), defaultdict(list)
    rnd = random.Random(path.name)
    with gzip.open(path, "rb") as fh:
        for line in fh:
            i = line.rfind(KEY)
            if i < 0 or line[i + len(KEY):line.find(b'"', i + len(KEY))] not in ids:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            t, stars, text = r.get("time"), r.get("rating"), r.get("text") or ""
            if not isinstance(t, (int, float)) or stars not in (1, 2, 3, 4, 5):
                continue
            k = (r["gmap_id"], r.get("user_id"), int(t), stars)
            if k in seen:
                continue
            seen.add(k)
            if not text.strip():
                continue
            g = r["gmap_id"]
            n_text[g] += 1
            x = norm(text)
            for dish, rx in RX.items():
                m = rx.search(x)
                if m:
                    hits[dish][g] += 1
                    if dish != "baba_check" and (len(audit[dish]) < AUDIT_PER_FILE or rnd.random() < 0.02):
                        snip = x[max(0, m.start() - 80):m.end() + 80].replace("\n", " ")
                        if len(audit[dish]) < AUDIT_PER_FILE:
                            audit[dish].append((g, snip))
                        else:
                            audit[dish][rnd.randrange(AUDIT_PER_FILE)] = (g, snip)
    return n_text, hits, audit


if __name__ == "__main__":
    BUILT.mkdir(exist_ok=True)
    files = sorted(SRC.glob("review-*.json.gz"), key=lambda p: -p.stat().st_size)
    N, H, A = Counter(), defaultdict(Counter), defaultdict(list)
    with Pool(WORKERS) as pool:
        for n_text, hits, audit in pool.imap_unordered(scan, files):
            N.update(n_text)
            for d, c in hits.items():
                H[d].update(c)
            for d, lst in audit.items():
                A[d].extend(lst)
    frame = pd.read_csv(FRAME, usecols=["gmap_id", "category", "review_baba"], low_memory=False)
    out = frame[["gmap_id"]].copy()
    out["text_reviews"] = out.gmap_id.map(N).fillna(0).astype(int)
    for d in PATTERNS:
        out[d] = out.gmap_id.map(H[d]).fillna(0).astype(int)
    out.to_csv(BUILT / "eggplant_mentions.csv", index=False)
    rows = [dict(dish=d, gmap_id=g, snippet=s) for d, lst in A.items() for g, s in random.Random(0).sample(lst, min(20, len(lst)))]
    pd.DataFrame(rows).to_csv(BUILT / "eggplant_audit.csv", index=False)

    # summary
    f = frame.merge(out, on="gmap_id")
    first = f.category.fillna("").str.strip().str.lower()
    med = first.str.contains("mediterranean")
    core, ext = list(D["core"]), list(D["extended"])
    anyc, anye = f[core].gt(0).any(axis=1), f[core + ext].gt(0).any(axis=1)
    baba = f.review_baba.eq(1)
    print("frame businesses: %d" % len(f))
    print("baba re-match vs review_baba: both %d, review_baba only %d, re-match only %d" % ((baba & f.baba_check.gt(0)).sum(), (baba & f.baba_check.eq(0)).sum(), (~baba & f.baba_check.gt(0)).sum()))
    print("\nbusinesses with at least one review naming each dish (all frame / Mediterranean-first / Mediterranean-first without a baba mention):")
    for d in core + ext:
        print("  %-18s %5d %5d %5d" % (d, f[d].gt(0).sum(), (med & f[d].gt(0)).sum(), (med & ~baba & f[d].gt(0)).sum()))
    print("\nbaba ghanoush mention (paper's count): %d" % baba.sum())
    print("baba or core dish: %d; baba or core+extended: %d" % ((baba | anyc).sum(), (baba | anye).sum()))
    print("Mediterranean-first that become WPME: core +%d, core+extended +%d" % ((med & ~baba & anyc).sum(), (med & ~baba & anye).sum()))
