# Shared Dropbox inputs

The project is under **Foster School of Business Dropbox → Mana Heshmati → Heshmati Choe Frake**. The December 8 Windows mount was `C:/Users/heshmati/Foster School of Business Dropbox/Mana Heshmati/Heshmati Choe Frake`. Set `DEC08_DROPBOX_ROOT` to that project folder on your own computer. Every path in the table is relative to it.

| Path within shared Dropbox | What it supplies |
|---|---|
| `analysis/2025-08-18-rohan/inputs/meta-*.json.gz` | **52** Google Local listing archives, 4,989,684 raw metadata records. Read `gmap_id`, the ordered Google `category` list, name, latitude, and longitude. The first category is the positioning label. The restaurant census keeps the first restaurant-qualifying record for a business ID. |
| `analysis/2025-08-18-rohan/inputs/review-*.json.gz` | **52** raw Google Local review archives covering the states, D.C., and `other`. Join to the roster by `gmap_id`. Use review text and UTC millisecond timestamps for the dish evidence, stars and dates for rating outcomes, and text for the authenticity dictionary. The archive inventory records every filename and byte size. |
| `analysis/2025-08-18-rohan/lat to fips/cb_2018_us_county_500k.zip` | Census cartographic county boundaries. Intersect listing coordinates with county polygons and discard ambiguous intersections. |
| `analysis/final_2026_11_23/built/county_fips.csv` | Archived business-ID-to-county-FIPS crosswalk used when the newer spatial linkage has no valid match. The newer spatial linkage takes precedence. |
| `analysis/final_2026_11_23/built/pilot_export.csv` | Original November 2026 Qualtrics/Prolific export. The analysis uses 101 finished U.S. respondents, six owner-association items and the 12-cuisine sort. |
| `analysis/final_2026_11_23/outputs/pilot_associations.csv` and `pilot_cuisine_sort.csv` | Shared aggregate survey results used to verify the recalculated means and cuisine shares against the original pilot analysis. |

- [Observed Google archive filenames and byte sizes](reference/google_archive_manifest.csv)
- [MIT Election Data and Science Lab county presidential returns](reference/inputs/medsl-countypres-2000-2016.csv). This is the same input already used in the November 23 GitHub analysis. Filter to 2016 and divide Trump votes by all recorded presidential candidate votes in each county. The code includes the archived FIPS reconciliation. The 2016 precinct export in the Dropbox geography folder is a different data source.
- [Authenticity dictionary weights](reference/followups/authenticity_dictionary.json), [eggplant regex inputs](reference/robustness/eggplant_dishes.json), and [baba ghanoush spelling rule](reference/followups/consistent_baba/spelling_rule.json) come from the project analysis repository. The exact combined dish expressions and the normalization and context rules are in [the scanner](code/scan_three_group_reviews_2026_12_04.py).

## Private working inputs

- The manuscript analysis rebuild uses private review checkpoints made from the Dropbox archives, a private restaurant roster, and a business-ID crosswalk. The commands in the [README](README.md) rebuild those inputs under ignored directories. The GitHub snapshot contains aggregate or study-indexed restaurant inputs for rerunning models, along with aggregated pilot results.
- The hand-audited Palestinian/Iraqi cuisine acceptance file lives in the December 6 workspace at `tmp/iraqi_palestinian_food_robustness_2026_12_06/accepted_private.csv`. It stores a business ID and country per accepted mention. The audit decisions, candidate review excerpts, and underlying text are coauthor working data.
- The rating outcomes use July 9–November 7, 2016 and November 8, 2016–March 9, 2017. The full review archive supplies the any-year dish evidence. For coverage, restaurants need at least one valid rating in October 11–November 7, November 8–January 26, and January 27–March 9.
