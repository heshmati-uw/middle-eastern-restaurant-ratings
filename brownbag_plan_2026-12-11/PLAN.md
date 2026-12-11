# ME paper: empirical plan after the December 9 brown bag

Dec 11, 2026

This plan turns the brown bag feedback into specifications for the archival study, ordered by what we can run now and what needs the raw Google files or new data. It anchors on the December 8 specification in the coauthor deck, where the WPME minus ME gap in rating changes rises by 0.028 stars per 10 points of county Trump share (p = .086; 662 ME and 1,079 WPME restaurants in 336 counties; two 122-day windows around November 8, 2016). The December 1 election-window estimate (+0.070) used a different window and sample and is not the reference here.

Data locations used below. "Repo" means files already in heshmati-uw/middle-eastern-restaurant-ratings, mainly the restaurant-level model inputs on branch codex/updated-analysis-2026-12-08 (not yet merged into main) and the November 23 frozen files on main. "Local" means the raw Google metadata and review archives in the shared Dropbox (Heshmati Choe Frake), which the existing scanners already read. "New" means data we would have to download or collect.

## Run these first

1. **Decompose the gap into each group's own change across Trump share (A1, A3, A2).** This answers the main empirical comment, that the result may sit in low-Trump counties. A1 and A3 run now from the repo, because the restaurant-level input already holds ME, WPME and Other MED pre and post means. The outside benchmark (A2) needs a local rerun.
2. **Review volume and extreme ratings (C1, C2, K8).** Polarization predicts movement in participation and in both tails, possibly with little change in the mean. Volume runs now. One-star and five-star shares need a local rerun.
3. **Drop the dish requirement as a sample rule (B1).** Rerun the December 8 model on all ME-first and Mediterranean-first restaurants that meet the coverage and county rules, then use dish mentions as a moderator. Needs local.
4. **Validate the Google category variable (F1 to F3).** If the first category is not the producer's chosen label, or changed after 2016 to 2017, the positioning interpretation weakens. Start with a desk check of the data source and a hand audit of a random sample.
5. **Local versus nonlocal reviewers of the same restaurant in the same period (D1).** This is the most direct archival test of a local audience mechanism. Needs local, and the reviewer histories already built for the November 23 leniency check give a starting point.
6. **County moderators beside Trump share (E2, E5, E6).** Middle Eastern ancestry share, education, foreign-born share and density are already in the repo's county file, so a horse race with Trump share runs now.

## Ground rules for this round

The repo already holds many earlier specifications, and the November 23 notes record that the two events were chosen from six after the results were seen. To keep this round credible, we fix the December 8 model as the reference, write down the runs and the patterns below before looking at results, and report every run in an appendix table. Within each family (for example the four decomposition contrasts) we report raw p-values with Holm-adjusted values beside them. Results stay worded as conditional associations unless a design supports more.

| Pattern after the events, relative to an outside benchmark | Reading it would be consistent with |
| --- | --- |
| ME rises in low-Trump counties, WPME and Other MED flat | Support directed at explicit identity (the positive side of polarization) |
| ME, WPME and Other MED all fall in high-Trump counties, gap near zero | Negative evaluations spilling over to related categories |
| ME falls in high-Trump counties, WPME and Other MED flat | Penalty concentrated on the explicit label (the original stigma account) |
| No group departs from the benchmark at any Trump share | The relative gap reflects group-specific trends or noise |

The November 23 version of the benchmark comparison (six-week windows, older group definitions, American-first restaurants as reference) found ME losing 0.027 stars per 10 points relative to American restaurants (p = .02) and WPME near zero. That points to the third row, which differs from the audience's reading of the December 8 figure. Reconciling the two is the first job of A1 and A2.

## A. Decomposition by Trump share

| Spec | What it tests (feedback) | Comparison | Data | Priority |
| --- | --- | --- | --- | --- |
| A1. Group-specific changes | Where the relative effect comes from (8, 9) | Each group's change in mean stars on its own Trump-share slope, same volume control and county clustering as December 8. Report fitted changes at 20, 35, 50 and 65 percent | Repo (ratings\_pairs.csv has 662 ME, 1,079 WPME, 1,238 Other MED) | Run now |
| A2. Outside benchmark | Separates group changes from market-wide rating trends (9) | Add American-first restaurants (and Italian or pizza as a second benchmark) in the same counties and windows. Group-by-Trump-share terms relative to the benchmark, with and without county fixed effects | Local (same scanner, wider roster). A rough version exists in the November 23 frozen cells | Needs local |
| A3. Nonlinear shape | Whether the slope is driven by the low or high end of Trump share (8) | Group changes within Trump-share quartiles, plus a smoothed plot of each group's change against Trump share | Repo | Run now |
| A4. Within-county version | Whether the interaction holds against county-level shocks | Main model with county fixed effects (identified by the 147 counties with both groups) and with state fixed effects | Repo | Run now |
| A5. Category spillover | Whether a null relative gap hides a shared penalty (9, Jiao lead) | Read off A1 and A2. WPME and Other MED changes against the benchmark in counties above 50 percent Trump share | As A1 and A2 | With A2 |

```latex
\Delta y_i = \sum_{g \in \{ME,\,WPME,\,MED\}} \mathbf{1}[g_i = g]\,(\alpha_g + \beta_g T_c) + \delta\,\Delta \ln n_i + \varepsilon_i
```

Here the change in mean stars for restaurant i is regressed on group intercepts and group-specific slopes on county Trump share T (per 10 points, centered at 40 percent), holding the change in log review count fixed. The December 8 interaction equals the WPME slope minus the ME slope.

## B. Sample definition

| Spec | What it tests (feedback) | Comparison | Data | Priority |
| --- | --- | --- | --- | --- |
| B1. No dish requirement | Power and selection from the baba ghanoush rule (10) | December 8 model on all ME-first and Mediterranean-first restaurants meeting coverage and county rules (2,412 and 5,442 eligible listings before the dish screen). Then add a dish-mention indicator and its interactions with WPME and Trump share | Local (window pass over the full roster) | Needs local |
| B2. Three groups as a gradient | Whether Other MED behaves like WPME or like neither (10) | ME, WPME and Other MED in one model, as in A1 | Repo | Run now |
| B3. Looser coverage rule | Whether the three-interval coverage rule (3,151 to 1,741) drives the result, especially at high Trump share | Require at least one rating before and one after, and reweight by the inverse probability of meeting the full rule | Local | Needs local |
| B4. Pre-event dish screen | Whether post-event mentions shape who enters the sample (10) | Already run for appendix slide 20 (245 ME and 352 WPME for the election, joint pre-trend p = .911). Carry into the robustness table | Repo | Done |
| B5. Palestinian and Iraqi cues | Coverage of missing cuisines | Already run (+0.026, p = .096) | Repo | Done |

## C. Review volume and the rating distribution

| Spec | What it tests (feedback) | Comparison | Data | Priority |
| --- | --- | --- | --- | --- |
| C1. Review volume as an outcome | Whether the events changed who participates (11A) | Change in log rating count on the same group-by-Trump-share terms as A1 | Repo (counts in ratings\_pairs.csv) | Run now |
| K8. Main model without the volume control | Volume may itself respond to the events, which would make it a poor control | December 8 model with the change in log review count dropped | Repo | Run now |
| C2. Extreme ratings | Polarization predicts both tails moving (11A) | Change in the share of one-star and of five-star ratings, and in the within-restaurant standard deviation, on the A1 terms | Local (star counts per restaurant and window). The November 23 one-star result (+0.74 points per 10 for ME) used older definitions | Needs local |
| C3. Full distribution | Whether the mean hides offsetting shifts | Review-level ordered logit with restaurant fixed effects, or the C2 model for each star level | Local | Optional |

## D. Reviewer-level and review-content analyses

| Spec | What it tests (feedback) | Comparison | Data | Priority |
| --- | --- | --- | --- | --- |
| D1. Local versus nonlocal reviewers | Whether the pattern comes from audiences embedded in the local environment (11B) | Review-level model within restaurant and period (see equation). Home county is the modal county of a reviewer's other located reviews, requiring at least three | Local (reviewer IDs in the raw reviews. Script 18 already builds reviewer histories) | Needs local |
| D2. Reviewer histories | Which audience segments drive the change (11C) | Interact Post by WPME by Trump share with the reviewer's pre-period share of reviews at ME or Mediterranean restaurants and with cuisine breadth. Also test composition, for example the share of first-time reviewers by group and period | Local | Needs local |
| D3. Dish content of reviews | Heterogeneous audience preferences (11D) | Classify each review as naming a distinctive ME dish, only broadly familiar dishes (hummus, falafel, gyro, pita, kebab), or none. Ratings by class, group, period and Trump share. Descriptive only, since mentions are chosen by reviewers | Local (text) | Needs local |
| D4. Identity and political language | External targeting and supportive reactions (5, 2) | Share of reviews referring to ethnicity, religion, nationality, immigration or politics, coded as hostile or supportive, by group, period and Trump share. A dictionary pass, then two coders on a random sample with agreement reported | Local (text) plus a coding protocol | Needs local |
| D5. Signals of reviews without a visit | Whether one-star increases come from outside the customer base (5) | Share of one-star reviews with no text, from reviewers with distant home counties, or from reviewers with no other local reviews | Local | Optional |

```latex
y_{rjt} = \mu_{j \times t} + \theta\,L_r + \beta_1 (L_r \times Post_t) + \beta_2 (L_r \times Post_t \times WPME_j) + \beta_3 (L_r \times Post_t \times T_c) + \beta_4 (L_r \times Post_t \times WPME_j \times T_c) + \varepsilon_{rjt}
```

Here y is the rating by reviewer r of restaurant j in period t, the restaurant-by-period fixed effect absorbs restaurant quality in that period, and L marks a local reviewer. The key term is the four-way interaction. This compares local and nonlocal reviewers of the same restaurant at the same time, which helps separate audience responses from changes in the restaurant. It does not remove selection into reviewing.

## E. Alternative measures of local hostility and demand

| Spec | What it tests (feedback) | Comparison | Data | Priority |
| --- | --- | --- | --- | --- |
| E1. Anti-Muslim and anti-Arab hate crimes | A measure closer to identity-targeted hostility (12) | Replace or join Trump share with 2014 to 2016 incidents per capita, aggregated from agencies to counties | New (FBI hate crime statistics and an agency-to-county crosswalk). Underreporting and uneven agency participation need care, and the anti-Arab code starts in 2015 | Needs new data |
| E2. Middle Eastern ancestry share | Local demand and knowledgeable audiences (12) | WPME by ancestry share by Post, alone and beside Trump share | Repo (ACS B04006 share in the November 23 county file) | Run now |
| E3. Muslim population | Religious composition (12, 15) | As E2 with county Muslim adherents | New (U.S. Religion Census) | Needs new data |
| E4. Precinct Trump share | Neighborhood rather than county context | Port the earlier precinct linkage to the December 8 cohort | Local (precinct geometry stays local) | Needs local |
| E5. Swing toward Trump, 2012 to 2016 | Salience beyond stable partisanship | Change in Republican share as the moderator | Repo (MEDSL 2000 to 2016 file) | Run now |
| E6. Competing county traits | Whether Trump share stands in for education, nativity or density | Add WPME interactions with college share, foreign-born share and log density | Repo (November 23 county file) | Run now |

## F. Validating the category measure

| Spec | What it tests (feedback) | Comparison | Data | Priority |
| --- | --- | --- | --- | --- |
| F1. What the field records | Whether the first category is producer-selected and when it was recorded (13) | Document how the metadata snapshot was collected and whether the first listed category is the profile's primary category | Desk check of the dataset documentation | Run now |
| F2. Earlier snapshot | Whether labels changed between 2016 to 2017 and the 2021 snapshot | Match our restaurants by name and coordinates to an earlier public Google Local release, if one with place categories covers them, and report agreement on the first category | New (public, to be checked) | Needs new data |
| F3. Hand audit | How often the recorded label matches what consumers see | Random 100 WPME and 100 ME. Current Google listing, the restaurant's own website, and archived 2016 to 2017 pages where they exist | New (manual coding) | Needs new data |
| F4. Positioning measure outside Google | Whether results depend on Google's label | Rerun the main model with positioning coded from restaurant names and website wording | Local (names in the metadata) plus coding | Optional |

If F1 to F3 show that the label is mostly algorithmic or often changed, the paper should describe the variable as the listing's displayed category and lean on the experiment for claims about deliberate positioning.

## G. Identity signals beyond the category

| Spec | What it tests (feedback) | Comparison | Data | Priority |
| --- | --- | --- | --- | --- |
| G1. Restaurant names | Whether identity stays visible under a broad label (14) | Code names as Middle Eastern identifying, Mediterranean or Greek identifying, or neutral. Cross with category to form a breadth by visibility grid. Test whether WPME restaurants with identifying names move like ME | Local (names) plus dictionary and hand check | Needs local |
| G2. Secondary categories | Same question using the rest of the category list | WPME with a Middle Eastern or national secondary category versus without (about 514 of 1,363 in the December 1 count) | Local (metadata) | Needs local |
| G3. Alcohol and halal offerings | Religious or cultural signals (14, 15) | Interact the offering flags with the main terms. Flags are an undated snapshot and a missing flag means not recorded | Local (metadata, already extracted for the earlier price and alcohol matching) | Needs local |
| G4. Travel-ban countries | Political associations of specific labels (4, 15) | Within ME, Persian, Iranian, Syrian and Yemeni labels versus Lebanese, Moroccan, Afghan, Egyptian and Armenian. Small cells (104 Persian) | Local (category in the model input) | Optional |

## H. Race versus religion

The archival tests are E3, G3 and G4 read together. A pattern that tracks Muslim population and halal signals more than ancestry share would point toward religion, and the reverse toward ethnicity. The cleaner test is new survey data. Adding perceived Muslim ownership and religious-identity items to the label-perception pilot (about 100 Prolific respondents) would show whether the two labels differ on religion as they do on ancestry. **Priority: needs new data, low cost.**

## I. Returns to authenticity

Run these only if authenticity stays in the theory.

| Spec | What it tests (feedback) | Comparison | Data | Priority |
| --- | --- | --- | --- | --- |
| I1. Review-level returns | Whether the rating return to authenticity language changed after the events (16) | Rating on the review's authenticity score, its interaction with Post, and with Post by Trump share, separately by group, with restaurant fixed effects | Local (review-level scores. The repo has only restaurant means) | Needs local |
| I2. Authenticity itself by Trump share | Whether perceived authenticity moved differently across places (16) | Change in restaurant authenticity score on the A1 terms | Repo (authenticity\_pairs.csv has county) | Run now |

## J. Repositioning, entry and exit

| Spec | What it tests (feedback) | Comparison | Data | Priority |
| --- | --- | --- | --- | --- |
| J1. Entry by label | Whether new restaurants chose labels differently after the events (17) | Extend the November 23 check (47 versus 48 percent WPME) to quarterly entry counts by label and Trump share, 2015 to 2018, using first-review date | Repo (November 23 frozen files) | Run now |
| J2. Exit | Whether survival differed by label and place (17) | Last review date before March 2020 as a closure proxy, plus the snapshot's closed flag. Survival by group and Trump share | Local | Needs local |
| J3. Label and name changes | Direct evidence of repositioning (17) | From the F2 match, restaurants whose category or name differs between snapshots | New (as F2) | Needs new data |
| J4. Owner responses | An observable producer response | Owner reply rates to reviews by group, period and Trump share | Local (response field in raw reviews) | Optional |

If J2 and J3 yield little, the paper should claim changes in the evaluative returns to positioning, not observed repositioning.

## K. Alternative explanations

| Spec | Concern (feedback 18) | Comparison | Data | Priority |
| --- | --- | --- | --- | --- |
| K1. Calendar placebo | Seasonal or noisy timing | Same 122-day windows around November 8 in 2015 and 2017 | Local | Needs local |
| K2. Date permutation | Whether the estimate is unusual among ordinary dates | Re-estimate on many placebo split dates outside the event period | Local | Optional |
| K3. Market size and competition | Small markets may not support specialists | WPME interactions with log population and the county count of ME and Mediterranean restaurants | Repo (population) and local (counts from the roster) | Needs local |
| K4. Producer selection and reversion | Labels may sort restaurants with different baselines | Add the pre-period mean rating and its interaction with WPME | Repo | Run now |
| K5. Reviewer selection | Events change who reviews | D2 composition tests | Local | With D2 |
| K6. Population change | Migration changes the customer base | County population change 2016 to 2017 as a control. Unlikely to matter over four months | New (Census estimates) | Optional |

## After the archival round

The feedback suggested deciding on the experiment after these analyses. If A1 and A2 point to support for explicit identity in low-Trump counties, the most informative experiment would cross the label with a cue about local political context and measure intent to support, not only evaluations. If the category checks (F) are weak, an experiment that holds the offering fixed and varies the label carries more of the paper. A design that crosses the label with menu breadth, or initial positioning with a disclosed relabeling, remains an option once the construct (breadth or identity visibility) is chosen.
