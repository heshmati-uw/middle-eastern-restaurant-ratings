# Follow-ups from the November 25 meeting (December 1, 2026)

Scripts for three items on Mana's open-questions list that can be answered from `frozen/` alone. Run each from this folder with the same Python setup as `run_all.py` (numpy, pandas, scipy). Outputs go to `outputs/`. Nothing in the parent folder is changed.

```
python a_me_definition.py
python b_table4_decomposition.py
python c_table5_columns.py        # about 90 seconds
```

How these were run here: numpy and pandas, with a small local stand-in for the two scipy functions the estimator uses (t and F tail probabilities), because scipy was not installed. With that stand-in, `05_label_choice.py` and `07_events.py` in an untouched copy reproduced every committed exhibit (exhibit1, exhibit3 events, which group moves, shared baseline, gap levels, ordinary dates) to within 1e-12. A run with real scipy should give the same numbers.

## a. Which categories each group includes (open question 6, meeting item 8)

`outputs/me_definition_by_category.csv` counts each first Google category in each group, in three samples (all restaurants in `frozen/restaurants.csv`, the Table 4 sample, the Table 5 sample). `outputs/me_definition_frame_categories.csv` lists the ME-adjacent first categories among all 4,313 businesses with a baba ghanoush mention and whether any group includes them.

- **ME (me_national, the main definition).** Regex on the first category (`ME_NATIONAL` in `common.py`), excluding Mediterranean-first. In the data it picks up Middle Eastern, Lebanese, Turkish, Persian, Afghani, Moroccan, Egyptian, Armenian, Syrian, Yemenite and North African. Iranian, Iraqi, Palestinian, Jordanian and the Gulf labels are in the regex but no restaurant in the sample has them as a first category.
- **ME original (check).** The 20-label list. Same as above minus Turkish, plus Halal restaurant, Kebab shop and Shawarma restaurant.
- **WPME.** First category Mediterranean restaurant and a baba ghanoush mention. **MED** (new): Mediterranean restaurant without a baba ghanoush mention.
- **In no group:** Greek, Israeli, Falafel, Gyro, Kosher, Hookah bar, Pakistani, Uzbeki, Turkmen first categories (counts among baba-mention businesses in the frame CSV). These were never in the sample.

## b. Table 4 as a WPME and MED decomposition (open question 4, meeting item 5)

`outputs/table4_decomposition.csv`. Same linear probability model, controls, state fixed effects and county-clustered standard errors as Table 4 (`05_label_choice.py`).

- Panel A. Sample = ME plus all Mediterranean-first restaurants (6,654 restaurants, 569 counties). Outcomes: any Mediterranean first category, WPME, MED. Because any Mediterranean = WPME + MED, the WPME and MED coefficients add up exactly to the any-Mediterranean coefficient (checked to 1e-15).
- Panel B. Pairwise: Table 4 as published (WPME vs ME; reproduces `exhibit1_label_choice.csv` exactly), MED vs ME, and WPME vs MED within Mediterranean-first restaurants.
- Both ME lists and both Trump measures are in the CSV. Checks in `outputs/table4_decomposition_check.txt`.

## c. Table 5 travel-ban-only and election-only columns (open question 5, meeting item 6)

`outputs/table5_columns.csv`. Table 5 is model 2 of REGRESSIONS.md with log reviews in the period as a control. The script first reproduces all 15 Table 5 cells that were checked (three columns) to three decimals, including N and R2 (`outputs/table5_reproduction_check.txt`). Without the log-reviews control it reproduces `exhibit3_which_group_moves.csv` exactly.

Specifications, for all three Table 5 outcomes and with and without the control:
- `joint`: the current Table 5 (both events, separate coefficients).
- `ban_only`: pre-period and travel-ban window only.
- `election_only`: pre-period and election window only.
- `pooled_post`: both windows with one After indicator for either event (an option for the new column 3).
- `joint_average`: the average of the two event coefficients from the joint model (another option for column 3).
