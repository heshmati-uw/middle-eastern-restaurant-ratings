"""Robustness variants for the archival analysis (Hiding Their True Colors), without touching the original folder.

Each variant copies archival_analysis_final_2026-11-23 into robustness/variants/<name>/, changes the sample there,
reruns the exhibit scripts in the copy, and writes compare_<exhibit>.csv files (original vs variant) next to the copy's outputs.

  1. Drop Turkish restaurants (open question 10). Needs only frozen/, so it runs anywhere.
       python run_variant.py --analysis <archival folder> --variant drop_turkish
     Also drop Mediterranean-first restaurants with a Turkish-sounding business name (needs the master frame for names):
       python run_variant.py --analysis <archival folder> --variant drop_turkish --frame <project root>

  2. Broader eggplant dishes (open question 11). Needs built/ (reviews_exact, county_fips.csv, sample_restaurants.csv)
     and the output of scan_eggplant_dishes.py.
       python run_variant.py --analysis <archival folder> --variant eggplant --dishes core
       python run_variant.py --analysis <archival folder> --variant eggplant --dishes extended

Python 3.12 with numpy, pandas, scipy, matplotlib (as for run_all.py).
"""
import sys, json, shutil, pathlib, argparse, subprocess
import pandas as pd

HERE = pathlib.Path(__file__).resolve().parent
TURKISH_CATEGORY = r"\bturkish\b"
# Business-name markers for the optional name-based drop. Reviewed by hand: see dropped_restaurants.csv after a run.
TURKISH_NAME = r"\b(?:turk|turkish|turkiye|turkey|istanbul|constantinople|anatolia|anatolian|ottoman|bosphorus|bosporus|cappadocia|kapadokya|ankara|izmir|antalya|bodrum|doner|kebap|pide|lahmacun)\b"
# Exhibit scripts that read only frozen/ (cells are rebuilt from built/reviews_exact when missing).
SCRIPTS = ["05_label_choice.py", "06_levels.py", "07_events.py", "08_figures.py", "10_positioning_over_time.py", "11_story_figures.py",
           "13_star_breakdown.py", "21_each_group_over_time.py", "30_publication_figures.py", "09_results_summary.py"]
CELLS = ["event_cells.csv.gz", "timeline_cells.csv.gz", "star_cells.csv.gz", "story_timeline_cells.csv.gz", "story_timeline_cells_3group.csv.gz"]
COMPARE = ["exhibit1_label_choice", "exhibit2_levels", "exhibit3_events", "exhibit3_which_group_moves", "exhibit3_shared_baseline",
           "exhibit3_gap_levels", "exhibit4_positioning_over_time", "desc_star_breakdown", "figure5_data", "figure7_data"]

ap = argparse.ArgumentParser()
ap.add_argument("--analysis", required=True, help="path to archival_analysis_final_2026-11-23")
ap.add_argument("--variant", required=True, choices=["drop_turkish", "eggplant"])
ap.add_argument("--frame", help="project root; for drop_turkish, also drop Turkish-named Mediterranean-first restaurants")
ap.add_argument("--dishes", default="core", choices=["core", "extended"], help="eggplant: which dish list counts")
ap.add_argument("--mentions", help="eggplant: path to eggplant_mentions.csv (default <analysis>/built/eggplant_mentions.csv)")
ap.add_argument("--out", help="output folder (default robustness/variants/<name>)")
a = ap.parse_args()

SRC = pathlib.Path(a.analysis).resolve()
name = a.variant + ("_names" if a.frame else "") + ("_" + a.dishes if a.variant == "eggplant" else "")
DEST = pathlib.Path(a.out).resolve() if a.out else HERE / "variants" / name
if DEST.exists():
    shutil.rmtree(DEST)
shutil.copytree(SRC, DEST, ignore=shutil.ignore_patterns("built", "__pycache__", "variants", "results_eggplant_*"))
(DEST / "built").mkdir()
log = {"variant": name, "source": str(SRC)}

if a.variant == "drop_turkish":
    s = pd.read_csv(DEST / "frozen" / "restaurants.csv", dtype={"county_fips": str, "state_fips": str})
    drop = s.first_category.fillna("").str.contains(TURKISH_CATEGORY, case=False)
    s["drop_reason"] = drop.map({True: "first category Turkish", False: ""})
    if a.frame:
        m = pd.read_csv(pathlib.Path(a.frame) / "analysis/2025-08-18-rohan/categorized output/all-states.csv", usecols=["gmap_id", "business_name"], low_memory=False)
        s = s.merge(m, on="gmap_id", how="left")
        named = s.med_first & s.business_name.fillna("").str.contains(TURKISH_NAME, case=False) & ~drop
        s.loc[named, "drop_reason"] = "Mediterranean-first, Turkish name"
        drop = drop | named
    cols = [c for c in ["gmap_id", "business_name", "first_category", "drop_reason", "med_first", "wpme", "me_national", "me_original", "n_reviews"] if c in s]
    s[drop][cols].to_csv(DEST / "dropped_restaurants.csv", index=False)
    log["dropped"] = s[drop].drop_reason.value_counts().to_dict()
    log["dropped_by_group"] = {k: int(s[drop][k].sum()) for k in ["wpme", "me_national", "me_original"]}
    s[~drop].drop(columns=["drop_reason", "business_name"], errors="ignore").to_csv(DEST / "frozen" / "restaurants.csv", index=False)
    # frozen cell files are merged onto restaurants.csv in every script, so dropped restaurants fall out of all models.

else:
    built = SRC / "built"
    mentions = pd.read_csv(a.mentions or built / "eggplant_mentions.csv")
    dishes = json.loads((HERE / "eggplant_dishes.json").read_text())
    use = list(dishes["core"]) + (list(dishes["extended"]) if a.dishes == "extended" else [])
    mentions["eggplant"] = mentions[use].gt(0).any(axis=1)
    smp = pd.read_csv(built / "sample_restaurants.csv", low_memory=False).merge(mentions[["gmap_id", "eggplant"]], on="gmap_id", how="left")
    smp["eggplant"] = smp.eggplant.fillna(False).astype(bool)
    before = int(smp.wpme.sum())
    smp["baba"] = smp.baba.astype(bool) | smp.eggplant
    smp["wpme"] = smp.med_first.astype(bool) & smp.baba
    log.update(dishes=use, wpme_before=before, wpme_after=int(smp.wpme.sum()),
               new_wpme=int(smp.wpme.sum() - before), me_national_with_tag=int((smp.me_national & smp.baba).sum()))
    smp.drop(columns="eggplant").to_csv(DEST / "built" / "sample_restaurants.csv", index=False)
    for f in ["reviews_exact", "county_fips.csv"]:
        source = built / f
        target = DEST / "built" / f
        try:
            target.symlink_to(source, target_is_directory=source.is_dir())
        except OSError:
            if source.is_dir():
                shutil.copytree(source, target, copy_function=shutil.copyfile)
            else:
                shutil.copyfile(source, target)
    for f in CELLS:
        (DEST / "frozen" / f).unlink(missing_ok=True)
    subprocess.run([sys.executable, "04_build_frozen.py"], cwd=DEST, check=True)

for sc in SCRIPTS:
    print(">>", sc, flush=True)
    subprocess.run([sys.executable, sc], cwd=DEST, check=True, stdout=subprocess.DEVNULL)

# original vs variant, side by side
for ex in COMPARE:
    o, v = pd.read_csv(SRC / "outputs" / (ex + ".csv")), pd.read_csv(DEST / "outputs" / (ex + ".csv"))
    keys = [c for c in o.columns if not pd.api.types.is_numeric_dtype(o[c]) or c in ("period", "first_review_year")]
    keys = [k for k in keys if k not in ("date", "start", "mid")]
    vals = [c for c in o.columns if c not in keys and c not in ("date", "start", "mid")]
    c = o.merge(v, on=keys, how="outer", suffixes=("_original", "_variant"), validate="one_to_one")
    c[keys + [x + s for x in vals for s in ("_original", "_variant")]].to_csv(DEST / ("compare_" + ex + ".csv"), index=False)
(DEST / "variant_log.json").write_text(json.dumps(log, indent=2, default=str))
print(json.dumps(log, indent=2, default=str))
print("Done. Outputs in", DEST / "outputs", "; comparisons in", DEST)
