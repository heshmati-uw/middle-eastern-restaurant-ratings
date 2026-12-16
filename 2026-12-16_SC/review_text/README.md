# Review text analyses on a broad sample (brown bag feedback items 9–11)

Exploration only. Nothing here is in the paper. Review text, reviewer IDs and raw files stay outside the repo; this folder holds code, the dictionary and aggregate results only. No external AI or LLM service was used on review text.

## Samples (frozen/restaurants.csv)
- **MED**: every restaurant whose first Google category is Mediterranean (`med_first`), with no baba ghanoush rule. 4,500 restaurants, 3,886 with a 2015–2018 review. Includes the 1,737 WPME restaurants (1,538 reviewed).
- **ME**: every restaurant whose first category is Middle Eastern or a Middle Eastern nationality (`me_national`). 2,163 restaurants, 1,887 reviewed. The 243 restaurants that are ME only through Halal restaurant or Kebab shop are left out.
- **AM**: American restaurants (benchmark). 37,491 restaurants, 35,205 reviewed.
- The three groups do not overlap. 9,349,842 reviews from 2015–2018 (duplicates on restaurant, reviewer, time and rating dropped), 5,492,399 with text. Counts by group and window are in `results/sample_sizes.csv`.

## Windows
- **Main** (as in Table 5): pre = 210 days before Nov 8 2016; postE = Nov 8 to Dec 19 2016; postB = Jan 27 2017 plus 42 days.
- **Long**: pre12 = Nov 8 2015 to Nov 7 2016; postE12 = Nov 8 2016 to Jan 26 2017; postB12 = Jan 27 2017 to Jan 26 2018.
- Trump share z = (county Trump share − 0.40)/0.10, so x z terms are per 10 points. Tercile cuts over sample restaurants: 0.376 and 0.538.

## Dictionary (`code/dictionary.py`)
Thirteen topics, each a 0/1 flag per review: distinctive ME dish; familiar Mediterranean dish; no ME or Mediterranean dish named; owner, staff or family; national or regional identity label; religion or halal (includes kosher); alcohol; authenticity (reuses `authenticity_2026-12-15/code/measure.py`); explicit politics; discrimination or racism; service; price or value; ambiance.

**Precision** (`results/dictionary_precision_final.csv`). 30 random matches per topic, read inside the cloud workspace by Claude, not by a human coder. Round 1 found low precision for politics (11/30, mostly racism accusations about staff), price (22/30) and ambiance (18/30, cleanliness hits). Those topics were revised, discrimination was split out of politics, and the revised topics were rechecked on new samples. Final: 30/30 for nine topics, 29/30 for alcohol, authenticity and discrimination, 27/30 for politics. With n = 30 the 95% lower bound for 30/30 is about 0.88. Recall was not checked. Of the 27 correct politics matches, 12 are political statements, 8 descriptive mentions of immigrant owners, 6 Trump jokes and 1 election day. Most distinctive-dish matches are baba ghanoush, which the dictionary treats as distinctive. A human check of a sample is advisable before any of this goes in the paper.

## Models (`code/03_did.R`, `03b_did_me_vs_med.R`, `03c_event_study_me_vs_med.R`)
Linear probability models at the review level. Topic outcomes use reviews with text; star outcomes use all reviews. Coefficients are associations.
1. **Gap vs American** (mirrors Table 5): y on ME×Post_e, ME×Post_e×z, MED×Post_e, MED×Post_e×z, Post_e×z, restaurant and month FE, clustered by restaurant. Robustness: county×period FE clustered by county; log(1 + words) added.
2. **Own change by group** (item 9): y on Post_e and Post_e×z with restaurant FE only, by group. No time controls, so seasonality and platform trends are included.
3. **ME vs MED**: model 1 with MED as the reference and American restaurants left out.
4. **Event study, ME vs MED**: ME × quarter, restaurant and month FE, omitted quarter 2016Q3.

## Caveats
- Google reviews got much shorter over 2016–2018 (median words fell in every group), so most topic shares decline and "no dish named" rises everywhere.
- American reviews almost never mention dishes, identity labels, religion or authenticity. For those topics the American benchmark cannot absorb the shift to shorter reviews, so the gap vs American is close to each group's own change. MED is the closer comparison for those topics.
- Politics and discrimination appear in fewer than 1 in 1,000 reviews.
- The ME decline in distinctive-dish mentions starts in early 2016, before the election.

## Results files
`sample_sizes.csv`, `period_ratings.csv` (volume, 1-star and 5-star shares), `monthly_topics.csv`, `did_gap.csv`, `did_own_change.csv`, `did_me_vs_med.csv`, `event_study_me_vs_med.csv`, `dictionary_precision_*.csv`, and `fig_*.png` (monthly shares, all counties and by Trump tercile; review volume).

## Rerun
```
python3 code/01_code_reviews.py REVIEW_TEXT_DIR PRIVATE_DIR 4
python3 code/02_build_panel.py PRIVATE_DIR
Rscript code/03_did.R PRIVATE_DIR
Rscript code/03b_did_me_vs_med.R PRIVATE_DIR
Rscript code/03c_event_study_me_vs_med.R PRIVATE_DIR
Rscript code/04_plots.R
```
REVIEW_TEXT_DIR holds filtered review files pulled from Dropbox; PRIVATE_DIR must be outside the repo.
