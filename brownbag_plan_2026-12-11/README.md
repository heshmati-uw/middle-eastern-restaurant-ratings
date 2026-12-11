# Brown bag follow-ups (December 11, 2026)

This folder holds the empirical plan written after the December 9 brown bag ([PLAN.md](PLAN.md)) and the first round of runs that the repo files allow ([RESULTS.md](RESULTS.md)).

Run from this folder with `python3 -I code/runs.py`. The script needs only numpy and pandas. It reads the December 8 restaurant-level model inputs (`../updated_analysis_2026-12-08/model_inputs/`), the MEDSL county returns in that folder, and the November 23 frozen county covariates and first-review dates (`../archival_analysis_final_2026-11-23/frozen/`). It writes CSVs to `results/`. Standard errors are county-clustered CR1 with the same small-sample factors as the December 8 R code, and tests use t with G - 1 degrees of freedom. The script first reproduces the December 8 main estimate and stops if any coefficient, standard error or p-value differs from the archived CSV.

No review text, reviewer IDs or business names are read or written here.

## A2 American benchmark (added December 11)

`python3 -I code/build_american_pairs.py PATH` builds `results/A2_american_pairs.csv` from the November 23 review extract (`reviews_exact`, one gzipped CSV per state with restaurant, time and stars). The extract is not in the repo and the output carries no restaurant IDs. Then `python3 -I code/a2_benchmark.py` runs A2 and A5.

## Raw-file items (added December 11)

1. Rebuild the December 8 inputs in a scratch copy of `../updated_analysis_2026-12-08` with the commands in its README (census, roster and county linkage, both review scans, `prepare_122_day_figures_2026_12_04.py`). This needs pyshp, shapely and ripgrep. The review archives can first be filtered to the 7,854 eligible listing IDs, keeping whole lines and all years, because the scans read only those IDs.
2. `python3 -I code/raw/build_private_tables.py DEC08_WORK META_DIR REVIEW_DIR PRIVATE_DIR` writes the private restaurant and review tables and the cohort ID list outside the repo.
3. `python3 -I code/raw/raw_runs.py PRIVATE_DIR` runs the items and writes aggregate CSVs to `results/raw/`.
4. For D1, D2 and the distance part of D5, filter the review archives a second time to the reviewers who rated a cohort restaurant in the two windows (all businesses, all years, keeping gmap_id, user_id, time and rating), one gzipped JSON lines file per state in HISTORY_DIR. Then `python3 -I code/raw/business_counties.py META_DIR COUNTY_ZIP PRIVATE_DIR` places every listing in a county, and `python3 -I code/raw/reviewer_runs.py PRIVATE_DIR HISTORY_DIR` writes the `D1_*`, `D2_*` and `D5_one_star_distance.csv` outputs. The reviewer list, the histories and the county lookup stay outside the repo.
