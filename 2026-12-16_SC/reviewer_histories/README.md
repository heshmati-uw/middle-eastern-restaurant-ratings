# Reviewer histories: change in who reviews vs change in how reviewers write

Exploration, 2026-12-16 (SC). Nothing here has been reviewed by the authors. All estimates are associations.

## Question

The review text analysis (`../review_text`) found that national or regional identity labels in ME reviews fell relative to MED reviews after the travel ban (−0.015, SE 0.0065, N = 78,258 text reviews, main windows). Google review volume grew fast in 2017, so this decline could come from new reviewers who write differently, from existing reviewers changing how they write, or both. Reviewer histories let us separate the two in part.

## Data

- Every review in the 52 state review files (any business, any state) written by the 822,828 reviewers who wrote at least one ME or MED review in 2015–2018. 40.5 million reviews. Only the reviewer hash, business, time and rating were kept. No text. Reviewer IDs were salted and hashed during the download and raw IDs were never stored.
- Business coordinates from the 52 meta files, mapped to 2018 Census counties (99.6% matched).
- All 822,828 reviewers were found in the history. The raw files and the reviewer-level table stay in the private workspace, outside the repo. Only aggregate tables are in `results/`.

## Definitions

- **Incumbent.** First review anywhere on Google Maps before 2016-11-08. Everyone who reviews in a pre window is an incumbent by construction.
- **Stayer.** Reviewer with ME or MED text reviews both in the pre window and in a post window.
- **Home county.** County with the most of the reviewer's reviews, kept only with at least 3 geocoded reviews and at least 40% in that county (69% of reviewers). **Local** means the restaurant is in the reviewer's home county. Home county uses the whole history, including post-election reviews.
- **Prior ME experience.** Reviewed any ME restaurant before 2015-11-08, so that it is fixed before every window opens.
- Groups, windows, topics and the Trump measure are the same as in `../review_text`.

## Results (identity labels unless stated)

**Composition** (`composition.csv`). After the ban, incumbents wrote 52% of ME reviews and 54% of MED reviews in the 42-day window, and 41% and 42% in the 12-month window. The inflow of new reviewers was about the same size in both groups. In both groups new reviewers mention identity labels less often than incumbents in the same period (ME 0.133 vs 0.153, MED 0.049 vs 0.057, 42-day window). The gap is larger in ME in absolute terms, which matches ME's higher base rate. New and incumbent reviewers wrote reviews of similar median length.

**Within reviewer** (`did_within_reviewer.csv`). On the merged sample the paper's specification gives −0.0152 (0.0065), N = 78,258, matching the earlier estimate.

| Sample and model (12-month window) | ME × after ban | N | Reviewers |
|---|---|---|---|
| All text reviews, restaurant + month FE | −0.0139 (0.0033) | 290,786 | |
| Incumbents only, restaurant + month FE | −0.0085 (0.0037) | 168,183 | |
| Stayers, restaurant + month FE | −0.0103 (0.0128) | 19,174 | |
| Stayers, reviewer + month FE | −0.0032 (0.0125) | 19,174 | 6,351 |
| Stayers, reviewer + restaurant + month FE | 0.0072 (0.0145) | 19,174 | 6,351 |

In the 42-day windows only 1,516 reviewers are stayers (4,143 reviews), and those estimates are too noisy to read. The stayer estimates in the 12-month window are close to zero, but their confidence intervals also include the pooled −0.014. The histories therefore do not settle whether the same people changed how they write.

**Decomposition** (`decomposition.csv`, `decomposition_boot.csv`). Each group's change from pre to after the ban is split into the incumbents' change (incumbents' rate after minus the pre rate) and a composition part (new reviewers' share times their gap to incumbents in the same period). ME minus MED, with SEs from 200 restaurant-cluster bootstraps:

| Window | Total | Incumbents' change | Composition |
|---|---|---|---|
| 42 days | −0.0142 (0.0056) | −0.0085 (0.0074) | −0.0057 (0.0047) |
| 12 months | −0.0127 (0.0038) | −0.0071 (0.0041) | −0.0056 (0.0017) |

About 55–60% of the relative decline is associated with incumbents and 40–45% with the inflow of new reviewers. The incumbents' change still mixes changes in how incumbents write with changes in which incumbents review and where.

**Local vs nonlocal** (`did_local_prior.csv`, 12-month window, reviewers with a home county). Locals −0.0183 (0.0056), N = 137,994. Nonlocals −0.0181 (0.0080), N = 57,102. Difference 0.0014 (0.0083). Among locals there is no Trump-share gradient (ME × after ban × Trump −0.0017, SE 0.0038), consistent with the pooled result.

**Prior ME experience.** Only 2–3% of incumbents reviewed an ME restaurant before November 2015, because Google review volume before 2016 is small. The interaction is −0.030 (0.025) and is uninformative.

**Other topics.**
- Distinctive ME dish (12 months). Total −0.0045 (0.0017), incumbents' change −0.0022 (0.0019), composition −0.0023 (0.0008). Stayers with reviewer FE: 0.001. This decline started before the election (see `../review_text`), so it should not be read as a ban response.
- Price (42 days). Total −0.009 (0.0065), incumbents' change −0.0195 (0.0084), composition +0.010 (0.005). Near zero in the 12-month window.
- Service. No relative change after the ban in either window.

## What the histories can and cannot identify

- They show who reviews and how often each type mentions each topic. The inflow of new reviewers is similar in ME and MED, so composition matters only because new reviewers write a little differently and ME starts from a higher rate.
- A pure within-reviewer estimate needs people who review ME or MED both before and after. Few do (6,351 in 12 months), so that estimate is imprecise and cannot rule out zero or the pooled effect.
- Incumbency is measured within Google Maps only. A person new to Google may have reviewed elsewhere.
- Home county is inferred from review locations and partly uses post-election reviews. It is a proxy for where people live, not a measured address.
- Topic flags come from the same dictionary as `../review_text`, with precision checked by Claude rather than a human coder. Recall was not checked.

## Code

Run in order, with private paths outside the repo.
1. `code/01_reviewer_table.py` hashes the reviewer on each sample review.
2. `code/02_gmap_county.R` maps businesses to counties.
3. `code/03_reviewer_panel.py` builds reviewer attributes from the histories and writes the private review-level file plus `results/history_coverage.csv`.
4. `code/04_analysis.R` writes every other table in `results/`.
