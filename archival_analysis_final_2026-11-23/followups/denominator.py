"""Rebuild Figure 1A's published denominator from the master frame."""
from pathlib import Path
import sys
import pandas as pd

here = Path(__file__).resolve().parent
file = Path(sys.argv[1]) / "analysis/2025-08-18-rohan/categorized output/all-states.csv"
d = pd.read_csv(file,usecols=["gmap_id","category","review_baba"])
assert d.gmap_id.is_unique
b = d[d.review_baba.eq(1)]
cat = b.category.fillna("(none)").str.strip()
counts = cat.value_counts()
expected = pd.read_csv(here.parent/"outputs/desc_first_categories_baba.csv").set_index("first_category")
pd.testing.assert_series_equal(counts.sort_index(),expected.restaurants.sort_index(),check_names=False)
f = pd.read_csv(here.parent/"frozen/restaurants.csv")
rows = []
for geography, cohort in [("All listings",f),("Assigned county and vote share",f.dropna(subset=["trump_share"]))]:
    for group, mask in [("ME",cohort.me_national),("WPME",cohort.wpme),("MED",cohort.med_first & ~cohort.wpme)]:
        rows.append(dict(coverage=geography,group=group,restaurants=int(mask.sum())))
dest = here/"results"
dest.mkdir(exist_ok=True)
pd.DataFrame(rows).to_csv(dest/"positioning_population.csv",index=False)
print(int(cat.eq("Mediterranean restaurant").sum()), len(b), cat.eq("Mediterranean restaurant").mean())
print(pd.DataFrame(rows))
