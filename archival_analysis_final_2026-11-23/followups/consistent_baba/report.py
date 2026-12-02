"""Render the side-by-side results after 'python scan.py' and 'python rerun.py all'."""
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
CACHE = HERE.parents[1]/"built/consistent_baba"
five = pd.read_csv(HERE/"table5.csv")
six = pd.read_csv(HERE/"table6.csv")
audit = pd.read_csv(CACHE/"classification.csv")
forms = pd.read_csv(HERE/"new_spellings_observed.csv")
previous, added = int(audit.previous_wpme.sum()), int(audit.newly_wpme.sum())
assert len(five)==27 and len(six)==9 and previous==2000
assert (audit.consistent_hits>=audit.old_hits).all()


def coef(value):
    return f"{value:+.4f}".replace("-","−")


def prob(value):
    return "<.0001" if value<.0001 else f"{value:.4f}"


def display_models(d, labels, order):
    rows = []
    for term in order:
        r = d.set_index("term").loc[term]
        rows.append({"Term":labels[term],"Previous β":coef(r.est_previous),"Previous SE":f"{r.se_previous:.4f}",
                     "Previous p":prob(r.p_previous),"Consistent β":coef(r.est_consistent),
                     "Consistent SE":f"{r.se_consistent:.4f}","Consistent p":prob(r.p_consistent),
                     "Δβ":coef(r.est_consistent-r.est_previous)})
    counts = []
    r = d.iloc[0]
    for k,title in [("periods","Restaurant-periods"),("restaurants","Distinct restaurants"),
                    ("wpme","WPME"),("me","ME"),("american","American"),("counties","Counties")]:
        a,b = int(r[k+"_previous"]),int(r[k+"_consistent"])
        if a or b:
            counts.append({"Sample":title,"Previous":f"{a:,}","Consistent":f"{b:,}","Added":f"{b-a:,}"})
    return pd.DataFrame(rows).to_html(index=False,border=0)+pd.DataFrame(counts).to_html(index=False,border=0)


parts = ["""<!doctype html><html lang="en"><meta charset="utf-8"><title>Consistent baba ghanoush spellings</title>
<style>body{font:16px/1.5 system-ui,sans-serif;max-width:1080px;margin:3em auto;padding:0 1.2em;color:#273340}h2{margin-top:2em}
table{border-collapse:collapse;font-variant-numeric:tabular-nums;margin:1em 0}td,th{padding:.35em .55em;border-bottom:1px solid #d4dde0;text-align:right}
th{background:#eaf0f2}td:first-child,th:first-child{text-align:left}@media print{table{break-inside:avoid}h2,h3{break-after:avoid}}</style>
<main><h1>Consistent baba ghanoush spellings</h1>""",
         f"<p>The same dish endings now qualify with or without a space or hyphen, including <i>baba ghannoush</i>, <i>baba-ghannoush</i> and <i>babaghannoush</i>. Screening {len(audit):,} Mediterranean-first restaurants in the original national frame across 52 raw Google review archives adds <strong>{added:,} WPME restaurants</strong>, from {previous:,} to {previous+added:,}. The review years, primary-category requirement and other group definitions follow the previous rerun. All earlier WPME restaurants are retained.</p>",
         "<p>Coefficients interacting with Trump share give the additional post-event change per 10 percentage points of county Trump vote share. Event terms without that interaction refer to 40% Trump share. Each observed 42-day restaurant-period receives equal weight. All specifications include log review count, restaurant and county-by-period fixed effects, and two-sided county-clustered inference.</p>",
         "<h2>Table 5. Changes relative to American restaurants</h2><p>The baseline comprises the five 42-day periods before the election. The post windows begin on November 8, 2016 and January 27, 2017. One-star shares are in percentage points. Ratings relative to the reviewer’s usual use the reviewer’s average on all other reviews, with at least one other rating required.</p>"]
pooled = six[(six.model=="pooled") & (six.term=="AfterZ")].iloc[0]
first = pd.read_csv(HERE.parents[1]/"frozen/first_review.csv",parse_dates=["first_review_date"])
late = first[first.gmap_id.isin(audit.loc[audit.newly_wpme,"gmap_id"])].first_review_date.gt("2017-03-09").sum()
parts.insert(2,f"<p>Of the {added} additions, {pooled.wpme_consistent-pooled.wpme_previous:,} contribute observations to the pooled event model. {late} received their first recorded Google review after the last post-ban window. The pooled WPME–ME interaction is {coef(pooled.est_previous)} before the correction (p = {prob(pooled.p_previous)}) and {coef(pooled.est_consistent)} afterward (p = {prob(pooled.p_consistent)}).</p>")
labels = {"lnn":"Log review count","AfterZ":"WPME × After × Trump share","After":"WPME × After"}
for g,group in [("ME","ME"),("WP","WPME")]:
    for k,ev in [("B","After ban"),("E","After election")]:
        labels[g+k]=group+" × "+ev
        labels[g+k+"Z"]=labels[g+k]+" × Trump share"
for m,title in [("rating","Mean rating"),("onestar","One-star share"),("relative","Rating relative to reviewer’s usual")]:
    parts.extend(["<h3>"+title+"</h3>",display_models(five[five.model.eq(m)],labels,
                  ["MEBZ","MEEZ","WPBZ","WPEZ","MEB","MEE","WPB","WPE","lnn"])])
parts.append("<h2>Table 6. Direct WPME–ME rating comparison</h2><p>Each event uses its own five 42-day pre-event periods and first post-event period. The pooled model stacks both events and uses event-specific fixed effects. Restaurants are counted once in the pooled restaurant count.</p>")
for m in ["2016 election","Travel ban","pooled"]:
    parts.extend(["<h3>"+("Both events" if m=="pooled" else m)+"</h3>",display_models(six[six.model.eq(m)],labels,["AfterZ","After","lnn"])])
parts.append("<h2>Newly qualifying review spellings</h2><p>Counts below refer only to newly classified restaurants. A restaurant can appear under more than one spelling. Forms are shown after case and accent normalization.</p>")
parts.append(forms.rename(columns={"normalized_spelling":"Observed spelling","reviews_at_new_restaurants":"Reviews","new_restaurants_with_spelling":"Restaurants"}).to_html(index=False,border=0))
parts.append("<p>Full-precision files include the original paper definition, the previous broader spellings, and the consistent spellings. <a href='table5.csv'>Table 5</a> · <a href='table6.csv'>Table 6</a> · <a href='spelling_rule.json'>Spelling rule</a>.</p></main></html>")
(HERE/"comparison.html").write_text("\n".join(parts),encoding="utf8")
