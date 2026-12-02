"""Compare the paper specifications under the original and expanded baba spelling rule.

Run 'python compare.py prepare' then 'python compare.py main' and, after
added_reviewer_cells.py finishes, 'python compare.py relative'.
"""
from pathlib import Path
import sys
import json

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
sys.path.insert(0, str(BASE))
from common import BUILT, FROZEN, Fit, FOCUS, zscore

CACHE = BUILT / "broader_baba"
KEY = ["gmap_id", "bin"]
S = pd.read_csv(FROZEN / "restaurants.csv", dtype={"county_fips": str}).merge(
    pd.read_csv(BUILT / "eggplant_mentions.csv", usecols=["gmap_id","baba_check"]),
    on="gmap_id", how="left", validate="one_to_one")
S["added"] = S.med_first & ~S.wpme & S.baba_check.gt(0)
assert S.added.sum() == 263 and S.wpme.sum() == 1737
assert not (S.added & (S.me_national | S.american)).any()


def prepare():
    CACHE.mkdir(parents=True, exist_ok=True)
    ids = set(S.loc[S.added & S.trump_share.notna(), "gmap_id"])
    pieces = []
    paths = sorted((BUILT / "reviews_exact").glob("*.csv.gz"))
    assert len(paths) == 52
    for path in paths:
        d = pd.read_csv(path)
        pieces.append(d[d.gmap_id.isin(ids)])
    r = pd.concat(pieces, ignore_index=True).drop_duplicates()
    day = pd.to_datetime(r.time_ms, unit="ms").dt.floor("D")
    events = []
    for name, date in FOCUS:
        bn = (day - pd.Timestamp(date)).dt.days // 42
        d = r.assign(bin=bn).loc[bn.between(-5, 0)]
        c = d.groupby(KEY).rating.agg(["mean", "size"]).rename(columns={"size":"n"})
        events.append(c.reset_index().assign(event=name))
    pd.concat(events).to_csv(CACHE / "events.csv.gz", index=False)
    e = (day - pd.Timestamp(FOCUS[0][1])).dt.days // 42
    b = (day - pd.Timestamp(FOCUS[1][1])).dt.days // 42
    lab = np.select([e.between(-5,-1), e.eq(0), b.eq(0)], [e,100,200], -999)
    d = r.assign(bin=lab, one=r.rating.eq(1).astype(int)).loc[lab != -999]
    d.groupby(KEY).agg(mean=("rating","mean"), n=("rating","size"), ones=("one","sum")).to_csv(CACHE / "timeline.csv.gz")
    scores = []
    paths = sorted((BUILT / "continuum_scored").glob("*.csv.gz"))
    assert len(paths) == 52
    for path in paths:
        d = pd.read_csv(path, usecols=["gmap_id","score"])
        scores.append(d.groupby("gmap_id").score.agg(["sum","count"]))
    totals = pd.concat(scores).groupby(level=0).sum()
    totals["score"] = totals["sum"] / totals["count"].replace(0,np.nan)
    ss = S.join(totals, on="gmap_id")
    rows = []
    for name, wp in [("Original", ss.wpme), ("Expanded", ss.wpme | ss.added)]:
        for group, mask in [("WPME",wp), ("ME",ss.me_national)]:
            d = ss.loc[mask]
            rows.append(dict(definition=name,group=group,restaurants=len(d),
                             scored_restaurants=d.score.count(),scored_reviews=int(d["count"].sum()),
                             restaurant_mean=d.score.mean()))
    desc = pd.DataFrame(rows)
    original = pd.read_csv(HERE.parent / "results/continuum_descriptives.csv").set_index("group")
    for row in desc[desc.definition.eq("Original")].itertuples():
        ref = original.loc[row.group]
        assert abs(row.restaurant_mean-ref.restaurant_mean)<1e-10 and row.scored_restaurants==ref.restaurants_scored
    desc.to_csv(HERE / "authenticity_means.csv",index=False)


def table5_cells(model, cache=CACHE):
    if model == "relative":
        return (pd.read_csv(FROZEN/"leniency_cells.csv.gz").rename(columns={"rel_mean":"y"}),
                pd.read_csv(cache/"added_leniency_cells.csv.gz").rename(columns={"rel_mean":"y"}))
    extra = pd.read_csv(cache/"timeline.csv.gz")
    if model == "rating":
        old = pd.read_csv(FROZEN/"timeline_cells.csv.gz").rename(columns={"mean":"y"})
        extra["y"] = extra["mean"]
    else:
        old = pd.read_csv(FROZEN/"star_cells.csv.gz")
        old["n"] = old[["n1","n2","n3","n4","n5"]].sum(axis=1)
        old["y"] = 100*old.n1/old.n
        extra["y"] = 100*extra.ones/extra.n
    return old, extra


def samples(old, extra, gap=False, cohort=S):
    keys = KEY + (["event"] if gap else [])
    cols = keys + ["y","n"]
    old = old.loc[~old.gmap_id.isin(cohort.loc[cohort.added, "gmap_id"]), cols]
    assert not extra.duplicated(keys).any() and not old.duplicated(keys).any()
    for definition, incl in [("Original",False),("Expanded",True)]:
        s = cohort.assign(WP=cohort.wpme | (cohort.added & incl), ME=cohort.me_national)
        s = s[(s.WP | s.ME | (s.american & (not gap))) & s.trump_share.notna()]
        d = pd.concat([old,extra[cols]],ignore_index=True) if incl else old
        d = d.merge(s[["gmap_id","county_fips","WP","ME","trump_share","american"]],
                    on="gmap_id",validate="many_to_one")
        d["cb"] = d.county_fips+"_"+d.bin.astype(str)
        d["lnn"] = np.log(d.n)
        yield definition,d


def estimates(table, model, definition, d, terms, fes):
    f = Fit(d,"y",terms,fes)
    base = dict(table=table,model=model,definition=definition,periods=len(d),counties=f.G,
                restaurants=d.gmap_id.nunique(),wpme=d.loc[d.WP,"gmap_id"].nunique(),
                me=d.loc[d.ME,"gmap_id"].nunique(),american=d.loc[d.american,"gmap_id"].nunique())
    return [dict(**base, term=t, **f.lin(**{t:1})) for t in terms]


def run(mode, cache=CACHE, cohort=S, output=HERE):
    result = []
    for model in (["relative"] if mode=="relative" else ["rating","onestar"]):
        for definition,d in samples(*table5_cells(model,cache),cohort=cohort):
            z = zscore(d.trump_share,"continuous")
            terms = []
            for g in ["ME","WP"]:
                for k,bn in [("B",200),("E",100)]:
                    t = g+k
                    d[t] = (d[g] & d.bin.eq(bn)).astype(float)
                    d[t+"Z"] = d[t]*z
                    terms.extend([t,t+"Z"])
            result.extend(estimates("main",model,definition,d,terms+["lnn"],["gmap_id","cb"]))
    if mode=="main":
        ev = pd.read_csv(FROZEN/"event_cells.csv.gz")
        ev = ev[ev.kind.eq("event") & ev.event.isin(dict(FOCUS)) & ev.bin.between(-5,0)]
        extra = pd.read_csv(cache/"events.csv.gz")
        for definition,d in samples(ev.rename(columns={"mean":"y"}),extra.rename(columns={"mean":"y"}),gap=True,cohort=cohort):
            d["After"] = (d.WP & d.bin.eq(0)).astype(float)
            d["AfterZ"] = d.After*zscore(d.trump_share,"continuous")
            d["rid"] = d.gmap_id+"|"+d.event
            d["cbe"] = d.cb+"|"+d.event
            for event in ["Travel ban","2016 election","pooled"]:
                v = d if event=="pooled" else d[d.event.eq(event)]
                result.extend(estimates("gap",event,definition,v,["After","AfterZ","lnn"],["rid","cbe"]))
    a = pd.DataFrame(result)
    project = Path(json.loads((BASE.parents[1]/"analysis_clean/config.json").read_text())["source_root"])
    archived = pd.read_csv(project/"analysis/final_2026_11_23/outputs/paper/models.csv")
    ids = ["table","model","term"]
    original = a[a.definition.eq("Original")].merge(archived,on=ids,validate="one_to_one",suffixes=("","_paper"))
    assert len(original)*2==len(a)
    for field in ["est","se","p"]:
        np.testing.assert_allclose(original[field],original[field+"_paper"],rtol=0,atol=1e-7)
    assert (original.periods==original.n).all() and (original.counties==original.clusters).all()
    for table, t in a.groupby("table"):
        v = t.drop(columns="definition")
        wide = v[t.definition.eq("Original")].merge(v[t.definition.eq("Expanded")],on=ids,
                         suffixes=("_original","_expanded"),validate="one_to_one")
        if mode=="relative":
            p = output/"table5.csv"
            wide = pd.concat([pd.read_csv(p).query("model != 'relative'"),wide],ignore_index=True)
        wide.to_csv(output/("table5.csv" if table=="main" else "table6.csv"),index=False)
    print("Verified",len(original),"original coefficients, standard errors, p values and model Ns.")


if __name__=="__main__":
    mode = sys.argv[1]
    if mode=="prepare":
        prepare()
    elif mode in ["main","relative"]:
        run(mode)
    else:
        raise ValueError(mode)
