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

Review counts rose in all groups (about 0.34 to 0.45 log points). The rise does not differ by group across Trump share (WPME minus ME slope +0.006, p = .76). Only Other MED volume rises with Trump share (+0.034 per 10 points, p = .009). Dropping the volume control leaves the main estimate unchanged (+0.0275, p = .087). In this sample, the rating result does not appear to depend on how volume is handled, and volume shows no group-specific response. Files `results/C1_volume_outcome.csv`, `results/K8_no_volume_control.csv`.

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

## F1. What the category field records (desk check)

The UCSD dataset page describes the data as Google Maps reviews and business metadata up to September 2021 in the United States and describes `category` only as the "category of the business". It does not say when the metadata was collected or whether the first listed category is the owner's primary category. Google's help page on local listings says listing information comes from crawled web content, licensed third-party data, users and business owners who claim their listing, and Google's own interactions with the place. The field therefore cannot be documented as producer-selected from public sources alone. F2 (an earlier snapshot) and F3 (a hand audit) remain the way to validate it.

- UCSD dataset list, Google Local Reviews (2021): https://cseweb.ucsd.edu/~jmcauley/datasets.html
- Google, "How Google sources and uses information in local listings": https://support.google.com/local-listings/answer/9851099?hl=en

## Not run here

These items need the raw Google files in the shared Dropbox (local) or data we do not have yet (new).

| Item | Needs |
|---|---|
| A2 outside benchmark (American, Italian or pizza) | Local |
| B1 no dish requirement, B3 looser coverage | Local |
| C2 one-star and five-star shares, C3 full distribution | Local |
| D1 to D5 reviewer and review-content analyses | Local |
| E4 precinct Trump share | Local |
| G1 to G4 names, secondary categories, alcohol and halal, ban countries | Local |
| I1 review-level returns to authenticity | Local |
| J2 exit, J4 owner responses | Local |
| K1 calendar placebo, K2 date permutation, K3 restaurant counts | Local |
| E1 hate crimes, E3 Muslim population, K6 population change | New |
| F2 earlier snapshot, F3 hand audit, J3 label changes | New |
| H race versus religion pilot items | New |

A2 is the most useful next run, because the A1 and A3 patterns cannot be read in absolute terms without it.
