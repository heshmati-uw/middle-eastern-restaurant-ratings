"""Step 5. Draw a random sample of dictionary matches per topic for hand-checking precision.

Usage: python -I 05_precision_sample.py REVIEW_TEXT_DIR PRIVATE_DIR [n_per_topic] [seed] [topics, comma separated]
Draws n matches per topic (default 30) at random from Mediterranean and Middle Eastern restaurants' 2015-2018 reviews,
plus n reviews coded "no dish named" (to check that no dish is in fact named). Writes PRIVATE_DIR/precision_sample.tsv
with a short window of text around the first match. That file holds review text, so it stays outside the repo.
The hand-check tallies are entered in ../results/dictionary_precision.csv (aggregate counts only).
"""
import sys, gzip, json, heapq, random, pathlib
import pandas as pd
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
import dictionary as D

src, priv = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
n = int(sys.argv[3]) if len(sys.argv) > 3 else 30
rng = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 20261216)
T0, T1 = pd.Timestamp("2015-01-01").value // 10**6, pd.Timestamp("2019-01-01").value // 10**6
S = pd.read_csv(REPO / "archival_analysis_final_2026-11-23/built/sample_restaurants.csv")
KEEP = dict(zip(S.gmap_id, S.me_national.map({True: "ME", False: "MED"})))
KEEP = {g: v for g, v in KEEP.items() if g in set(S[S.med_first | S.me_national].gmap_id)}
measure = D.load_auth(REPO)
ONLY = sys.argv[5].split(",") if len(sys.argv) > 5 else D.ORDER
heaps = {t: [] for t in ONLY}


def window(t, m, w=110):
    a, b = max(0, m.start() - w), min(len(t), m.end() + w)
    return (t[a:m.start()] + "[[" + t[m.start():m.end()] + "]]" + t[m.end():b]).replace("\t", " ").replace("\n", " ")


for path in sorted(src.glob("review-*.json.gz")):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            g, tm = r["gmap_id"], r.get("time")
            if g not in KEEP or not isinstance(tm, (int, float)) or not (T0 <= tm < T1):
                continue
            t = D.clean(r.get("text"))
            if t is None:
                continue
            for topic in ONLY:
                if topic == "no_dish":
                    hit = not (D.TOPICS["me_dish"].search(t) or D.TOPICS["med_dish"].search(t))
                    snip = t[:240] if hit else None
                elif topic == "authenticity":
                    f = measure.flags(t)
                    hit = bool(f and (f["praise"] or f["complaint"]))
                    m = D.AUTH_HINT.search(t) if hit else None
                    snip = (window(t, m) if m else t[:240]) if hit else None
                else:
                    m = D.TOPICS[topic].search(t) or (D.POLITICS_CAPS.search(t) if topic == "politics" else None)
                    hit, snip = bool(m), (window(t, m) if m else None)
                if hit:
                    k = rng.random()
                    item = (-k, KEEP[g], snip)
                    if len(heaps[topic]) < n:
                        heapq.heappush(heaps[topic], item)
                    elif -heaps[topic][0][0] > k:
                        heapq.heapreplace(heaps[topic], item)
rows = [dict(topic=t, group=it[1], snippet=it[2], correct="") for t in ONLY for it in sorted(heaps[t], key=lambda z: z[0])]
pd.DataFrame(rows).to_csv(priv / ("precision_sample.tsv" if len(sys.argv) <= 5 else "precision_sample_round2.tsv"), sep="\t", index=False)
print("sample written:", {t: len(h) for t, h in heaps.items()})
