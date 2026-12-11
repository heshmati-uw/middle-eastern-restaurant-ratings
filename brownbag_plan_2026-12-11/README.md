# Brown bag follow-ups (December 11, 2026)

This folder holds the empirical plan written after the December 9 brown bag ([PLAN.md](PLAN.md)) and the first round of runs that the repo files allow ([RESULTS.md](RESULTS.md)).

Run from this folder with `python3 -I code/runs.py`. The script needs only numpy and pandas. It reads the December 8 restaurant-level model inputs (`../updated_analysis_2026-12-08/model_inputs/`), the MEDSL county returns in that folder, and the November 23 frozen county covariates and first-review dates (`../archival_analysis_final_2026-11-23/frozen/`). It writes CSVs to `results/`. Standard errors are county-clustered CR1 with the same small-sample factors as the December 8 R code, and tests use t with G - 1 degrees of freedom. The script first reproduces the December 8 main estimate and stops if any coefficient, standard error or p-value differs from the archived CSV.

No review text, reviewer IDs or business names are read or written here.

## A2 American benchmark (added December 11)

`python3 -I code/build_american_pairs.py PATH` builds `results/A2_american_pairs.csv` from the November 23 review extract (`reviews_exact`, one gzipped CSV per state with restaurant, time and stars). The extract is not in the repo and the output carries no restaurant IDs. Then `python3 -I code/a2_benchmark.py` runs A2 and A5.
