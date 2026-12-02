"""Report Table 5 with the paper's log review-count control and Table 6 with stacked cell N."""
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from common import Fit, zscore

def estimate(base):
    s = pd.read_csv(base/"frozen/restaurants.csv",dtype={"county_fips":str}).dropna(subset=["trump_share"])
    s = s.loc[s.me_national|s.wpme|s.american,["gmap_id","county_fips","trump_share","wpme","me_national","american"]]
    d = pd.read_csv(base/"frozen/timeline_cells.csv.gz").merge(s,on="gmap_id",validate="many_to_one")
    d["cb"] = d.county_fips+"_"+d.bin.astype(str)
    z = zscore(d.trump_share,"continuous")
    terms = []
    for g,col in [("ME","me_national"),("WP","wpme")]:
        for ev,bn in [("B",200),("E",100)]:
            name = g+ev
            d[name] = (d[col] & d.bin.eq(bn)).astype(float)
            d[name+"Z"] = d[name]*z
            terms.extend([name,name+"Z"])
    d["logn"] = np.log(d.n)
    fit = Fit(d,"mean",terms+["logn"],["gmap_id","cb"])
    t5 = dict(table="5 column 1",term="ME x After ban x Trump share",N=len(d),**fit.lin(MEBZ=1))
    ev = pd.read_csv(base/"frozen/event_cells.csv.gz",usecols=["gmap_id","kind","event","bin"])
    cohort = s.loc[s.me_national|s.wpme,"gmap_id"]
    n = (ev.gmap_id.isin(cohort)&ev.kind.eq("event")&ev.event.isin(["2016 election","Travel ban"])&ev.bin.between(-5,0)).sum()
    ev_est = pd.read_csv(base/"outputs/exhibit3_events.csv")
    row = ev_est.query("me_list=='national' and trump_measure=='continuous' and window=='first 6 weeks' and event=='POOLED: election and travel ban'").iloc[0]
    return [t5,dict(table="6 pooled",term="WPME x After x Trump share",N=int(n),**row[["est","se","p"]].to_dict())]

if __name__ == "__main__":
    base = here.parent
    variant = Path(sys.argv[1])
    committed = Path(sys.argv[2])
    cols = ["me_list","quantity"]
    actual = pd.read_csv(variant/"compare_exhibit3_which_group_moves.csv")
    original = pd.read_csv(committed/"exhibit3_which_group_moves.csv").set_index(cols).sort_index()
    extracted = actual.set_index(cols).sort_index().filter(regex="_original$").rename(columns=lambda k:k.removesuffix("_original"))
    pd.testing.assert_frame_equal(original,extracted,atol=1e-10,rtol=0)
    o,v = (pd.DataFrame(estimate(path)) for path in [base,variant])
    assert o.N.tolist()==[170379,28322] and round(o.est.iloc[0],3)==-.035
    result = o.merge(v,on=["table","term"],suffixes=("_original","_variant"),validate="one_to_one")
    result.to_csv(variant/"compare_paper_tables.csv",index=False)
    print(result.to_string(index=False))
