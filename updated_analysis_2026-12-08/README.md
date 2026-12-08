# Hiding Their True Colors · December 8, 2026

This snapshot contains the analysis behind the coauthor deck and the December 7 methods PDF. The December 8 update uses capped confidence intervals on slides 16 and 20. The main ratings estimate is **+0.0277 stars per 10 percentage points of county Trump vote share** (*p* = .086, 95% CI [−0.0039, +0.0593]) for the change in the WPME–ME gap. The sample includes **662 ME and 1,079 WPME restaurants**, **336 counties**, and **62,164 ratings**.

- [Methods PDF shared with coauthors](methods/methods-outline_2026-12-07.pdf)
- [Methods outline with slide crosswalk](methods/methods-outline.md)
- [Raw data sources and exact shared Dropbox paths](DATA_SOURCES.md)
- [Current coauthor deck](page://page_2426fecb07d08191b52960bfe35e37f3)

| Analysis | Saved results | Reproduction code |
|---|---|---|
| Figure 1. Pilot label inferences and all 12 national cuisines | [Pilot tables and stacked figure](results/pilot/) | [Qualtrics loader, paired tests, and plot](code/plot_pilot_survey_reference_2026_12_04.R) |
| Slide 11. Positioning, dish evidence, and sample | [Funnel and category counts](results/sample/) | [Restaurant census and linkage](code/build_private_inputs.py), [raw review scanner](code/scan_three_group_reviews_2026_12_04.py), [funnel and dish counts](code/sample_funnel.py) |
| Slide 12. Authenticity and change in ratings | [Baseline figures and tables](results/baseline/) | [Restaurant pairs](code/prepare_122_day_figures_2026_12_04.py), [models and figures](code/plot_122_day_figures_2026_12_04.R) |
| Slides 13 and 16. Roughly six-week pre-trends | [Adjusted pre-trends and weekly context from the methods PDF](results/pretrends/) | [Six-week blocks](code/prepare_six_week_pretrends_2026_12_08.py), [fixed-effects models and figures](code/plot_six_week_pretrends_2026_12_08.R) |
| Slide 20. Pre-event dish screen | [Election and ban appendix panels](results/appendix/) | [Event-aligned blocks](code/prepare_122_day_figures_2026_12_04.py), [joint tests and fitted comparisons](code/plot_122_day_figures_2026_12_04.R) |
| Missing MENA cuisines and expanded food screen | [Sensitivity estimates](results/robustness/) | [Cuisine evidence audit](code/audit_missing_mena_cuisines_2026_12_06.py), [Iraqi and Palestinian sensitivity](code/robustness_iraqi_palestinian_food_2026_12_06.py) |
| Methods Tables A1–A4 | [Descriptives and correlations](results/tables/) | [Restaurant-level summaries](code/descriptive_tables.R) |

## Reproduce the models with the bundled inputs

From this dated folder, use R 4.5 and the `fixest` package (0.14.2 in the workspace). The bundled [model inputs](model_inputs/) are restaurant-level means and counts with project-specific indices for panel models. The input files contain the columns needed for clustering and fixed effects. The scripts write to `reproduced/` and check the main regression, authenticity comparisons, appendix profiles, and six-week estimates against the archived CSVs.

```sh
Rscript code/reproduce_models.R
```

## Rebuild from the source archives

Use Python with `python -m pip install -r requirements.txt` and install ripgrep (`rg`). Start from this dated folder. Set `DEC08_DROPBOX_ROOT` to your local mount of the shared `Heshmati Choe Frake` project. On Windows PowerShell the setup and run are

```powershell
$env:DEC08_DROPBOX_ROOT = 'C:/Users/heshmati/Foster School of Business Dropbox/Mana Heshmati/Heshmati Choe Frake'
python code/build_private_inputs.py
python code/scan_three_group_reviews_2026_12_04.py $env:DEC08_DROPBOX_ROOT work/evidence --workers 10
python code/scan_three_group_reviews_2026_12_04.py $env:DEC08_DROPBOX_ROOT work/windows --workers 10 --periods
python code/prepare_122_day_figures_2026_12_04.py work/evidence work/windows work/model_inputs --symmetric-any-year --exclude-zaalouk --weekly-ratings --event-study
python code/prepare_six_week_pretrends_2026_12_08.py work/evidence work/windows work/model_inputs
python code/sample_funnel.py work/evidence work/windows work/sample
Rscript code/reproduce_models.R work/model_inputs work/model_results
```

The first review pass identifies each business's first qualifying dish occurrence across review years and extracts ratings for the activity screen. The second pass extracts dated stars and dictionary scores for the two outcome windows. The scripts verify consistency in the overlap. Checkpoints are per archive and depend on input file sizes, timestamps, the target list, and the match rules. Keep the evidence and windows folders separate.

The pilot's original Qualtrics export and the two independent aggregate verification files use the Dropbox locations in [DATA_SOURCES.md](DATA_SOURCES.md). To render the 12-cuisine figure and rerun the paired tests, after creating `work/`, run

```powershell
Rscript code/plot_pilot_survey_reference_2026_12_04.R "$env:DEC08_DROPBOX_ROOT/analysis/final_2026_11_23/built/pilot_export.csv" work/pilot_reproduced.png
```

The Palestinian/Iraqi robustness first scans candidate wording and then applies decisions from a context audit. The exact run requires the private `accepted_private.csv` with the columns `gmap_id` and `country`. See [DATA_SOURCES.md](DATA_SOURCES.md) for its workspace location. To reproduce, run `python code/robustness_iraqi_palestinian_food_2026_12_06.py work/iraqi_palestinian --evidence work/evidence --windows work/windows --audited PATH_TO_ACCEPTED_PRIVATE_CSV`. Then use `Rscript code/plot_122_day_figures_2026_12_04.R work/iraqi_palestinian reference/inputs/medsl-countypres-2000-2016.csv --two-group-no-fe`. The expanded specification adds 22 ME and 22 WPME restaurants and estimates an interaction of about +0.026 stars (*p* = .096).

## Methods PDF and December 8 figures

The December 7 PDF describes the separate election and ban event studies using 14-day blocks and plots the vote-share interaction on its own. The December 8 outline records the additions in the current deck. Slide 16 uses the final rating cohort across six roughly six-week blocks. Zero is each fitted series' average across the three pre-election blocks. Slide 20 keeps the separate event windows and pre-event dish screens and shows the fitted gap changes at 25%, 50%, and 75%, each relative to the last 14 days before the indicated event. The original joint interaction tests and the new fitted profiles are both archived.
