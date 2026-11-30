# ME paper robustness checks (open questions 10 and 11)

Added 2026-11-30. Run the commands from this folder, with `--analysis ..` pointing at `archival_analysis_final_2026-11-23`. Variant copies go to `robustness/variants/` (ignored by git).

## Where each setting lives

- **Cuisine groups.** `common.py` holds `ME_NATIONAL` (regex on the first Google category, includes "turkish") and `ME_ORIGINAL` (20-label list, no Turkish). `01_build_sample.py` sets `med_first`, `me_national`, `me_original`, `baba` and `wpme`. The main ME group is `me_national`. Every exhibit script reads these flags from `frozen/restaurants.csv`.
- **Baba ghanoush.** Not matched in this repo. `baba` is the `review_baba` column of the upstream frame `analysis/2025-08-18-rohan/categorized output/all-states.csv` (businesses with a hummus or baba mention in any review). WPME = Mediterranean-first and `baba`.

## Check 1. Drop Turkish restaurants

`run_variant.py --variant drop_turkish` removes the 293 restaurants whose first category is "Turkish restaurant" (all in ME national, none in WPME or ME original) and reruns the exhibits in a copy of the folder. It needs only `frozen/`.

```
python run_variant.py --analysis <path>/archival_analysis_final_2026-11-23 --variant drop_turkish
```

Optional: `--frame <project root>` also drops Mediterranean-first restaurants whose business name looks Turkish (Istanbul, Anatolia, Ottoman, doner and so on, list in `TURKISH_NAME`). The names it caught go to `dropped_restaurants.csv` for a check by eye.

Already run here (category drop only). Results are in `results_drop_turkish/` (compare_*.csv put original and variant side by side). The run used numpy and pandas with a small local stand-in for the scipy t and F tail probabilities and no figures; with the same stand-in the unchanged folder reproduced every committed exhibit to within 1e-11, so the numbers should match a local run. Figures were not drawn here.

## Check 2. Broader eggplant dishes

Two steps, both on the machine that holds the raw Google files and `built/`.

```
python scan_eggplant_dishes.py <project root> <path>/archival_analysis_final_2026-11-23 20
python run_variant.py --analysis <path>/archival_analysis_final_2026-11-23 --variant eggplant --dishes core
python run_variant.py --analysis <path>/archival_analysis_final_2026-11-23 --variant eggplant --dishes extended
```

- `scan_eggplant_dishes.py` reads the same raw review files as `03_extract_reviews.py` (about five minutes on 20 workers for the earlier scans) and counts, for each business in the frame, the reviews naming each dish in `eggplant_dishes.json`. It also re-matches baba ghanoush (`baba_check`) to compare with `review_baba`, prints the analog of the paper's 4,313 count, and writes 20 snippets per dish to `built/eggplant_audit.csv` to check for false matches.
- `run_variant.py --variant eggplant` sets `baba` = original baba flag OR any listed dish, so WPME = Mediterranean-first with either. It rebuilds the frozen cell files (new WPME restaurants are not in the committed cells) and reruns the exhibits.
- Spellings: lowercased, Turkish dotless i mapped, accents stripped, hyphens as spaces. So kashk-e bademjan, kashk o bademjan, mirza ghasemi or qasemi, patlıcan salatası, hünkâr beğendi all match, plus Persian script for the two Persian dishes. Tested on sample strings only.
- Core list (Mana's note): kashk-e bademjan, mirza ghasemi, patlıcan salatası, hünkar beğendi. Extended (optional): mutabbal, borani bademjan, khoresh bademjan, imam bayıldı, karnıyarık, ali nazik, zaalouk.

## What each run regenerates

Both variants rerun 05, 06, 07, 08, 10, 11, 13, 21, 30 and 09: label choice (exhibit 1, likely Table 4 and Figure 1), ordinary-times levels (exhibit 2), event models, which group moves and the gap (exhibit 3, likely Tables 5 and 6), positioning over time (exhibit 4), star breakdown (likely Figure 2), figures 5 and 7, and RESULTS.md. The paper-table mapping is from the table order noted on 25 Nov and was not rechecked in Overleaf.

Not regenerated: reviewer leniency (18, 19), authentic mentions and quotes (22, 23, Table 3), the county map (15), the R re-estimation (25) and the pilot. These need `built/` text or R; run them by hand in the variant folder if needed.

## Caveat on the frame

The sample frame holds only businesses with a hummus or baba ghanoush mention in some review. A Mediterranean-first restaurant whose reviews name only, say, mirza ghasemi is not in the frame, so the eggplant check widens the tag within the existing sample rather than the sample itself.
