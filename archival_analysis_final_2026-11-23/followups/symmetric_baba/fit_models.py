"""Rerun the paper models with a shared baba ghanoush screen for WPME and ME."""
from pathlib import Path
from runpy import run_path
import sys

import pandas as pd
from scipy.stats import t

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
CACHE = BASE / "built/symmetric_baba"
BABA = HERE.parent / "consistent_baba"
sys.path.insert(0, str(BABA))
script = run_path(str(BABA / "rerun.py"))
paper = script["paper"]
events = [("E", 100, "2016 election"), ("B", 200, "Travel ban")]


def result(fit, data, table, model, term, weights, sample):
    est = fit.lin(**weights)
    radius = t.ppf(.975, fit.G - 1) * est["se"]
    return dict(table=table, model=model, term=term, sample=sample, **est,
                low=est["est"] - radius, high=est["est"] + radius,
                periods=fit.n, counties=fit.G,
                n_wpme=data.loc[data.WP, "gmap_id"].nunique(),
                n_me=data.loc[data.ME, "gmap_id"].nunique(),
                n_american=data.loc[data.american, "gmap_id"].nunique())


def fit_table5(restaurants, sample):
    rows = []
    for outcome in ["rating", "onestar", "relative"]:
        _, (_, d) = paper.samples(*paper.table5_cells(outcome, script["CACHE"]), cohort=restaurants)
        vote_share = paper.zscore(d.trump_share, "continuous")
        terms = []
        for group in ["ME", "WP"]:
            for suffix, period, _ in events:
                term = group + suffix
                d[term] = (d[group] & d.bin.eq(period)).astype(float)
                d[term + "Z"] = d[term] * vote_share
                terms.extend([term, term + "Z"])
        terms.append("lnn")
        fit = paper.Fit(d, "y", terms, ["gmap_id", "cb"])
        for term in terms:
            rows.append(result(fit, d, "main", outcome, term, {term: 1}, sample))
        for suffix, _, name in events:
            contrast = {f"WP{suffix}Z": 1, f"ME{suffix}Z": -1}
            rows.append(result(fit, d, "main", outcome, f"WPME minus ME | {name}", contrast, sample))
    return rows


def table6_data(restaurants):
    old = pd.read_csv(paper.FROZEN / "event_cells.csv.gz")
    old = old[old.kind.eq("event") & old.event.isin(dict(paper.FOCUS)) & old.bin.between(-5, 0)]
    extra = pd.read_csv(script["CACHE"] / "events.csv.gz")
    old, extra = [d.rename(columns={"mean": "y"}) for d in (old, extra)]
    _, (_, d) = paper.samples(old, extra, gap=True, cohort=restaurants)
    d["After"] = (d.WP & d.bin.eq(0)).astype(float)
    d["AfterZ"] = d.After * paper.zscore(d.trump_share, "continuous")
    d["rid"] = d.gmap_id + "|" + d.event
    d["cbe"] = d.cb + "|" + d.event
    return d


def symmetric_election_data():
    restaurants, _ = script["classification"]()
    matches = pd.read_csv(CACHE / "me_baba.csv")
    assert set(matches.gmap_id) == set(restaurants.loc[restaurants.me_national, "gmap_id"])
    restaurants["me_national"] &= restaurants.gmap_id.isin(matches.loc[matches.eligible, "gmap_id"])
    return table6_data(restaurants).query("event == '2016 election'").copy()


def fit_table6(restaurants, sample):
    d = table6_data(restaurants)
    terms = ["After", "AfterZ", "lnn"]
    rows = []
    for name in ["2016 election", "Travel ban", "pooled"]:
        sample_data = d if name == "pooled" else d[d.event.eq(name)]
        fit = paper.Fit(sample_data, "y", terms, ["rid", "cbe"])
        for term in terms:
            rows.append(result(fit, sample_data, "gap", name, term, {term: 1}, sample))
    return rows


def check_baseline(outcomes):
    keys = ["table", "model", "term"]
    archived = pd.concat([pd.read_csv(BABA / filename) for filename in ("table5.csv", "table6.csv")]).set_index(keys)
    baseline = outcomes[outcomes["sample"].eq("original_food_screen")].set_index(keys)
    baseline = baseline.loc[archived.index].sort_index()
    archived = archived.sort_index()
    for name in ["est", "se", "p", "periods", "counties"]:
        assert (baseline[name] - archived[f"{name}_consistent"]).abs().max() < 1e-8, name


def run():
    restaurants, _ = script["classification"]()
    if "--archived-only" in sys.argv:
        # Validate the workflow while the consistent spelling scan runs.
        matches = pd.read_csv(BASE / "built/eggplant_mentions.csv").query("baba_check > 0")
        ids, output = set(matches.gmap_id), CACHE
        CACHE.mkdir(parents=True, exist_ok=True)
    else:
        matches = pd.read_csv(CACHE / "me_baba.csv")
        assert set(matches.gmap_id) == set(restaurants.loc[restaurants.me_national, "gmap_id"])
        ids, output = set(matches.loc[matches.eligible, "gmap_id"]), HERE
    symmetric = restaurants.copy()
    symmetric["me_national"] &= symmetric.gmap_id.isin(ids)
    rows = []
    for sample, cohort in [("original_food_screen", restaurants), ("both_groups_baba", symmetric)]:
        rows.extend(fit_table5(cohort, sample))
        rows.extend(fit_table6(cohort, sample))
    outcomes = pd.DataFrame(rows)
    check_baseline(outcomes)
    outcomes.to_csv(output / "results.csv", index=False)
    pd.DataFrame([
        {"group": "WPME", "previous_rule": int((restaurants.wpme | restaurants.added).sum()),
         "symmetric_rule": int((symmetric.wpme | symmetric.added).sum())},
        {"group": "ME", "previous_rule": int(restaurants.me_national.sum()),
         "symmetric_rule": int(symmetric.me_national.sum())},
    ]).to_csv(output / "population.csv", index=False)
    focus = outcomes[(outcomes.term.eq("AfterZ")) | (outcomes.model.eq("rating") & outcomes.term.str.startswith("WPME minus ME"))]
    print(focus[["table", "model", "term", "sample", "est", "low", "high", "p", "periods", "n_wpme", "n_me"]].to_string(index=False))


if __name__ == "__main__":
    run()
