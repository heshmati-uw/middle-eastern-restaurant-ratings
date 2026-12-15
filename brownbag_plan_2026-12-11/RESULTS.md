# Results of the first round (December 11, 2026)

All estimates use the December 8 sample and windows (two 122-day periods around November 8, 2016, five-dish screen, 662 ME, 1,079 WPME and 1,237 Other MED restaurants with a county Trump share). The outcome is the change in a restaurant's mean stars from the pre to the post window unless stated otherwise. "Per 10 points" refers to county 2016 Trump share. Estimates are associations. P-values are unadjusted unless marked Holm.

## 0. Reproduction

The Python code reproduces the December 8 estimate exactly (WPME x Trump share +0.0277 per 10 points, SE 0.0161, p = .086, 336 counties). File `results/00_reproduce_dec08.csv`.

## A1 and B2. Where the relative change comes from

| Group | Slope per 10 points | SE | p | Holm p |
|---|---|---|---|---|
| ME | -0.005 | 0.012 | .68 | .68 |
| WPME | +0.023 | 0.011 | .044 | .13 |
| Other MED | +0.014 | 0.010 | .17 | .34 |

The WPME minus ME slope difference is +0.028 (p = .085), the same as December 8. Other MED sits between the two and does not differ clearly from either (MED minus ME +0.019, p = .20, WPME minus MED +0.009, p = .55).

Fitted changes at equal review volume show the pattern by place. At 20 percent Trump share, ME rises 0.043 stars (p = .025) and WPME changes by -0.016 (p = .50), so WPME minus ME is -0.058 (p = .035). At 50 and 65 percent, WPME and Other MED rise about 0.05 to 0.09 stars and ME changes little, but the WPME minus ME gap is imprecise (p = .52 and .27) because few ME restaurants sit in high-Trump counties.

Reading. In this sample the interaction reflects ME doing relatively better than WPME in low-Trump counties and the two Mediterranean-first groups improving with Trump share, while ME is flat across places. Other MED moves with WPME, which fits a Mediterranean-label pattern more than a WPME-specific one. Without the outside benchmark (A2) these patterns cannot be read as an ME gain or a WPME loss in absolute terms, because all three groups share any market-wide trend. This also differs from the November 23 benchmark analysis, where ME fell with Trump share against American restaurants under different windows and definitions.

File `results/A1_B2_group_slopes.csv`, sample counts in `results/A1_sample_by_group.csv`.

## A3. Trump-share quartiles

Cut points are 22.4, 36.6 and 44.4 percent (restaurant-weighted, three groups). Raw mean changes:

| Quartile | ME | WPME | Other MED | WPME - ME (p) |
|---|---|---|---|---|
| Q1 (4 to 22%) | +0.022 | -0.053 | -0.019 | -0.075 (.051) |
| Q2 (22 to 37%) | +0.041 | +0.029 | +0.024 | -0.013 (.76) |
| Q3 (37 to 44%) | +0.012 | +0.016 | +0.082 | +0.004 (.95) |
| Q4 (44 to 85%) | +0.019 | +0.032 | +0.018 | +0.013 (.82) |

The linear interaction is carried mostly by the lowest quartile, where WPME declined (-0.053, p = .083) and ME did not. Quartiles two to four show small and imprecise differences. Results with the volume control are in the same file and look the same. File `results/A3_quartiles.csv`.

## A4. Fixed effects

| Model | WPME x Trump share | SE | p |
|---|---|---|---|
| December 8 (no FE) | +0.028 | 0.016 | .086 |
| State FE | +0.027 | 0.016 | .10 |
| County FE (147 counties with both groups) | +0.023 | 0.021 | .28 |

The point estimate is stable, and precision falls with county fixed effects as expected. File `results/A4_fixed_effects.csv`.

## C1 and K8. Review volume

Review counts rose in all groups (fitted changes of about 0.30 to 0.45 log points). The rise does not differ by group across Trump share (WPME minus ME slope +0.006, p = .76). Only Other MED volume rises with Trump share (+0.034 per 10 points, p = .009). Dropping the volume control leaves the main estimate unchanged (+0.0275, p = .087). In this sample, the rating result does not appear to depend on how volume is handled, and volume shows no group-specific response. Files `results/C1_volume_outcome.csv`, `results/K8_no_volume_control.csv`.

## E2, E5 and E6. Other county traits

| Model | WPME x Trump share (p) | WPME x other trait (p) |
|---|---|---|
| ME ancestry share alone | | -0.034 per point (.014) |
| Trump share plus ME ancestry | +0.023 (.15) | -0.025 per point (.048) |
| Trump share plus 2012 to 2016 swing | +0.028 (.070) | -0.013 (.78) |
| Trump share plus college, foreign-born, log density | +0.019 (.44) | none below p = .37 |

After Holm adjustment across the eight interactions in the three models with Trump share, none is below .38. ME ancestry share is the strongest competing moderator, and the Trump share interaction weakens when it is included. The swing toward Trump adds nothing. Trump share correlates -0.49 to -0.63 with college share, foreign-born share and density in this sample, so the data cannot separate these county traits from Trump share. Files `results/E2_E5_E6_moderators.csv`, `results/E_moderator_descriptives.csv`.

## K4. Pre-period rating

The pre-period gap between WPME and ME does not vary with Trump share (-0.013, p = .36), so the post-period pattern is not a continuation of a baseline difference across places. Adding the pre-period mean and its interaction with WPME gives WPME x Trump share +0.021 (p = .12). Ratings revert strongly toward the mean (-0.67), more so for WPME (-0.12, p = .025). Controlling for the baseline in a change model builds in regression to the mean, so this version is a check on sensitivity and not a preferred estimate. File `results/K4_pre_period_rating.csv`.

## I2. Authenticity score

The change in the restaurant-level authenticity score does not vary with Trump share for any group (all slopes p > .52, WPME minus ME -0.006, p = .54). File `results/I2_authenticity_by_trump.csv`.

## J1. Entry by label

Using the November 23 definitions (ME national label versus WPME) and first review date as the entry date, 47 percent of the 1,081 entrants between July 2015 and June 2018 are WPME. The WPME share does not change after the election (-0.002, p = .94), and the post-election change does not vary with Trump share (-0.013, p = .49). WPME is more common among entrants in higher-Trump counties throughout (+0.041 per 10 points, p = .020). Labels come from the 2021 snapshot, so restaurants that closed before 2021 are missing and a later relabel would look like an entry-time choice. Files `results/J1_entry_model.csv`, `results/J1_entry_by_quarter.csv`.

## A2 and A5. American restaurants as an outside benchmark (added December 11)

American-first restaurants from the November 23 sample are built with the December 8 windows, coverage rule and de-duplication (`code/build_american_pairs.py`, run on the November 23 review extract, which stays outside the repo). 18,696 American restaurants in 2,050 counties meet the rule and have a Trump share. They enter the A1 model as a fourth group (`code/a2_benchmark.py`). The table uses all counties. Keeping only the 441 counties of the December 8 sample changes the estimates by less than .005.

| Term | Estimate | SE | p |
|---|---|---|---|
| American fitted change at 35% Trump | +0.061 | .006 | < .001 |
| American slope per 10 pts | +0.006 | .003 | .016 |
| ME slope minus American slope | -0.011 | .013 | .39 |
| WPME slope minus American slope | +0.017 | .012 | .15 |
| MED slope minus American slope | +0.008 | .010 | .45 |
| ME minus American at 20% Trump | -0.007 | .019 | .72 |
| WPME minus American at 20% Trump | -0.065 | .023 | .005 |
| MED minus American at 20% Trump | -0.032 | .023 | .17 |
| ME minus American at 65% Trump | -0.057 | .051 | .26 |
| WPME minus American at 65% Trump | +0.010 | .038 | .80 |

Reading. American ratings rose by about .05 stars across the two windows and rose slightly more in higher-Trump counties. Against this benchmark ME tracks American restaurants in low-Trump counties and falls below them as Trump share rises, though no single ME contrast is distinguishable from zero. WPME sits below American restaurants in low-Trump counties (-0.065, p = .005) and reaches them by about 50 percent Trump. The within-family WPME-ME gap at low Trump share is therefore associated with WPME doing worse than the benchmark there, not with ME doing better. None of the three slopes differs from the American slope at conventional levels, so the A2 evidence for a Trump-share gradient specific to Middle Eastern restaurants is weak in this sample.

A5. In counties above 50 percent Trump, American restaurants gained +0.092 (p < .001). ME (+0.017), WPME (+0.034) and MED (+0.031) gained less, by -0.075 (p = .26), -0.058 (p = .20) and -0.061 (p = .09). All three Mediterranean-family groups lag the benchmark by similar amounts there, which fits a pattern shared across the family more than one specific to the explicit ME label.

Caveats. The American group comes from the November 23 sample, whose filters differ from the December 8 ME sample (no dish requirement applies, and the November 23 de-duplication used reviewer IDs, which the extract does not carry, so ratings are de-duplicated on restaurant, time and stars as in December 8). Italian and pizza restaurants are not in the November 23 sample and were not run. Files `results/A2_american_benchmark.csv`, `results/A2_sample_by_group.csv`, `results/A5_red_counties_vs_american.csv`, and the restaurant-level input without IDs `results/A2_american_pairs.csv`.

## Raw-file items (added December 11)

The December 8 sample was rebuilt from the raw Google files in a scratch copy of `../updated_analysis_2026-12-08`, following its README. The restaurant census (622,667), the 7,854 eligible listings, the group counts (662 ME, 1,079 WPME, 1,238 Other MED) and all four model input files match the archived versions exactly. `code/raw/build_private_tables.py` then writes private restaurant and review tables outside the repo, and `code/raw/raw_runs.py` runs the items below from them and first checks that it reproduces the December 8 estimate (+0.0277, p = .086). Outputs are in `results/raw/` and hold no business IDs, names, reviewer IDs or review text. Unless noted, each row reports the WPME x Trump10 term of the December 8 model.

| Item | Specification | Estimate | p | N |
|---|---|---|---|---|
| B1 | All eligible listings, Mediterranean-first versus ME-first, no dish rule | +0.026 | .019 | 3,449 |
| B1 | Same, among listings with no dish mention | +0.023 | .21 | 1,708 |
| B3 | At least one rating before and after | +0.030 | .054 | 2,137 |
| B3 | Full-rule sample weighted by 1/P(meeting the rule) | +0.046 | .058 | 1,741 |
| C2 | Change in share of one-star ratings | -0.005 | .12 | 1,741 |
| C2 | Change in share of five-star ratings | +0.010 | .22 | 1,741 |
| C2 | Change in within-restaurant SD | -0.006 | .69 | 1,741 |
| G1 | WPME with a Middle Eastern name (78), extra slope relative to other WPME | -0.059 | .13 | 1,741 |
| G2 | WPME with a Middle Eastern secondary category (460), extra slope | -0.006 | .80 | 1,741 |
| G3 | Alcohol flag x WPME x Trump10 | -0.058 | .11 | 1,741 |
| G3 | Halal flag x WPME x Trump10 | +0.002 | .95 | 1,741 |
| G4 | Within ME, travel-ban label (123) x Trump10 | +0.010 | .77 | 662 |
| J4 | Change in share of reviews with an owner reply | +0.008 | .005 | 1,741 |
| K1 | Placebo windows around November 8, 2015 | -0.053 | .25 | 694 |
| K1 | Placebo windows around November 8, 2017 | +0.012 | .35 | 2,221 |
| K3 | With WPME x log population and WPME x log count of ME and Mediterranean listings | +0.009 | .66 | 1,741 |

Reading. The sign and size of the main interaction hold without the dish rule (B1) and under a looser coverage rule (B3), and weighting for selection into the full rule makes it larger but less precise. The dish moderator in B1 does not distinguish the two subsamples (Dish x MedFirst x Trump10 +0.004, p = .88), so the dish rule mainly removes listings rather than changing the estimate. Nothing in the rating distribution (C2, and each star share in `C2_C3_distribution.csv`) shows the two-tailed movement that polarization would predict. Among the positioning signals (G1 to G4), no moderator is distinguishable from zero. The WPME restaurants with Middle Eastern names and those listing alcohol lean toward the ME pattern, but these cells are small. Adding market size and the county count of competing listings (K3) cuts the interaction to a third of its size. In this sample, Trump share is correlated with smaller markets with fewer Mediterranean-family competitors, so K3 and the E5 county controls point in the same direction.

The placebo dates give a mixed picture. In 2015 the sample is small and the estimate is noisy. In 2017 and 2018 it is close to zero. Across 86 placebo dates every two weeks from 2014 to 2019 whose windows do not overlap the event windows (K2), 20 percent of estimates are at least as large in absolute value as +0.0277. Among the 55 dates with at least 1,000 restaurants, mostly from 2017 on, 2 percent are. Because samples grow over time, the second comparison uses placebos with more precision than the actual estimate, and the first uses placebos with less, so neither is a clean permutation test.

Review-level items. I1, the return to authenticity language within restaurants, is positive in all three groups (about +0.23 to +0.26 stars per unit of the score) and does not change after the election or with Trump share in any group. D3 shows that reviews naming a distinctive dish are about 1 to 6 percent of reviews in each cell, with mean ratings within a few tenths of a star of other reviews in the same cell. D4 finds identity or political terms in about 0.2 percent of text reviews in every group and period, too few for the planned coding to support group-by-period comparisons. D5 (the share of one-star reviews with no text) ranges from 12 to 29 percent across cells with no consistent pattern. The largest change, at WPME restaurants in counties where Trump won (18 to 29 percent), rests on 74 and 94 one-star reviews. J2 finds no difference in exit by group or Trump share, whether exit is measured as no review in the year before March 2020 or as a permanently closed listing in 2021. J4 finds a small rise in owner replies at WPME restaurants in higher-Trump counties, but reply dates are not recorded, so replies may have been written years later.

Caveats. Names, categories, offerings and the closed flag come from the 2021 snapshot. The G1 name dictionary has not been hand-checked. The halal flag combines the Offerings field and a halal category and covers about two thirds of the sample. Files are in `results/raw/`, with counts in `B1_counts.csv`, `B3_counts.csv` and `G_counts.csv`.

## D1, D2 and D5. Reviewer histories (added December 11)

A second pass through the raw review archives kept every review, at any business and in any year, by the 83,267 reviewers who rated a sample restaurant in the two windows (5.58 million reviews after removing duplicates). `code/raw/business_counties.py` places 4.94 million Google listings in counties from the 2021 metadata coordinates, and `code/raw/reviewer_runs.py` runs the items below. A reviewer's home county is the most common county among their other located reviews, excluding the focal restaurant, when there are at least three such reviews and the most common county is not tied. This identifies a home county for 51,644 of the 62,164 window reviews at ME and WPME restaurants (83 percent). About 61 percent of those reviews come from local reviewers, a share that is similar across groups and periods and a little lower in counties where Trump won (`D2_descriptives.csv`).

Review-level models use restaurant-by-period fixed effects and county-clustered errors, so they compare reviewers of the same restaurant in the same window. The key term is the reviewer trait x Post x WPME x Trump10 interaction, which asks whether the December 8 pattern differs between kinds of reviewers. The restaurant-level rows rerun the December 8 model on the ratings of one kind of reviewer at a time, requiring at least one such rating in each window.

| Item | Specification | Estimate | p | N |
|---|---|---|---|---|
| D1 | Local reviewer x Post x WPME x Trump10 | -0.029 | .36 | 51,644 reviews |
| D1 | December 8 model, local reviewers only | +0.005 | .82 | 1,650 |
| D1 | December 8 model, nonlocal reviewers only | +0.008 | .78 | 1,490 |
| D1 | December 8 model, reviewers with a known home county | +0.009 | .61 | 1,727 |
| D1 | December 8 model, reviewers with no known home county | +0.139 | .003 | 1,336 |
| D1 | No known home county x Post x WPME x Trump10 | +0.076 | .042 | 62,164 reviews |
| D2 | Pre-period share of reviews at candidate ME or Mediterranean listings x Post x WPME x Trump10 | -0.051 | .79 | 29,002 reviews |
| D2 | Pre-period number of restaurant categories reviewed x Post x WPME x Trump10 | +0.0067 | .012 | 29,002 reviews |
| D2 | First-time reviewer x Post x WPME x Trump10 | +0.015 | .62 | 62,164 reviews |
| D2 | Change in the share of first-time reviewers, December 8 model | +0.006 | .51 | 1,741 |

Reading. Local and nonlocal reviewers show the same pattern, and in both the December 8 interaction is close to zero. The relative change for WPME restaurants in higher-Trump counties is concentrated among reviewers whose home county cannot be identified. These are low-activity accounts (median two reviews in the whole archive, about a third with only the focal review), and they give one-star ratings about three times as often as reviewers with a known home (9 to 10 percent versus 3 percent, `D1_unknown_home_profile.csv`). In the review-level model this shows up as a lower pre-election rating from these accounts at WPME restaurants in higher-Trump counties (-0.065, p = .035) that disappears after the election (+0.076, p = .042). Among reviewers with a pre-period history, those who had reviewed a broader range of restaurant categories show a larger relative gain (one SD, about six categories, corresponds to about +0.04 per ten points of Trump share), while a prior taste for ME and Mediterranean food does not moderate the pattern. First-time reviewers rose from about 47 to 58 percent of window reviews in every group, with no difference by group or Trump share. Across the five reviewer-trait terms above, none survives a Holm adjustment (smallest adjusted p = .058).

D5 distance part. Among one-star reviews whose author has a known home county, 43 to 61 percent come from nonlocal reviewers in each group, period and county type, with no consistent change after the election (`D5_one_star_distance.csv`). Cells in counties where Trump won hold 56 to 94 one-star reviews, of which about half to two thirds have a known home county, so these shares are imprecise.

Caveats. Locations come from the 2021 metadata, so a reviewer's home county reflects where they reviewed over all years, not where they lived in 2016. Reviews at businesses missing from the metadata (about 0.3 percent) are left out of the home county count. The low-activity finding rests on a small share of reviews (17 percent) and a p-value near .04 in a set of exploratory tests, so it describes where the association sits in this sample rather than a mechanism. Files are in `results/raw/` (`D1_*`, `D2_*`, `D5_one_star_distance.csv`).

## F1. What the category field records (desk check)

The UCSD dataset page describes the data as Google Maps reviews and business metadata up to September 2021 in the United States and describes `category` only as the "category of the business". It does not say when the metadata was collected or whether the first listed category is the owner's primary category. Google's help page on local listings says listing information comes from crawled web content, licensed third-party data, users and business owners who claim their listing, and Google's own interactions with the place. The field therefore cannot be documented as producer-selected from public sources alone. F2 (an earlier snapshot) and F3 (a hand audit) remain the way to validate it.

- UCSD dataset list, Google Local Reviews (2021): https://cseweb.ucsd.edu/~jmcauley/datasets.html
- Google, "How Google sources and uses information in local listings": https://support.google.com/local-listings/answer/9851099?hl=en

## Not run here

These items need the raw Google files in the shared Dropbox (local) or data we do not have yet (new).

| Item | Needs |
|---|---|
| A2 Italian or pizza benchmark (American is done above) | Local |
| C3 ordered logit (C2 run for each star level instead) | Optional |
| D4 hand coding of hostile and supportive language | Coding protocol |
| E4 precinct Trump share (the Dropbox precinct files hold vote counts but no precinct boundaries) | New, precinct boundaries |
| G1 hand check of the name dictionary | Hand check |
| E1 hate crimes, E3 Muslim population, K6 population change | New |
| F2 earlier snapshot, F3 hand audit, J3 label changes | New |
| H race versus religion pilot items | New |

