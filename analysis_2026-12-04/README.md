# Analysis of December 4, 2026

Hiding Their True Colors (Heshmati, Choe). This folder holds the work done on December 4. It adds to the earlier checkpoints and does not replace them. All results are associations.

## Chosen change comparison for the AOM piece

- **WPME.** `Mediterranean restaurant` as the first Google category, with baba ghanoush or another eggplant dip (kashk-e bademjan, mutabbal, zaalouk, mirza ghasemi, borani bademjan) mentioned in a review before January 27, 2017.
- **ME.** First category Middle Eastern, North African or a national cuisine (the December 3 list, without Turkish, Halal, Kebab or Shawarma), with baba or another eggplant dip mentioned in a review in any year. Mention dates are not available for ME in the saved scans.
- **Cohort.** A county vote share and at least one rating in each of Oct 11 to Nov 7, 2016, Nov 8, 2016 to Jan 26, 2017, and Jan 27 to Mar 9, 2017. 417 WPME and 647 ME restaurants in 264 counties.
- **Periods.** After is Nov 8, 2016 to Mar 9, 2017. Before is the 122 days before the election (Jul 9 to Nov 7, 2016).
- **Model.** Restaurant mean rating in each period, restaurant fixed effects, county-by-period fixed effects, WPME x Post, WPME x Post x Trump share (centered at 40%, per 10 points), log review count. County-clustered standard errors (sandwich times G/(G-1), t with G-1 degrees of freedom).

| Term | Estimate | SE | p | 95% interval |
|---|---|---|---|---|
| WPME x Post x Trump share, per 10 pts | +0.044 | 0.021 | .041 | [0.002, 0.086] |
| WPME x Post (gap change at 40% share) | +0.001 | 0.039 | .98 | [-0.076, 0.078] |
| Log review count | -0.065 | 0.036 | .069 | [-0.135, 0.005] |

Fitted change in the WPME minus ME gap by county Trump share: 10% -0.132 (p = .012), 20% -0.087 (p = .020), 30% -0.043 (p = .17), 40% +0.001 (p = .98), 50% +0.045 (p = .41), 60% +0.089 (p = .23), 70% +0.133 (p = .15). Only 123 of the 1,064 restaurants are in counties above 50% Trump share.

Sensitivity to the baseline, same after period:

| Baseline | Change slope | p |
|---|---|---|
| 122 days before the election (chosen) | +0.044 | .041 |
| Four 6-week periods before the election | +0.044 | .047 |
| Full year before the election | +0.030 | .14 |
| 4 weeks before the election | +0.022 | .61 |
| Same months a year earlier (Nov 2015 to Mar 2016) | -0.004 | .92 |

Pre-election authenticity dictionary scores (Kovacs, Carroll and Lehman 2014) on this cohort: ME 0.277 (640 restaurants) and WPME 0.243 (407 restaurants). The difference is -0.034 (SE 0.008, p < .001) without fixed effects and -0.043 (SE 0.009, p < .001) with county fixed effects.

Figure: `results/election_window/figure1_change_in_gap_chosen_spec.png`.

## What else is here

**Election-window rating gap (levels).** `reproduce_election_to_post_ban_2026_12_04.py` rebuilds the three-panel pooled figure from the December 3 scan checkpoints and matches the saved estimates exactly (417 WPME, 1,132 ME, 293 counties; +0.061, +0.052 and +0.053 per 10 points). `levels_with_me_food_screen_2026_12_04.py` adds a food screen on ME and a prior-year placebo. The slope is unchanged by the ME screen (+0.057, p = .007 through six weeks after the ban) and falls to about +0.02 when the WPME dish mention can come at any time. The slope is about as large in the same months a year earlier.

**Travel ban, Trump-majority split design (Nov 18 design with later food rules).** Restaurant-level rating change with county fixed effects on counties holding both groups. Results in `results/trump_majority_split_ban/`.

| Food rule | 4 wk gap, Trump-majority (p) | 6 wk gap, Trump-majority (p) |
|---|---|---|
| WPME baba any year / ME 20-category list, no food screen | +0.269 (.038) | +0.201 (.080) |
| WPME baba any year / ME national list, hummus or baba | +0.276 (.023) | +0.299 (.002) |
| Baba any year in both groups | +0.221 (.14) | +0.259 (.024) |
| Baba any year in both groups, broadened spelling (earlier AOM sample) | +0.186 (.20) | +0.234 (.039) |
| WPME baba or other eggplant dip, any year / ME no food screen | +0.209 (.091) | +0.164 (.16) |
| Baba or other eggplant dip in both groups | +0.207 (.20) | +0.217 (.13) |
| WPME baba or other eggplant dip / ME hummus or baba | +0.270 (.028) | +0.260 (.015) |

Four weeks is Dec 26 to Jan 22 vs Jan 30 to Feb 26. Six weeks is Dec 16 to Jan 26 vs Jan 27 to Mar 9. Pre-trend tests were not rerun for these samples.

## Files

| Script | Output |
|---|---|
| `hybrid_any_year_baba_split_2026_12_04.py` | `results.csv`. Also holds the shared estimator and t distribution helpers |
| `hybrid_baba_both_groups_split_2026_12_04.py` | `results_baba_both_groups.csv` |
| `hybrid_eggplant_wpme_split_2026_12_04.py` | `results_eggplant_wpme_only.csv` |
| `hybrid_dishes_both_groups_split_2026_12_04.py` | `results_dishes_both_groups.csv` and all coefficients |
| `reproduce_election_to_post_ban_2026_12_04.py` | `full_regression_results.csv`, `endpoint_tests.csv`, `fitted_gaps_by_trump_share.csv`, `adjusted_ratings.csv`, rebuilt three-panel figure |
| `levels_with_me_food_screen_2026_12_04.py` | `levels_with_me_food_screen.csv` |
| `change_for_chosen_levels_spec_2026_12_04.py` | `change_for_chosen_spec.csv` and all coefficients |
| `figure_chosen_change_2026_12_04.py` | `figure1_change_in_gap_chosen_spec.png`, `chosen_change_fitted_by_trump_share.csv` |
| `authenticity_chosen_sample_2026_12_04.py` | `chosen_sample_authenticity_means.csv`, `chosen_sample_authenticity_tests.csv` |

## Running the scripts

The scripts were run from `analysis_clean/` in the local project workspace with Python, pandas, NumPy and matplotlib. They read local files that are not in this repository: the December 3 raw-scan checkpoints (`analysis_clean/full_roster_eggplant_ban_2026_12_03/local_archive_checkpoints`), the November 18 and 20 rating extractions, and `built/` in `archival_analysis_final_2026-11-23`. The raw Google archives were not rescanned on December 4.

Four Tunisian listings have coordinates and no stored county. Their counties are entered by hand in the scripts because the Census boundary file is kept outside the workspace. With those four, the rebuilt cohort and estimates match the December 3 outputs exactly.

The results files hold aggregates only. They contain no business names, review text or reviewer identifiers.
