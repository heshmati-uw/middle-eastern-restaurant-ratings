"""Open question 6 (meeting item 8): which ethnicities and categories each group includes.

Usage: python a_me_definition.py   (run from this folder; reads ../frozen and ../outputs only)
Writes: outputs/me_definition_by_category.csv  (first Google category x group, in three samples)
        outputs/me_definition_frame_categories.csv  (ME-adjacent first categories among all 4,313 baba-mention businesses,
                                                     and whether each is in any group)
"""
import re, sys, pathlib
import pandas as pd
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import FROZEN, OUT, ME_NATIONAL, ME_ORIGINAL, CONTROLS

(HERE / "outputs").mkdir(exist_ok=True)
s = pd.read_csv(FROZEN / "restaurants.csv", dtype={"county_fips": str, "state_fips": str})
s["cat"] = s.first_category.fillna("").str.strip()
tl = pd.read_csv(FROZEN / "timeline_cells.csv.gz", usecols=["gmap_id", "bin"])
tl = tl[tl.bin.lt(0) | tl.bin.isin([100, 200])]

samples = {
    "all restaurants in frozen/restaurants.csv": s,
    "Table 4 sample (label choice: reviews, county, controls)": s.dropna(subset=["trump_share", "n_reviews"] + CONTROLS),
    "Table 5 sample (event timeline: a review in the pre-period or either 6-week window)": s[s.gmap_id.isin(tl.gmap_id) & s.trump_share.notna()],
}
rows = []
for sname, d in samples.items():
    d = d[~d.american]
    for cat, g in d.groupby("cat"):
        rows.append(dict(sample=sname, first_category=cat, restaurants=len(g), mediterranean_first=int(g.med_first.sum()),
                         wpme=int(g.wpme.sum()), med_without_baba=int((g.med_first & ~g.wpme).sum()),
                         me_national_main=int(g.me_national.sum()), me_original_check=int(g.me_original.sum()),
                         me_national_in_models=int((g.me_national & ~g.wpme).sum())))
out = pd.DataFrame(rows).sort_values(["sample", "restaurants"], ascending=[True, False])
out.to_csv(HERE / "outputs" / "me_definition_by_category.csv", index=False)

# Which ME-adjacent first categories exist in the frame (businesses with a baba mention), and which group takes them
f = pd.read_csv(OUT / "desc_first_categories_baba.csv")
adj = r"middle eastern|mediterr|leban|turk|persian|iran|syria|iraq|palest|jordan|egypt|moroc|north african|kuwait|qatar|bahrain|\boman|saudi|armen|afghan|yemen|israel|kosher|falafel|gyro|halal|kebab|shawarma|hookah|greek|pakistan|uzbek|turkmen|arab|kurd"
f = f[f.first_category.str.lower().str.contains(adj)].copy()
low = f.first_category.str.lower().str.strip()
f["in_mediterranean_first"] = low.str.contains("mediterranean")
f["in_me_national"] = low.str.contains(ME_NATIONAL) & ~f.in_mediterranean_first
f["in_me_original"] = low.isin(ME_ORIGINAL)
f["in_no_group"] = ~(f.in_mediterranean_first | f.in_me_national | f.in_me_original)
f.to_csv(HERE / "outputs" / "me_definition_frame_categories.csv", index=False)

pd.set_option("display.width", 220)
for sname in samples:
    print("\n==", sname)
    print(out[out["sample"].eq(sname)].drop(columns="sample").to_string(index=False))
print("\n== ME-adjacent first categories among businesses with a baba mention (n = %d)" % pd.read_csv(OUT / "desc_first_categories_baba.csv").restaurants.sum())
print(f.drop(columns="share_pct").to_string(index=False))
# regex terms in ME_NATIONAL that never occur as a first category in the sample
terms = re.findall(r"[a-z ]+", ME_NATIONAL.split("(?:")[1].rstrip(")\\b"))
present = s.cat.str.lower()
print("\nME_NATIONAL terms with no restaurant in the sample:", [t for t in terms if not present.str.contains(r"\b%s\b" % t).any()])
print("ME_ORIGINAL labels with no restaurant in the sample:", [t for t in ME_ORIGINAL if not present.eq(t).any()])
