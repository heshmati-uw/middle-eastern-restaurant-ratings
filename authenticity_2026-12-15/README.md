# Authenticity language in reviews and restaurant performance (December 15 2026)

Sample: the December 8 cohort (662 ME, 1,079 WPME, 1,238 Other MED), all reviews in all years from the raw review
archives filtered to the candidate IDs. 858,388 reviews with text after removing duplicates (same restaurant, reviewer, time).
Review text, IDs and the hand-coded samples stay outside the repo. Results here are aggregates only.

## Measure (code/measure.py)
- Praise: the reviewer vouches for authenticity. "authentic" not negated or hedged, "real/genuine/true/legit" + a cuisine or
  dish word, "the real deal", or the food likened to home, a family cook or a named country or city ("tastes like my
  mom's", "just like in Istanbul").
- Complaint: negated "authentic" ("not very authentic", "inauthentic", "less authentic"), "not real/fake" + cuisine,
  "not like back home", "Americanized" or "Westernized".
- Hedged uses ("can't speak to authenticity") count as neither. A review with both is a complaint.
- The Dec 8 dictionary used in brown bag item I1 is kept only for comparison (V0).

## Validation
Two independent coding passes by AI coders (Claude subagents, not humans) with a written codebook, blind to the flags.
Disagreements were resolved by a third reading. A first sample of 600 reviews was used to find and fix errors in the
rules (development). A second, fresh sample of 500 reviews, stratified by flag, gives the reported precision and recall
(V1, V2), weighted to the population of text reviews. Codebook: P praise, C complaint, M both, N none, as in the
measure definitions above.

## Run order
    python3 -I code/build_text.py RAW_REVIEW_DIR dec8_cohort_ids.csv PRIVATE
    python3 -I code/flag_all.py PRIVATE/cohort_reviews_alltext.pkl PRIVATE/flagged.pkl code ../updated_analysis_2026-12-08/reference/followups/authenticity_dictionary.json
    python3 -I code/make_sample.py PRIVATE/flagged.pkl code PRIVATE/coding          # development sample (drawn with an earlier rule version)
    python3 -I code/make_test.py PRIVATE/flagged.pkl code PRIVATE/coding_test PRIVATE/coding/key.csv
    (coding passes, outside the repo)
    python3 -I code/validate_test.py PRIVATE results ; python3 -I code/recall_ci.py PRIVATE results ; python3 -I code/old_measure.py PRIVATE results
    python3 -I code/runs.py PRIVATE results ../brownbag_plan_2026-12-11/code dec8_private/restaurants.pkl

## Results files
V0 old dictionary checks. V1 precision and recall on the test sample. V2 recall ranges.
R1 how common praise and complaints are, by group and period, and within-county group differences.
R2 review-level rating on praise and complaint with restaurant fixed effects, by group and pooled.
R3 December 8 windows: praise x Post x Trump10 by group, and change in restaurant praise share by Trump share.
R4 restaurant level: 2015 to 2017 praise and complaint shares (per pooled SD) and 2018 to 2019 rating, volume, exit.
R5 R4 with praise x Trump10, by group.
All errors county-clustered (CR1). These are associations. Reviewers choose what to write.
