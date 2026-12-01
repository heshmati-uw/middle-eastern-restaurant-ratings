# December 1 archival follow-ups

## Frozen baseline

Starting commit on main was `8432183`. Python 3.12 ran `run_all.py` on the committed frozen inputs. All 31 CSVs under outputs matched the saved pre-run copy at an absolute numeric tolerance of 1e-10, with identical dimensions, row order, labels and missing-value patterns. The driver regenerated its frozen exhibits. Several other CSVs, including the raw-text descriptives, are outside the frozen driver's scope. The authenticity counts and eleven-period chart were independently regenerated below.

The full-controls label-choice model (Table 4) used 3,895 restaurants. Trump vote share per ten percentage points had coefficient −0.00760 (SE 0.00992, p = .444). Each additional percentage point of Middle Eastern ancestry had coefficient −0.05815 (SE 0.01093, p < .001). The joint rating model had 170,379 restaurant-periods across 2,672 counties, including 1,568 ME, 1,245 WPME, and 29,789 American-first restaurants.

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

## Authenticity dictionary and citation checks

The approved [90-term dictionary](authenticity_dictionary.json) follows Table 1 of Kovács, Carroll and Lehman. For every text review with a match, average the printed scores over all matched occurrences, then divide by 50 and subtract 1. Exact words and the two multiword or hyphenated entries count. The case-insensitive English dictionary also runs over non-English reviews as written. A review without a match contributes to coverage and has a missing score. Restaurant means give each scored review equal weight. The county fixed-effects model gives each scored restaurant one observation. [Article and scoring rule](https://doi.org/10.1287/orsc.2013.0843)

Roden's Knopf 2000 page 65 is an index lead from CookShelf. The printed page and heading still require inspection. The Oxford encyclopedia contributor directory explicitly credits Khaled M. Younes with “Baba Ghanoush.” Andrew F. Smith edited the encyclopedia. The printed page of the entry remains unknown, and the edition metadata on ckbk should not be used by itself. [Recipe index](https://www.eatyourbooks.com/library/14494/the-new-book-of-middle) · [Oxford contributor directory](https://app.ckbk.com/section/food34962b09s001/directory-of-contributors) · [Entry text](https://app.ckbk.com/reference/food34962c02s001e001)
