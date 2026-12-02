# December 1 archival follow-ups

## Frozen baseline

Starting commit on main was `8432183`. Python 3.12 ran `run_all.py` on the committed frozen inputs. All 31 CSVs under outputs matched the saved pre-run copy at an absolute numeric tolerance of 1e-10, with identical dimensions, row order, labels and missing-value patterns. The driver regenerated its frozen exhibits. Several other CSVs, including the raw-text descriptives, are outside the frozen driver's scope. The authenticity counts and eleven-period chart were independently regenerated below.

The full-controls label-choice model (Table 4) used 3,895 restaurants. Trump vote share per ten percentage points had coefficient −0.00760 (SE 0.00992, p = .444). Each additional percentage point of Middle Eastern ancestry had coefficient −0.05815 (SE 0.01093, p < .001). The joint rating model had 170,379 restaurant-periods across 2,672 counties, including 1,568 ME, 1,245 WPME, and 29,789 American-first restaurants.

## Eggplant dishes

The all-years scan covered the 34,636 businesses in the original hummus-or-baba frame. It recovered all 4,313 original baba flags and found 733 additional businesses with its baba expression (5,046 total). Of those additional businesses, 263 were Mediterranean-first. Both robustness specifications retain the paper's original baba flags. They add only the new dish matches. Relative to 1,737 WPME restaurants, the four core dishes add 14 (+0.8%). The full eleven-dish list adds 45 (+2.6%), inclusive of the 14.

In a manual review of all 183 supplied snippets, every match referred to the named dish or one of its dictionary aliases. Four snippets (2.2%) gave clear counterexamples to inferring that the business served the target eggplant dish. One requested imam bayildi as a future menu option, one reported that kashk bademjan was unavailable, one used mirza ghasemi as a comparison with a different dish, and one described beet moutabal. Two additional snippets gave ambiguous evidence (a slogan and an uncertain dish name). The audit concerns mentions, and a restaurant may have other corroborating reviews. The state-based snippet sampling limits inference to the audited texts. [Audit counts by dish](results/eggplant_audit_summary.csv)

**The two main estimates are stable across both dish lists.** Table 5 reports the ME rating change relative to American restaurants after the ban, per 10 points of county Trump vote share. Table 6 reports the WPME-minus-ME change in this gradient, pooled across the election and ban. Both models weight observed restaurant-periods equally and cluster standard errors by county. Table 5 includes the log review count.

|WPME definition|Table 5 estimate (SE)|p|Restaurant-periods|Table 6 estimate (SE)|p|Stacked restaurant-periods|
|---|---:|---:|---:|---:|---:|---:|
|Original baba flag|-0.03538 (0.01385)|0.0107|170,379|+0.04289 (0.01534)|0.0054|28,322|
|Core dishes|-0.03538 (0.01384)|0.0106|170,418|+0.04355 (0.01513)|0.0042|28,390|
|Core and extended dishes|-0.03535 (0.01383)|0.0107|170,533|+0.04277 (0.01481)|0.0041|28,591|

Every original restaurant's frozen characteristics apart from the two updated flags matched across definitions, as did all original event and timeline cells. The original columns in both comparison files reproduced the committed Exhibit 3. The core definition added 39 shared-timeline cells and the extended definition added 154. Table 5 uses the national ME list and therefore excludes some cells included in the underlying timeline file.

Run `robustness/scan_eggplant_dishes.py` on the raw archives, then `robustness/run_variant.py --analysis . --variant eggplant --dishes core` and the corresponding extended command. The additional script `robustness/eggplant_paper_tables.py <variant folder> <baseline outputs copy>` verifies the original columns and computes the paper-model estimates and cell counts. [Core comparison files](../robustness/results_eggplant_core/) · [Extended comparison files](../robustness/results_eggplant_extended/)

## Independent check of the December 1 tables

Using native SciPy, `b_table4_decomposition.py` and `c_table5_columns.py` reproduced the two follow-up tables from branch `followups-table4-table5`. The maximum absolute differences were 3.89 × 10⁻¹³ and 3.41 × 10⁻¹², respectively. The joint model with the log review-count control reproduced all 15 published coefficients and standard errors to three decimals.

|Single-event model|Group relative to American restaurants|Rating change per 10 points of county Trump vote share|County-clustered SE|p|Restaurant-periods|
|---|---|---:|---:|---:|---:|
|Travel ban|ME|−0.0356|0.0138|.0099|143,957|
|Travel ban|WPME|−0.0071|0.0159|.6565|143,957|
|Election|ME|−0.0206|0.0139|.1377|142,120|
|Election|WPME|+0.0198|0.0176|.2606|142,120|

## Explicit authenticity language

`23_authentic_mentions.py` used the 52 saved state extracts and all-years text-review totals. Its 36 group-by-phrase rows match the committed `desc_authentic_mentions.csv`. The operational rule finds “authentic” or “authentically” followed within 40 characters in the same sentence by a Middle Eastern cuisine term and excludes specified negations. The extracts cover every year in the source.

|Group|Restaurants|Text reviews|Qualifying reviews|Per 1,000 text reviews|Restaurants with ≥1 qualifying review|
|---|---:|---:|---:|---:|---:|
|ME|2,163|473,661|6,440|13.60|1,456|
|WPME|1,737|456,800|2,467|5.40|850|

Eight illustrative anonymized ME excerpts, including two four-star reviews, are in the separate local file provided to Mana. These excerpts were deliberately selected for clarity and cuisine coverage.

## Figure 1A denominator and pre-election trends

`followups/denominator.py "<project root>"` reproduced the entire first-category frequency table from the master frame. **1,737 of the 4,313 businesses with a baba ghanoush mention (40.27%) had Mediterranean restaurant as their first Google category.** The denominator includes generic Restaurant listings (498), grocery stores (78 under that exact label), cafés (48 under the Cafe label) and other business types. This is a share among baba-mentioned businesses. The 3,895 restaurants used in Table 4 form a different denominator. Counts for all three positioning groups with and without the county vote-share requirement are in [the population table](results/positioning_population.csv).

`21_each_group_over_time.py` reproduced the data for the eleven-period model. [The appendix figure](results/appendix_pretrends.pdf) marks the five-period pre-election baseline, the election and the first travel ban. The model compares each group's change in its county Trump-share slope with that of American-first restaurants. It includes restaurant and county-by-period fixed effects and weights each observed restaurant-period equally. There are 285,105 observations from 1,652 ME, 1,304 WPME and 31,655 American-first restaurants. The joint pre-election tests have p = .282 (ME) and p = .058 (WPME). The WPME series shows some pre-election movement. These diagnostics support describing the event estimates as associations.

## Publication figures

Figures 1, 3, 4, 5 and A1 were regenerated with `30_publication_figures.py`. The publication labels are ME and WPME. Figure 1A preserves the first Google categories, including “Mediterranean restaurant.” The 20-row Figure 5 data file matched the saved original within 3.2 × 10⁻¹⁴, and the original CSV bytes were retained. The separately generated Figure 2 map now labels its color key “WPME share (%).” Its original vector geography and plotted counts were preserved by editing the PDF legend directly and rendering the PNG from that PDF, because the local R library lacked sf. The R source contains the same legend wording for future builds. All six PDFs were rendered and visually inspected. [Publication captions](../outputs/publication/FIGURE_CAPTIONS.md)

## Authenticity dictionary

The approved [90-term dictionary](authenticity_dictionary.json) follows Table 1 of Kovács, Carroll and Lehman. For every text review with a match, average the printed scores over all matched occurrences, then divide by 50 and subtract 1. Exact words and the two multiword or hyphenated entries count. The case-insensitive English dictionary also runs over non-English reviews as written. A review without a match contributes to coverage and has a missing score. Restaurant means give each scored review equal weight. The county fixed-effects model gives each scored restaurant one observation. [Article and scoring rule](https://doi.org/10.1287/orsc.2013.0843)

The scan covered 52 raw archives. For ME and WPME, the number of reviews and the number with text matched the saved extraction restaurant by restaurant. The following means give each scored restaurant equal weight. Coverage uses all text reviews as the denominator.

|Group|Scored restaurants|Reviews with a score / text reviews|Coverage|Restaurant mean (SE)|
|---|---:|---:|---:|---:|
|ME|2,161|154,449 / 473,661|32.6%|0.2773 (0.0017)|
|WPME|1,737|149,690 / 456,800|32.8%|0.2542 (0.0015)|
|MED|2,758|142,892 / 451,915|31.6%|0.2218 (0.0015)|

Within counties, WPME scored 0.0252 below ME (SE 0.0026, p = 9.45 × 10⁻²¹) and 0.0329 above MED (SE 0.0035, p = 1.07 × 10⁻¹⁹). MED scored 0.0582 below ME (SE 0.0028, p = 2.86 × 10⁻⁷¹). All three contrasts come from one county fixed-effects model with 6,650 restaurants and 571 county clusters. [Full descriptives](results/continuum_descriptives.csv) · [County fixed-effects contrasts](results/continuum_county_fe.csv)

**What do the keywords capture?** I examined the local contexts for 50 randomly sampled keyword occurrences across all three groups. All 50 were literal dictionary matches. Only 4/50 matched words directly expressed an authenticity judgment. One more review explicitly mentioned authenticity next to a sampled word describing taste. Treating the hit itself as an explicit authenticity judgment would give 46/50 false positives (92%) under that stricter interpretation. Three hits were Google's “Original” translation marker and one was “New” in a city name. Many others described taste, freshness or service. These results support a difference in dictionary scores across positioning groups. The directly worded judgments in Table 3 are more specific evidence of perceived culinary authenticity. This audit sampled keyword occurrences, so its percentages describe hits rather than reviews or restaurants.

Run `python followups/scan_authenticity.py "<project root>" 8` and `python followups/summarize_authenticity.py` to reproduce the continuum. The random audit uses a fixed per-file seed. Review-level records and snippets stay local.

## Citation checks

Roden's Knopf 2000 page 65 is an index lead from CookShelf. The printed page and heading still require inspection. The Oxford encyclopedia contributor directory explicitly credits Khaled M. Younes with “Baba Ghanoush.” Andrew F. Smith edited the encyclopedia. The printed page of the entry remains unknown, and the edition metadata on ckbk should not be used by itself. [Recipe index](https://www.eatyourbooks.com/library/14494/the-new-book-of-middle) · [Oxford contributor directory](https://app.ckbk.com/section/food34962b09s001/directory-of-contributors) · [Entry text](https://app.ckbk.com/reference/food34962c02s001e001)
