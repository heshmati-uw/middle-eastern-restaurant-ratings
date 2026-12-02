"""After scan.py, run 'python rerun.py main' and 'python rerun.py relative'.

Reuse the previous table specifications and reviewer history scan. Keep all
business and reviewer identifiers under built/. Report three definitions.
"""
import importlib
import subprocess
from multiprocessing import Pool
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from scan import BASE, CACHE, DATA, HERE, SRC

PREVIOUS = HERE.parent/"broader_baba"
sys.path.insert(0,str(PREVIOUS))
import compare as paper


def classification():
    audit = pd.read_csv(CACHE/"classification.csv").set_index("gmap_id")
    s = paper.S.copy()
    assert set(audit.index)==set(s.loc[s.med_first,"gmap_id"])
    previous = set(s.loc[s.med_first & (s.added|s.wpme),"gmap_id"])
    assert previous==set(audit.index[audit.previous_wpme])
    added = set(audit.index[audit.newly_wpme])
    assert not previous.intersection(added)
    s["added"] |= s.gmap_id.isin(added)
    return s, added


def timeline(d):
    days = pd.to_datetime(d.time_ms,unit="ms").dt.floor("D")
    e = (days-pd.Timestamp("2016-11-08")).dt.days//42
    b = (days-pd.Timestamp("2017-01-27")).dt.days//42
    d = d.assign(bin=np.select([e.between(-5,-1),e.eq(0),b.eq(0)],[e,100,200],-999))
    return d[d.bin.ne(-999)]


def append_cells(old, new, keys):
    assert not set(old.gmap_id).intersection(new.gmap_id)
    cells = pd.concat([old,new],ignore_index=True)
    assert not cells.duplicated(keys).any()
    return cells


def prepare_ratings(s, added):
    use = set(s.loc[s.added & s.trump_share.notna(),"gmap_id"])
    r = pd.concat([pd.read_csv(f,dtype={"user_id":str}) for f in sorted((CACHE/"windows").glob("*.csv.gz"))],
                  ignore_index=True).drop_duplicates()
    r = r[r.gmap_id.isin(use)].copy()
    timeline(r[r.gmap_id.isin(added)]).to_csv(CACHE/"new_window_users.csv.gz",index=False)
    r = r[["gmap_id","time_ms","rating"]].drop_duplicates()
    d = timeline(r)
    cells = d.assign(one=d.rating.eq(1).astype(int)).groupby(paper.KEY).agg(
        mean=("rating","mean"),n=("rating","size"),ones=("one","sum")).reset_index()
    days = pd.to_datetime(r.time_ms,unit="ms").dt.floor("D")
    events = []
    for name,date in paper.FOCUS:
        bn = (days-pd.Timestamp(date)).dt.days//42
        d = r.assign(bin=bn)[bn.between(-5,0)]
        events.append(d.groupby(paper.KEY).agg(mean=("rating","mean"),n=("rating","size")).reset_index().assign(event=name))
    for filename, df, keys in [("timeline",cells,paper.KEY),("events",pd.concat(events),paper.KEY+["event"])]:
        ref = pd.read_csv(paper.CACHE/(filename+".csv.gz")).set_index(keys).sort_index()
        old = df[~df.gmap_id.isin(added)].set_index(keys).sort_index()
        pd.testing.assert_frame_equal(old[ref.columns],ref,check_dtype=False,rtol=0,atol=1e-12)
        df.to_csv(CACHE/(filename+".csv.gz"),index=False)


def reviewer_cells(cache=CACHE, baseline=paper.CACHE):
    scan_history = importlib.import_module("18_scan_reviewer_leniency")
    prior = pd.read_csv(baseline/"added_leniency_cells.csv.gz")
    r = pd.read_csv(cache/"new_window_users.csv.gz",dtype={"user_id":str})
    if r.empty:
        prior.to_csv(cache/"added_leniency_cells.csv.gz",index=False)
        return
    known = pd.read_csv(DATA/"analysis/final_2026_11_23/built/reviewer_star_counts.csv",dtype={"user_id":str}).set_index("user_id")
    users = set(r.user_id.dropna()) - set(known.index)
    totals = {}
    if users:
        paths = sorted(SRC.glob("review-*.json.gz"),key=lambda p:-p.stat().st_size)
        assert len(paths)==52
        print(f"Counting other ratings for {len(users)} reviewers in {len(paths)} archives.",flush=True)
        with Pool(14,initializer=scan_history.init,initargs=({u.encode() for u in users},)) as pool:
            for part in pool.imap_unordered(scan_history.pass2,paths):
                for u,counts in part.items():
                    prev = totals.setdefault(u.decode(),[0]*5)
                    for i,v in enumerate(counts):
                        prev[i]+=v
    hist = pd.concat([known.loc[known.index.intersection(r.user_id)],pd.DataFrame.from_dict(totals,orient="index",columns=known.columns)])
    r = r.join(hist,on="user_id",validate="many_to_one")
    other = r[known.columns].sum(axis=1)-1
    stars = sum(i*r[f"u{i}"] for i in range(1,6))
    r["rel_mean"] = r.rating-(stars-r.rating)/other.where(other.gt(0))
    cells = r.dropna(subset=["rel_mean"]).groupby(paper.KEY).agg(rel_mean=("rel_mean","mean"),n=("rel_mean","size")).reset_index()
    append_cells(prior,cells,paper.KEY).to_csv(cache/"added_leniency_cells.csv.gz",index=False)


def compare_results():
    for table in ["table5","table6"]:
        ids = ["table","model","term"]
        prev = pd.read_csv(PREVIOUS/(table+".csv")).set_index(ids).sort_index()
        fresh = pd.read_csv(CACHE/(table+".csv")).set_index(ids).sort_index()
        cols = list(fresh.filter(regex="_original$").columns)
        pd.testing.assert_frame_equal(prev.loc[fresh.index,cols],fresh[cols],rtol=0,atol=1e-8)
        out = pd.concat([fresh[cols],prev.loc[fresh.index].filter(regex="_expanded$").rename(
            columns=lambda k:k.replace("_expanded","_previous")),fresh.filter(regex="_expanded$").rename(
            columns=lambda k:k.replace("_expanded","_consistent"))],axis=1)
        out.to_csv(HERE/(table+".csv"))


if __name__=="__main__":
    mode = sys.argv[1]
    s,added = classification()
    if mode=="all":
        prepare_ratings(s,added)
        worker = subprocess.Popen([sys.executable,"-u",__file__,"histories"])
        try:
            paper.run("main",cache=CACHE,cohort=s,output=CACHE)
            compare_results()
        finally:
            if worker.wait():
                raise RuntimeError("Reviewer-history scan failed")
        paper.run("relative",cache=CACHE,cohort=s,output=CACHE)
        compare_results()
        sys.exit(0)
    if mode=="histories":
        reviewer_cells()
        sys.exit(0)
    if mode=="main":
        prepare_ratings(s,added)
    elif mode=="relative":
        reviewer_cells()
    else:
        raise ValueError(mode)
    paper.run(mode,cache=CACHE,cohort=s,output=CACHE)
    compare_results()
