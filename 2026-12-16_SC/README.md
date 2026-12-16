# 2026-12-16_SC: exploration folder (Susie Choe)

New and exploratory analyses for "Hiding Their True Colors" go in this folder, on the
`exploration-2026-12-16_SC` branch. Nothing here changes the committed pipeline in
`archival_analysis_final_2026-11-23/`. No raw files, reviewer IDs or review text are kept here.

## Baseline check, 2026-12-16

Run in a cloud workspace with Python 3.12 (numpy 2.3.5, pandas 3.0.1, scipy 1.18.1, matplotlib 3.11.2)
and R 4.3.3 (sf 1.0.15, fixest 0.14.2).

1. `python run_all.py` from the committed `frozen/` tables: all 31 output CSVs match the committed
   ones (identical or float noise below 1e-13) and `RESULTS.md` is identical.
2. Rebuild from raw (`01`-`04`, raw inputs filtered on the fly from Dropbox to the 44,397 sample
   restaurants and the columns the build reads): `frozen/restaurants.csv`, `event_cells.csv.gz` and
   `timeline_cells.csv.gz` match the committed tables row for row, and all 31 outputs match again.

Targets confirmed:

| Exhibit | Term | Estimate (SE) | N |
|---|---|---|---|
| Table 5 col 1 | ME x After travel ban x Trump share | -0.035 (0.014) | 170,379 restaurant-periods |
| Table 4 col 4 | Middle Eastern ancestry | -0.058 (0.011) | 3,895 |

Note on fixest: from fixest 0.13 the default `fixef.rm = "perfect_fit"` drops singletons, which
changes N and SEs slightly in the fixest verification scripts. `setFixest_estimation(fixef.rm = "infinite_coef")`
restores the older default, and then the verification CSVs match exactly.

The raw descriptive scans (`12`, `14`, `18`, `22`) were not rerun: they need review text and full
reviewer histories, which were not copied.
