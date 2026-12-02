# updated_analysis_12-1

Checkpoint date **December 1, 2026** (America/Tijuana). This branch preserves the calculations behind the 15-slide deck *Restaurant positioning and ratings after the 2016 election*. It starts from archival commit `673ee5f`. The relevant inputs, modeling code, saved results, and recovery commands are listed below.

[`MANIFEST.sha256`](MANIFEST.sha256) records checksums of the committed Git blobs. When checkout settings change line endings, verify text files from the Git objects.

## What the deck reports

| Slides | Analysis | Files |
|---|---|---|
| 1 | Pilot label-association ratings, 101 U.S. adults, paired comparisons on a 1–7 scale | [Numbers as shown in the deck](pilot_label_associations.csv) and [aggregation script](../archival_analysis_final_2026-11-23/24_pilot_label_meanings.py). The slide and CSV transcribe the rounded means from the Nov 30 draft, Table 1 Panel A. |
| 2, 12–14 | Google Local Data provenance, group assignment, full baba ghanoush spelling and normalization rule, first observed mentions | [Encoding and spelling rule](../archival_analysis_final_2026-11-23/followups/consistent_baba/spelling_rule.json), [ME screen](../archival_analysis_final_2026-11-23/followups/symmetric_baba/scan_me.py), [first-mention scan](../archival_analysis_final_2026-11-23/followups/symmetric_baba/first_baba_mention.py), [timing counts](../archival_analysis_final_2026-11-23/followups/symmetric_baba/baba_first_mention_4_1.csv) |
| 3, 10–11 | Pre-election authenticity keyword scores, explicit phrase counts, and illustrative review excerpts | [Scoring weights](../archival_analysis_final_2026-11-23/followups/authenticity_dictionary.json), [group means](../archival_analysis_final_2026-11-23/followups/symmetric_baba/authenticity_4_1_summary.csv), [county-clustered differences](../archival_analysis_final_2026-11-23/followups/symmetric_baba/authenticity_4_1_gaps.csv), [phrase table and rates](../archival_analysis_final_2026-11-23/followups/symmetric_baba/authenticity_table_3_pre_election.csv) |
| 4 | Secondary Middle Eastern or North African category labels among Mediterranean-first WPME restaurants in 2021 | [Breakdown](../archival_analysis_final_2026-11-23/followups/symmetric_baba/wpme_secondary_categories_4_1.csv), [category frequencies](../archival_analysis_final_2026-11-23/followups/symmetric_baba/wpme_secondary_label_frequencies_4_1.csv), [qualification list](../archival_analysis_final_2026-11-23/followups/symmetric_baba/secondary_cuisine_categories.json) |
| 5–7 | Primary 4/1 regression, 4/4 robustness, fitted post-election gap by county Trump share | [Regression output](../archival_analysis_final_2026-11-23/followups/symmetric_baba/election_4_pre_regressions.csv), [paper-style table and figures](../archival_analysis_final_2026-11-23/followups/symmetric_baba/primary_election_regression.html), [fitted-gap plot code](../archival_analysis_final_2026-11-23/followups/symmetric_baba/plot_election_result.py) |
| 8 | Four-by-four event study and joint pretrend test | [Block estimates and intervals](../archival_analysis_final_2026-11-23/followups/symmetric_baba/election_trends_4pre_4post.csv), [plot code](../archival_analysis_final_2026-11-23/followups/symmetric_baba/plot_election_windows.py) |
| 9 | Planned same-menu label experiment | Proposed design, no experiment outcomes in this checkpoint. |
| 15 | Regression-adjusted rating changes by group, relative to each group’s last pre-election block | [Changes and bootstrap intervals](../archival_analysis_final_2026-11-23/followups/symmetric_baba/election_adjusted_rating_changes_4pre_4post.csv), [underlying fitted levels](../archival_analysis_final_2026-11-23/followups/symmetric_baba/election_adjusted_rating_levels_4pre_4post.csv), [coefficients](../archival_analysis_final_2026-11-23/followups/symmetric_baba/election_adjusted_rating_coefficients_4pre_4post.csv) |

## Analysis definitions and checks

- **Groups.** WPME has a Mediterranean first Google category. ME has an explicit Middle Eastern-associated first category under `ME_NATIONAL` in `common.py`. The 2021 category snapshot fixes the labels. Both groups require at least one baba ghanoush match in all available review years. The initial candidate frame contains 34,636 businesses flagged for hummus or baba ghanoush in the project’s original pass.
- **Food detection.** Keep dated review records with ratings of 1–5 and deduplicate within each source file on business ID, reviewer ID, integer UTC timestamp and stars. Lowercase. Replace dotless i and curly right apostrophes. Normalize Unicode using NFKD and remove combining marks. Match the configured `baba` plus ending expression at word boundaries. The same rule accepts fixed endings, repeated-n families, and joined, spaced, underscored, or dashed forms. The authoritative pattern is `followups/consistent_baba/spelling_rule.json`.
- **County exposure.** Intersect listing coordinates with the 2018 Census county polygons and merge on five-digit FIPS. Trump share is Donald Trump votes divided by all recorded candidate votes in the 2016 county returns. The packaged MEDSL file is version `20190722`. The exact analysis reconciliation of county codes is in `common.py`.
- **Regression.** Average eligible star ratings within each restaurant and 42-day block. Give each observed restaurant-block equal weight. Regress those means on WPME × Post, WPME × Post × county Trump vote share in 10-percentage-point units, and log review count, with restaurant and county-by-block fixed effects. The internal vote-share variable is centered at 40% so the lower-order post interaction is evaluated there. Standard errors are clustered by county. The primary windows are May 24–Nov 7 and Nov 8–Dec 19, 2016. The 4/4 check extends the post window through Apr 24, 2017. Dates reflect the UTC calendar cutoff.
- **Primary check.** `AfterZ` is 0.0702105689 stars per 10 percentage points, p = .0041630146, based on 9,737 restaurant-blocks, 48,153 reviews, 1,363 WPME and 883 ME restaurants in 383 counties. The 4/4 estimate is 0.0341444253, p = .0609582743, based on 16,074 restaurant-blocks and 92,493 reviews in the same 383 counties (1,365 WPME and 883 ME).
- **Event-study check.** Normalize the last pre-election block (Sep 27–Nov 7) to zero. Joint pretrend p = .5002438352. The first post-election estimate is 0.0465568570 stars per 10 percentage points, p = .1662170806. This first-post coefficient compares one block to the last pre-block. The 4/1 regression pools four pre-blocks.
- **Adjusted group trends.** For the group-level appendix figure, the 4/4 levels model uses WPME × block indicators, county-by-block fixed effects and log review count. Standardize both groups to the same distribution of counties and review counts in county-blocks where both positions appear. Plot each group minus its own Sep 27–Nov 7 estimate. Pointwise intervals use 2,000 complete-county bootstrap draws with seed 78652.
- **Review language.** Authenticity uses pre-election written reviews through Nov 7, 2016 in the primary 4/1 restaurant cohort. The weighted dictionary score averages the published matched keyword weights and rescales them by dividing by 50 and subtracting 1. Average matched reviews within restaurants and then weight restaurants equally. The group scores are 0.241 for WPME and 0.278 for ME. The explicit phrase rate uses the same pre-election cutoff, matches a named cuisine within 40 characters after “authentic” or “authentically,” and screens nearby negation. The equal-restaurant rates are 6.52 and 17.79 per 1,000 written reviews. Phase-specific denominator and matching notes are in the saved tables.
- **Other checks.** 514 of 1,363 WPME restaurants list an explicit Middle Eastern or North African secondary category in the 2021 metadata. In the 4/1 cohort, 415 WPME and 287 ME restaurants have a qualifying baba ghanoush mention before Nov 8. The timing table also separates first mentions during the first post-election block from later mentions.

## Where the data lives

The research Dropbox project is **Heshmati Choe Frake**, under the Foster School of Business Dropbox. Paths below are relative to that project root. The original machine stores the exact mount in `analysis_clean/config.json` under key `source_root`. On a different machine, set `ME_RESTAURANT_DATA_ROOT` to the synced Dropbox project path.

| Location | Contents |
|---|---|
| `analysis/2025-08-18-rohan/inputs/review-<State>.json.gz` | 52 raw Google Local review archives with timestamps, stars and text. Preserve the original compressed files. |
| `analysis/2025-08-18-rohan/inputs/meta-<State>.json.gz` | 52 matching metadata archives with ordered business categories and coordinates. |
| `analysis/2025-08-18-rohan/categorized output/all-states.csv` | The 34,636-business candidate frame used by the archival sample builder. This is the unfiltered master for the deck workflow. The project’s original script is `analysis/2025-08-18-rohan/review_analysis_toshare.py`. |
| `analysis/2025-08-18-rohan/lat to fips/cb_2018_us_county_500k.zip` | Census 2018 county polygons used for the point-in-polygon geography. |
| `data/Google Reviews/Meta_data_combined.csv` | Project metadata extract consumed by the broader archival sample builder, including its American-first benchmark frame. |
| `analysis/final_2026_11_23/built/reviewer_star_counts.csv` | Prior local reviewer-history cache used by the optional relative-reviewer result. The slide models use star means. |
| `analysis/final_2026_11_23/built/pilot_export.csv` | Verified location of the private Qualtrics export for the pilot survey. Contains respondent identifiers. Pass this path to the pilot aggregation script. |

The checkout contains the archival 2016 election returns under `archival_analysis_final_2026-11-23/inputs/medsl-countypres-2000-2016.csv` and the older frozen sample and rating cells under `archival_analysis_final_2026-11-23/frozen/`. The workstation’s OneDrive research workspace has the matching local checkout under `archival_followups_repo/archival_analysis_final_2026-11-23`. Keep that checkout’s `built/` directory with the source data when moving computers.

| Local cache under `archival_analysis_final_2026-11-23/built/` | Used for or built by |
|---|---|
| `sample_restaurants.csv`, `county_fips.csv`, `reviews_exact/*.csv.gz` | Google categories and geocoding, then 52 exact-timestamp review extracts. Steps `01_build_sample.py`, `02_geocode_counties.R`, and `03_extract_reviews.py`. |
| `eggplant_mentions.csv` | Restaurant hit counts from `robustness/scan_eggplant_dishes.py`. Its audit excerpt file stays in the same local directory. |
| `broader_baba/events.csv.gz`, `timeline.csv.gz` | Baseline event and timeline caches from `followups/broader_baba/compare.py main`. |
| `consistent_baba/classification.csv`, `windows/*.csv.gz`, `events.csv.gz`, `timeline.csv.gz` | Broadened Mediterranean spelling scan, then exact outcome cells for additional WPME. Rebuild with the consistent scan and its `rerun.py main` mode. |
| `symmetric_baba/me_baba.csv` | ME restaurants under the symmetric baba ghanoush screen, generated by the ME scan. |
| `continuum_scored/*.csv.gz` | 52 scored authenticity review files from the weighted dictionary scan. |
| `authentic_reviews/*.csv.gz`, `symmetric_baba/authenticity_additions/*.csv.gz` | Original and added-WPME local text scans for the explicit phrase table. |
| `symmetric_baba/coauthor_quote_candidates.csv` | Local review-excerpt audit for the two quotes in the deck. Keep this with the analysis workspace. |
| `pilot_export.csv` | Optional local working copy. The pilot script accepts the Dropbox export path directly. The slide uses rounded means from Table 1 Panel A of the Nov 30 draft. |

Data providers include [Google Local Data (2021)](https://mcauleylab.ucsd.edu/public_datasets/gdrive/googlelocal/), [2018 Census county shapefiles](https://www.census.gov/geographies/mapping-files/2018/geo/carto-boundary-file.html), [MIT Election Data and Science Lab county returns](https://doi.org/10.7910/DVN/VOQCHQ), and the [Kovács, Carroll and Lehman authenticity dictionary](https://doi.org/10.1287/orsc.2013.0843). The public checkpoint adds code and aggregate outputs. Raw archives, private survey responses, and the review text and reviewer-ID caches stay in project storage.

## Reproduce the deck analyses

The December runs used Python 3.12.14, pandas 3.0.1, NumPy 2.3.5 and SciPy 1.18.1. Figure scripts also use Matplotlib. The county reassignment in the archival rebuild uses R and `sf`. Set the data root first and run from `archival_analysis_final_2026-11-23` in the checkout. With the matching local caches restored, run:

```powershell
$env:ME_RESTAURANT_DATA_ROOT = 'path to the Heshmati Choe Frake Dropbox project root'
python followups/symmetric_baba/fit_election_extended_post.py --baseline-blocks 4
python followups/symmetric_baba/plot_election_result.py --pre-blocks 4
python followups/symmetric_baba/plot_election_windows.py --six-week-blocks 4
python followups/symmetric_baba/render_election_regression_table.py
python followups/symmetric_baba/fit_election_adjusted_rating_levels.py
python followups/symmetric_baba/first_baba_mention.py
python followups/symmetric_baba/describe_secondary_category.py
python followups/symmetric_baba/compare_authenticity.py
python followups/symmetric_baba/recreate_authenticity_table.py
```

For a cache rebuild, use the following order on a working copy. The scans can take time and write substantial temporary storage under `built/`.

```powershell
$root = $env:ME_RESTAURANT_DATA_ROOT
python 01_build_sample.py "$root"
Rscript 02_geocode_counties.R "$root" .
python 03_extract_reviews.py "$root" 12
python robustness/scan_eggplant_dishes.py "$root" . 12
python followups/broader_baba/compare.py main
python followups/consistent_baba/scan.py
python followups/consistent_baba/rerun.py main
python followups/symmetric_baba/scan_me.py
python followups/scan_authenticity.py "$root" 12
python 22_scan_authentic_reviews.py "$root" 12
python followups/symmetric_baba/scan_authenticity_additions.py
```

The commands use the committed archival `frozen/` baseline. For rebuilding that baseline itself, see [the archival guide](../archival_analysis_final_2026-11-23/README.md) and [methods](../archival_analysis_final_2026-11-23/METHODS.md). The separate reviewer-leniency mode of the historical table code needs reviewer-history caches and is outside the slide regressions. To reproduce the pilot from participant-level data, run `python 24_pilot_label_meanings.py "path to authorized Qualtrics export"` with the verified Dropbox path above.

## Interpretation recorded at the checkpoint

The field estimates describe associations between rating changes, positioning and county vote share. The first observed baba ghanoush mention occurs after the primary outcome window for about two-thirds of both groups, and the categories are measured from the 2021 snapshot. The pilot measures what respondents associate with the labels. The planned same-menu experiment tests how a randomized label affects perceived authenticity and evaluations.
