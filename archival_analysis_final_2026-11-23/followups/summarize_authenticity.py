"""All-years review summaries and a county FE regression on one observation per restaurant."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from common import BUILT, FROZEN, Fit

out = HERE / "results"
out.mkdir(exist_ok=True)
s = pd.read_csv(FROZEN/"restaurants.csv", dtype={"county_fips":str})
s = s[s.med_first | s.me_national].copy()
s["group"] = np.select([s.wpme,s.me_national],["WPME","ME"],default="MED")
files = sorted((BUILT/"continuum_scored").glob("*.csv.gz"))
assert len(files) == 52
pieces = []
for path in files:
    tab = pd.read_csv(path,usecols=["gmap_id","has_text","hits","score"])
    tab["matched"] = tab.hits.gt(0).astype(int)
    assert tab.score.notna().equals(tab.matched.astype(bool))
    tab["sq"] = tab.score**2
    pieces.append(tab.groupby("gmap_id").agg(reviews=("hits","size"),text_reviews=("has_text","sum"),matched=("matched","sum"),score_sum=("score","sum"),sq=("sq","sum")))
r = s.merge(pd.concat(pieces).groupby(level=0).sum(),left_on="gmap_id",right_index=True,how="left")
fields = ["reviews","text_reviews","matched","score_sum","sq"]
r[fields] = r[fields].fillna(0)
r["score"] = r.score_sum/r.matched.replace(0,np.nan)
tot = pd.read_csv(BUILT/"authentic_review_totals.csv").set_index("gmap_id")
verify = r[r.group.isin(["ME","WPME"])].set_index("gmap_id")
for field in ["text_reviews","reviews"]:
    assert verify[field].eq(tot[field].reindex(verify.index,fill_value=0)).all(), field
desc = []
for group,g in r.groupby("group"):
    n = int(g.matched.sum())
    avg = g.score_sum.sum()/n
    use = g[g.matched.gt(0)]
    centered = use.score_sum-use.matched*avg
    se = np.sqrt((centered**2).sum()*len(use)/(len(use)-1))/n
    desc.append(dict(group=group,restaurants=len(g),restaurants_scored=len(use),all_ratings=int(g.reviews.sum()),text_reviews=int(g.text_reviews.sum()),matched_reviews=n,share_text_reviews_matched=n/g.text_reviews.sum(),review_mean=avg,review_sd=np.sqrt(max(0,(g.sq.sum()-n*avg**2)/(n-1))),review_se_clustered_restaurant=se,restaurant_mean=use.score.mean(),restaurant_sd=use.score.std(),restaurant_se=use.score.sem()))
pd.DataFrame(desc).to_csv(out/"continuum_descriptives.csv",index=False)
d = r.dropna(subset=["score","county_fips"]).copy()
d["wp"] = d.group.eq("WPME").astype(float)
d["med"] = d.group.eq("MED").astype(float)
model = Fit(d,"score",["wp","med"],["county_fips"],dof_adjust=True)
rows = [dict(comparison=lab,restaurants=len(d),counties=model.G,**model.lin(**terms)) for lab,terms in [("WPME minus ME",dict(wp=1)),("MED minus ME",dict(med=1)),("WPME minus MED",dict(wp=1,med=-1))]]
pd.DataFrame(rows).to_csv(out/"continuum_county_fe.csv",index=False)
print(pd.DataFrame(desc).to_string(index=False)); print(pd.DataFrame(rows).to_string(index=False))
