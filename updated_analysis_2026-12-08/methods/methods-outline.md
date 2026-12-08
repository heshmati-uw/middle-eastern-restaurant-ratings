# Organization Science methods outline

**Hiding Their True Colors · December 7, 2026 methods, with December 8 figure update**

The archival study asks whether restaurants offering a shared culinary marker receive different evaluations under explicit Middle Eastern positioning and broader Mediterranean positioning, and whether the ratings gap changes more in counties with higher 2016 Trump vote share. The label-perception pilot establishes what the categories signal to potential diners. The planned experiment tests the effect of randomly assigning the label to the same restaurant.

## 1. Label-perception pilot — Figure 1

- In November 2026, we recruited 101 U.S. adults through Prolific. Respondents rated both the Middle Eastern and Mediterranean restaurant labels on three seven-point owner-association items, from 1 (not at all) to 7 (very strongly). Report paired mean contrasts with two-sided paired tests.
- Figure 1A connects the two category means for each item. Middle Eastern ancestry averaged 5.66 versus 3.41 for ME and Mediterranean, respectively. Perceived White ownership averaged 2.25 versus 3.61, and European ancestry averaged 2.53 versus 4.31. All three paired comparisons had *p* < .001.
- For Figure 1B, respondents assigned 12 national cuisines to Middle Eastern, Mediterranean, both, neither, or not sure. Plot the within-cuisine percentage in each category, combining neither and not sure in the display. Report this pilot as evidence about audience inferences and category overlap. Restaurant owners' self-identification and reasons for choosing a label remain unobserved.

## 2. Archival setting, data, and sample

- **Setting.** The November 8, 2016 presidential election and January 27, 2017 initial travel ban mark two moments in a longer period of heightened political salience. The main comparison uses July 9–November 7, 2016 and November 8, 2016–March 9, 2017, two 122-day windows. The second window includes the election-to-ban interval and the first six weeks beginning on the ban date. The event studies examine timing around each date separately.
- **Sources and linkage.** Join U.S. Google Local metadata and 52 raw review archives by Google business ID. Use the first listed category in the metadata snapshot to measure positioning, dated stars and review text for outcomes and food evidence, and a county FIPS crosswalk to link each restaurant to 2016 county presidential returns from the MIT Election Data and Science Lab. The Google metadata is a later snapshot, so the timing of a restaurant's category choice is unobserved.
- **Unit.** Each business ID is a restaurant. Begin with the restaurant-only metadata census, including restaurant-equivalent categories and excluding standalone groceries, bakeries, cafes, and other food retail. Retain eligible primary cuisine labels, apply the dish screen, and require a link to usable county returns. Require at least one valid rating in each of three coverage intervals: October 11–November 7, November 8–January 26, and January 27–March 9. Use all valid ratings in the two outcome windows for the eligible restaurants, including July 9–October 10.
- **Review records.** Require a positive numeric UTC timestamp and a star rating from 1 to 5. The ratings extraction keeps distinct business ID–timestamp–star combinations. Text is required for the dish screen and authenticity measure. The ratings outcome also uses ratings without written text.

### Sample funnel

| Step | ME primary label | Mediterranean primary label | Total |
|---|---:|---:|---:|
| Raw Google listing records | — | — | 4,989,684 records |
| Unique restaurant business IDs after restaurant-only gate | — | — | 622,667 |
| In eligible first-category roster | 2,412 | 5,442 | 7,854 |
| At least one of five qualifying dishes in any review year | 1,113 | 2,043 | 3,156 |
| Linked to a county with usable 2016 presidential returns | 1,109 | 2,042 | 3,151 |
| Ratings in all three coverage intervals | **662** | **1,079** | **1,741** |
| Ratings in the two outcome windows | 24,915 | 37,249 | **62,164** |

The final rating cohort spans 336 counties or county equivalents, including 147 with both positioning groups represented. The 662 ME restaurants comprise 292 Middle Eastern, 198 Lebanese, 104 Persian, 20 Moroccan, 14 Afghani, 11 Syrian, 11 Egyptian, 8 Yemenite, and 4 Armenian primary listings. Four eligible Tunisian listings dropped out at the dish screen. The other eligible national labels absent from the final sample had no primary listings in the roster. The screen excludes Turkish and Israeli primary categories.

## 3. Variable construction

### Positioning and shared cuisine screen

- **WPME** equals 1 if the restaurant lists Mediterranean first and has at least one qualifying dish mention in any review year. **ME** is the reference group and meets the identical dish rule with an eligible explicit Middle Eastern, North African, or national primary category. The label measures observable market positioning. Owner identity, deliberate label choice, and full menu equivalence remain unobserved.
- The five qualifying dishes are **baba ghanoush, kashk-e bademjan, mutabbal, mirza ghasemi, and borani bademjan**. Hummus, zaalouk, and generic eggplant-dip wording are outside the final screen. Normalize review text through casefolding, mapping dotless i, Unicode NFKD, removing combining marks, replacing punctuation and underscores with spaces, and collapsing whitespace. Apply named-dish regular expressions to normalized text, including supported transliterations, spacing variants, and Arabic or Persian-script variants. Screen out specified non-eggplant mutabbal variants using the preceding text. Store the earliest qualifying match for each restaurant and dish so the date-restricted analysis can reuse the same evidence.
- **Other MED**, shown in the authenticity figure, comprises Mediterranean-first restaurants with written review evidence before the ban and no detected mention of the five qualifying dishes in any review year. The same rating-activity criteria apply. Absence of a text match is evidence about the review archive.
- Illustrative review excerpts can document the overlap between diner descriptions and listing labels. The paired Emeryville and Vancouver examples make this concrete. Present the selected quotations as illustrations.

### Outcomes, moderator, and control

| Variable | Construction |
|---|---|
| Pre- and post-election ratings | For each restaurant, average valid Google stars (1–5) separately in each 122-day window. |
| Change in rating | Post-election restaurant mean minus pre-election restaurant mean, in stars. |
| Review volume and its change | Count valid ratings in each window. The regression control is ln(post count) − ln(pre count). Coverage requirements ensure positive counts. |
| County Trump vote share | Trump votes divided by all presidential votes recorded in that county in 2016. Model in 10-percentage-point units. Centering at 40% makes the WPME main term the fitted gap change at 40% and leaves the interaction unchanged. |
| Review-text authenticity | Use the Kovács–Carroll–Lehman weighted dictionary implemented in the study code. For a review with at least one dictionary hit, average the weights of all matched terms, including repeats, divide by 50, and subtract 1. Average scored reviews within restaurant and period. A restaurant must contribute a scored review in both periods. |

The refreshed authenticity analysis shares the five-dish, any-review-year screen and coverage rules with the ratings analysis. It includes **548 ME, 891 WPME, and 881 Other MED** restaurants with scores in both periods. Authenticity refers to how review text characterizes the restaurant. The score conditions on dictionary hits, so the rate of dictionary coverage is a separate descriptive quantity.

## 4. Models and figure construction

### Main ratings regression — Figure 2B

Estimate restaurant-level OLS with one observation and equal weight per restaurant:

```text
Change in stars = α + β₁ WPME + β₂ Trump share (per 10 pp, centered at 40%)
                  + β₃ (WPME × Trump share) + β₄ Change in log review count + ε
```

Use county-clustered standard errors with the finite-sample correction, 336 clusters, and two-sided *t* tests. The primary model includes no county fixed effects. The restaurant first difference removes stable additive restaurant-level differences. The interaction estimates how the change in the WPME–ME gap varies with county Trump vote share.

| Term | Estimate | County-clustered SE | 95% CI | *p* |
|---|---:|---:|---:|---:|
| WPME at 40% Trump vote share | −0.0031 | 0.0268 | [−0.0559, 0.0497] | .909 |
| Trump vote share per 10 points, ME | −0.0052 | 0.0125 | [−0.0298, 0.0193] | .676 |
| WPME × Trump vote share per 10 points | **0.0277** | 0.0161 | [−0.0039, 0.0593] | .086 |
| Change in log review count | −0.0244 | 0.0283 | [−0.0799, 0.0312] | .389 |
| Constant | 0.0300 | 0.0247 | [−0.0186, 0.0786] | .226 |

#### Why each term is included

- **WPME at 40% Trump vote share** allows the two groups to have different rating changes at the reference vote share. With equal changes in review volume, the fitted WPME change is 0.0031 stars smaller than the ME change at 40%.
- **Trump vote share per 10 points, ME** gives the ME reference group its own vote-share slope. For ME restaurants, a 10-percentage-point higher county Trump vote share is associated with a 0.0052-star smaller pre/post rating change.
- **WPME × Trump vote share** lets the slope differ between groups. This is the main test. For each 10-point higher Trump vote share, the fitted WPME–ME difference in rating changes shifts 0.0277 stars in WPME’s favor.
- **Change in log review count** adjusts for proportional changes in review volume. It lets us compare rating changes for restaurants with the same proportional change in the number of ratings.
- **Constant** anchors the fitted values. It is the estimated +0.030-star pre/post change for an ME restaurant in a 40% Trump-share county whose review count stayed the same.

Centering at 40% gives the constant and WPME term an interpretable reference point. Changing that reference leaves the interaction estimate unchanged. Combining the WPME term and the interaction gives a fitted gap in rating changes of −0.003 stars at 40% and +0.025 stars at 50%.

Plot the model contrast `β₁ + β₃ × (county vote share in % − 40)/10` across the displayed 5%–75% range, holding the change in log review count equal. Compute the pointwise 95% band from the joint covariance of the two coefficients. The horizontal zero line indicates no fitted change in the between-group gap. The estimate is a conditional association, and its interval includes zero.

### Observed authenticity comparisons — Figure 2A

Plot the six observed restaurant means, one per group and period, with equal restaurant weights and 95% restaurant-level intervals. Compare ME with WPME and WPME with Other MED within each period using differences in means with restaurant-level robust inference. Below each group, show the mean paired restaurant change and its two-sided *p* value.

| Contrast | Before election | After election |
|---|---:|---:|
| ME minus WPME | 0.0287 (*p* = .006) | 0.0454 (*p* < .001) |
| WPME minus Other MED | 0.0326 (*p* < .001) | 0.0311 (*p* < .001) |

The paired-change tests are *p* = .150 for ME, .908 for WPME, and .947 for Other MED. The ordering in both periods is ME, WPME, then Other MED.

### Observed weekly ratings and event studies — Figure 3

- **Observed weekly lines.** Start with the same 1,741 restaurants. Within each of three date segments divided by the election and travel ban, aggregate ratings into seven-day bins so bins respect both event dates. Plot each bin at its midpoint. Average ratings first within restaurant and bin, then across restaurants with a rating in that bin. Plot ME and WPME separately and mark both events. The contributing restaurants can vary by week.

#### Adjusted event-study panels

Use restaurant means in event-aligned 14-day blocks, with shorter edge blocks where needed. The election panel covers July 9–January 26 and uses October 25–November 7 as the reference. The ban panel covers November 8–March 9 and uses January 13–26 as the reference. Each restaurant receives a total weight of one across its observed blocks within each model. Include restaurant and block fixed effects, log block review count, and the full block interactions with WPME and county Trump share.

```text
Mean starsᵢᵦ = restaurant FEᵢ + block FEᵦ + η ln(reviewsᵢᵦ)
              + Σᵦ [aᵦ WPMEᵢ + bᵦ VoteShare₁₀,county + θᵦ WPMEᵢ × VoteShare₁₀,county] × 1(block = b)
              + errorᵢᵦ
```

The sum omits the reference block. Plot each `θᵦ` at its block midpoint with a pointwise 95% county-clustered interval. The diamond marks the omitted block at zero. Joint tests evaluate whether the pre-event interaction coefficients are zero. Summarize the post-event coefficients with a linear contrast weighted by calendar days per block. The election post-event average is +0.050 (*p* = .186), and the ban post-event average is −0.007 (*p* = .880). Joint pre-trend tests yield *p* = .898 and .635, respectively. These tests allow meaningful pre-event departures given the precision of the estimates.

#### December 8 deck update — slides 13, 16 and 20

- **Slide 16 cohort and calendar.** Use 62,164 ratings from the same 1,741 restaurants across 336 counties. Trump vote share comes from the same 2016 county returns. Fit three pre-election blocks, two election-to-ban blocks, and one post-ban block. Plot estimates at block midpoints. The blocks have 38, 42, 42, 42, 38 and 42 days. Dotted lines mark November 8, 2016 and January 27, 2017. Each observed restaurant-by-block cell has its own mean and log rating count.
- **Slide 16 left panel.** In Trump-majority counties (strictly over 50%) and all other counties, regress restaurant-block mean ratings on positioning-by-block interactions, log block rating count, restaurant fixed effects and block fixed effects. Give each restaurant total weight one over its observed blocks. Plot each fitted WPME–ME gap after subtracting the average fitted gap across the three pre-election blocks within that county group. Joint tests of equality across the pre-election blocks yield *p* = .653 in Trump-majority counties and *p* = .519 elsewhere.
- **Slide 16 right panel.** The pooled model includes the block-specific WPME and Trump-share terms and their interaction. Evaluate the WPME–ME gap at 25%, 50% and 75% county Trump vote share, subtracting the average pre-election gap at the same vote share. Use the full estimated county-clustered covariance matrix for each linear contrast and two-sided pointwise 95% confidence bars. The joint pre-trends test evaluates the pre-election vote-share interactions (*p* = .795). Both slide 16 panels use slide 12's displayed star scale. The arrow marks the single upper bound extending beyond it (+0.450 stars at 75% for November 8–December 19). Plot positions are slightly offset horizontally within each block to distinguish the bars.
- **Slide 20.** Keep the two 14-day event models and pre-event food screens described above, using a separate reference block for each event. Plot the fitted WPME–ME gap change at 25%, 50% and 75% county Trump vote share by combining the WPME-by-block and WPME-by-vote-share-by-block terms. Use the full county-clustered covariance matrix. The diamonds mark the last 14 days before each event. Error bars share a wider star scale across the two appendix panels. The displayed *p* values, .911 and .409, are the joint tests on the pre-event vote-share interactions.

### Appendix figures and sensitivity checks

- **Pre-event dish screen.** Re-estimate the same event-study models after requiring a qualifying dish match before the event, identically for ME and WPME. The election check retains 245 ME and 352 WPME across 208 counties (joint pre-trends *p* = .911). The ban check retains 275 ME and 416 WPME across 222 counties (*p* = .409). Report as sensitivity to the timing of cuisine evidence.
- **Dish algorithm.** Include the full five regex patterns, accepted spelling families, and the mutabbal context rule in a reproducibility appendix. Report matches by dish with overlapping counts. In the final ratings cohort, baba ghanoush appears for 598 ME and 1,067 WPME restaurants, kashk-e bademjan for 72 and 10, mutabbal for 11 and 21, mirza ghasemi for 30 and 2, and borani bademjan for 4 and 0.
- **Palestinian and Iraqi cues.** The speaker notes ask whether explicit cuisine mentions could broaden the sample. In a subsequent check, applying this rule symmetrically added 22 ME and 22 WPME restaurants. The ratings interaction was +0.026 (*p* = .096), compared with +0.028 (*p* = .086) under the five-dish rule. Keep the five-dish definition primary. The expanded model uses the same outcome windows, weighting, and inference.

## 5. Scope of inference and planned experiment

- Restaurants select their labels, diners select where to eat, and reviewers select whether to post. County vote share proxies for local political context and gives no individual attitude measure. High-vote-share counties have relatively sparse coverage. Review-based dish classification can miss menu items, and later listing categories may differ from what was displayed in 2016–17.
- Introduce the experiment as the design that directly tests positioning. Randomly assign a 2 × 2 design crossing restaurant label (ME or Mediterranean) with a stigma cue (present or absent). Hold menu, photos, prices, and descriptions fixed. The proposed outcomes are perceived authenticity as Middle Eastern cuisine, overall evaluation, and visit or purchase intention. Owner ancestry and racialization inferences, attitudes toward the focal identity, and possible owner-identity disclosure are mechanism measures or design choices. These are planned procedures.

## End tables

### Table A1. Descriptive statistics for the primary ratings cohort

Entries are restaurant-level mean (SD), except for counts. Each restaurant receives equal weight.

| Variable | Full cohort | ME | WPME |
|---|---:|---:|---:|
| Restaurants | 1,741 | 662 | 1,079 |
| Counties represented | 336 | 194 | 289 |
| Pre-election ratings, total | 25,577 | 10,257 | 15,320 |
| Post-election ratings, total | 36,587 | 14,658 | 21,929 |
| Pre-election mean stars | 4.393 (0.457) | 4.361 (0.458) | 4.412 (0.455) |
| Post-election mean stars | 4.407 (0.386) | 4.386 (0.407) | 4.420 (0.373) |
| Change in mean stars | 0.015 (0.497) | 0.025 (0.482) | 0.008 (0.505) |
| Pre-election rating count | 14.69 (12.80) | 15.49 (13.45) | 14.20 (12.36) |
| Post-election rating count | 21.01 (17.77) | 22.14 (19.17) | 20.32 (16.83) |
| Change in log rating count | 0.369 (0.546) | 0.354 (0.535) | 0.378 (0.552) |
| 2016 county Trump vote share (%) | 34.46 (13.76) | 32.28 (13.62) | 35.80 (13.68) |

County counts by group overlap. The 2016 Trump vote share distribution is restaurant-weighted. Its pooled median is 35.74%, with a range of 4.09%–84.57%.

### Table A2. Pearson correlations for the primary ratings cohort

One row per restaurant, *N* = 1,741. Correlations are descriptive. Associations between a change and its component periods are partly mechanical. The product term uses the same centering and units as the regression.

| Variable | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1. WPME indicator | 1.000 | | | | | | | | |
| 2. County Trump vote share (%) | .124 | 1.000 | | | | | | | |
| 3. Pre-election mean stars | .055 | .071 | 1.000 | | | | | | |
| 4. Post-election mean stars | .043 | .122 | .315 | 1.000 | | | | | |
| 5. Change in mean stars | −.017 | .030 | −.675 | .488 | 1.000 | | | | |
| 6. Pre-election rating count | −.049 | −.098 | .038 | .038 | −.005 | 1.000 | | | |
| 7. Post-election rating count | −.050 | −.063 | .078 | .070 | −.017 | .864 | 1.000 | | |
| 8. Change in log rating count | .022 | .039 | .124 | .113 | −.026 | −.221 | .193 | 1.000 | |
| 9. WPME × Trump vote share (centered) | −.186 | .746 | .028 | .098 | .050 | −.055 | −.032 | .029 | 1.000 |

### Table A3. Descriptive statistics for the paired authenticity cohort

| Group | Restaurants | Scored reviews pre / post | Pre mean (SD) | Post mean (SD) | Paired change mean (SD) |
|---|---:|---:|---:|---:|---:|
| ME | 548 | 2,138 / 2,655 | .287 (.198) | .303 (.179) | +.016 (.256) |
| WPME | 891 | 3,233 / 4,265 | .258 (.182) | .257 (.166) | −.001 (.238) |
| Other MED | 881 | 2,519 / 3,151 | .226 (.199) | .226 (.179) | +.001 (.253) |

### Table A4. Pearson correlations for the paired authenticity cohort

*N* = 2,320. Group flags are binary. Other MED is the category with both flags equal to zero.

| Variable | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|
| 1. WPME indicator | 1.000 | | | | |
| 2. ME indicator | −.439 | 1.000 | | | |
| 3. Pre-election authenticity score | .023 | .098 | 1.000 | | |
| 4. Post-election authenticity score | .005 | .147 | .102 | 1.000 | |
| 5. Change in authenticity score | −.014 | .027 | −.708 | .630 | 1.000 |

## Open questions for the coauthors

- **Theory and assumptions (slides 2, 7, 15, 17–18).** What is the strongest theoretical contribution? Which assumptions about product overlap and audience inferences need further evidence? When could the same cue generate both an authenticity premium and an evaluative penalty? Are evaluations and purchase intentions sufficient for the current claim, given that the effect on financial performance remains open?
- **Archival priorities (slides 2, 13, and 15).** Which further descriptives or checks would change what we infer, given the selection into labels, dining, and reviewing, sparse coverage at the high end of Trump vote share, undated category labels, and imprecise timing? Where is the experiment a more informative use of the next round of work?
- **Cuisine coverage (slide 11 notes).** Should explicit Palestinian or Iraqi cuisine mentions qualify restaurants symmetrically, given the close robustness estimate? Is the extra coverage worth the ambiguity of single-dish and cross-restaurant mentions? Keep the robustness rule separate while the team decides.
- **Mechanisms and outcomes (slide 14 notes).** What stigma cue has the clearest interpretation? Should we add willingness to pay, test explicit disclosure of the owner's cultural identity in both label conditions, or both? How will we distinguish inferred identity, authenticity, familiarity, and other explanations for a label effect?
- **Review-text mechanism (slide 21 notes).** How prevalent are identity-related reactions, and do they explain any of the ratings pattern? The excerpts document that such remarks occur. A systematic coding design would be needed to estimate their frequency and relationship to ratings.

## Replication sources

- [Current slide deck](page://page_2426fecb07d08191b52960bfe35e37f3)
- [Raw Dropbox data and replication instructions](../DATA_SOURCES.md)
- [Raw review scanner and five-dish rules](../code/scan_three_group_reviews_2026_12_04.py)
- [Construction of restaurant-level pairs, weekly bins, and event blocks](../code/prepare_122_day_figures_2026_12_04.py)
- [R regression and figure code](../code/plot_122_day_figures_2026_12_04.R)
- [Final rating and refreshed authenticity outputs](../results/baseline/)
- [December 8 main-slide data, models, and figures](../results/pretrends/)
- [December 8 pre-event appendix](../results/appendix/)
