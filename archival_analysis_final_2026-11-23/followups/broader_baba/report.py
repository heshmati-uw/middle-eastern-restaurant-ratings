"""Render the two spelling definitions side by side from the verified result files."""
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
five = pd.read_csv(HERE/"table5.csv")
six = pd.read_csv(HERE/"table6.csv")
means = pd.read_csv(HERE/"authenticity_means.csv")
assert len(five)==27 and len(six)==9 and len(means)==4


def pval(x):
    return "<.0001" if x<.0001 else f"{x:.4f}"


def number(x):
    return f"{x:+.4f}"


def table(rows):
    return pd.DataFrame(rows).to_html(index=False,border=0,classes="results")


def estimates(d, labels):
    rows = []
    for r in d.itertuples():
        rows.append({"Term":labels[r.term],"Original β":number(r.est_original),
                     "SE":f"{r.se_original:.4f}","Original p":pval(r.p_original),
                     "Expanded β":number(r.est_expanded),"Expanded SE":f"{r.se_expanded:.4f}",
                     "Expanded p":pval(r.p_expanded),"Δβ":number(r.est_expanded-r.est_original)})
    return table(rows)


def observations(d):
    r = d.iloc[0]
    rows = []
    for k,label in [("periods","Restaurant-periods"),("restaurants","Distinct restaurants"),
                    ("wpme","WPME"),("me","ME"),("american","American"),("counties","Counties")]:
        v,w = int(r[k+"_original"]),int(r[k+"_expanded"])
        if v or w:
            rows.append({"Sample":label,"Original":f"{v:,}","Expanded":f"{w:,}","Added":f"{w-v:,}"})
    return table(rows)


style = """body{font:16px/1.5 system-ui,sans-serif;color:#202b35;max-width:1050px;margin:3em auto;padding:0 1.25em}
h1,h2,h3{line-height:1.2}h2{margin-top:2em}h3{margin:2em 0 .6em}table{border-collapse:collapse;margin:1em 0;width:auto;max-width:100%;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:.32em .6em;border-bottom:1px solid #d8dfe2} th{background:#eaf0f2} th:first-child,td:first-child{text-align:left}
@media print{body{font-size:10pt;margin:0}table{break-inside:avoid}h2,h3{break-after:avoid}}"""
html = ["<!doctype html><html lang='en'><meta charset='utf-8'><title>Broader baba ghanoush spellings · Tables 5 and 6</title>",
        "<style>"+style+"</style><main><h1>Does a broader spelling rule change Tables 5 and 6?</h1>",
        "<p>The broader search adds 263 Mediterranean-first restaurants to WPME, increasing the national group from 1,737 to 2,000. Both rules use review mentions from all available years in the original screening frame. The expansion concerns spellings of baba ghanoush only.</p>",
        "<p>Both tables give each observed 42-day restaurant-period equal weight, include log review count, and cluster standard errors by county. The vote-share interaction gives the additional change associated with a 10-percentage-point higher county Trump share. The event term alone is evaluated at 40% Trump share. P values are two-sided and unadjusted.</p>",
        "<h2>Table 5. Changes relative to American restaurants</h2>",
        "<p>All three columns use restaurant and county-by-period fixed effects, five 42-day periods before the election, the 42 days beginning Nov 8, 2016, and the 42 days beginning Jan 27, 2017. Mean and reviewer-relative ratings are in stars. One-star share is in percentage points. The reviewer-relative column uses only reviews with at least one other rating by the same reviewer.</p>"]
pooled = six[(six.model=="pooled") & (six.term=="AfterZ")].iloc[0]
ban = six[(six.model=="Travel ban") & (six.term=="AfterZ")].iloc[0]
election = six[(six.model=="2016 election") & (six.term=="AfterZ")].iloc[0]
html.insert(2, f"<p><strong>The pooled WPME–ME association holds.</strong> With the broader spellings, the WPME–ME rating gap widens by {pooled.est_expanded:.3f} additional stars after the two events per 10 points of county Trump share (p = {pval(pooled.p_expanded)}, originally {pval(pooled.p_original)}). The election estimate grows to {election.est_expanded:.3f} (p = {pval(election.p_expanded)}). The ban estimate shrinks to {ban.est_expanded:.3f} (p = {pval(ban.p_expanded)}). The data describe associations across counties.</p>")
names = {"rating":"Mean rating","onestar":"One-star share","relative":"Rating relative to the reviewer’s usual rating"}
labels = {"lnn":"Log reviews in the period"}
for g,lab in [("ME","ME"),("WP","WPME")]:
    for t,event in [("E","After election"),("B","After ban")]:
        labels[g+t] = lab+" × "+event
        labels[g+t+"Z"] = lab+" × "+event+" × Trump share"
order = ["MEBZ","MEEZ","WPBZ","WPEZ","MEB","MEE","WPB","WPE","lnn"]
for name,title in names.items():
    d = five[five.model.eq(name)].set_index("term").loc[order].reset_index()
    html.extend(["<h3>"+title+"</h3>",estimates(d,labels),observations(d)])
html.extend(["<h2>Table 6. WPME compared directly with ME</h2>",
             "<p>Each event uses its own five 42-day pre-event periods and first 42 post-event days. The pooled column stacks the two events and interacts both sets of fixed effects with event. Its restaurant-period count includes both event stacks. Its restaurant count counts each establishment once.</p>"])
labels = {"After":"WPME × After","AfterZ":"WPME × After × Trump share","lnn":"Log reviews in the period"}
for event in ["Travel ban","2016 election","pooled"]:
    d = six[six.model.eq(event)].set_index("term").loc[["AfterZ","After","lnn"]].reset_index()
    html.extend(["<h3>"+("Both events" if event=="pooled" else event)+"</h3>", estimates(d,labels),observations(d)])
html.extend(["<h2>Authenticity-related review language</h2>",
             "<p>For each scored review, the 90-term dictionary averages the scores of matched words and rescales the result (word score ÷ 50 − 1). Each restaurant contributes its mean across scored reviews, and each scored restaurant receives equal weight. Reviews without a dictionary match have no score. This all-years descriptive sample includes restaurants outside the event windows.</p>"])
html.append(table([{"Definition":r.definition,"Group":r.group,"Mean score":f"{r.restaurant_mean:.4f}",
                    "Scored restaurants":f"{r.scored_restaurants:,}","Scored reviews":f"{r.scored_reviews:,}"} for r in means.itertuples()]))
html.append("<p>These averages describe review language. The dictionary also picks up descriptions of taste, freshness and service. A claim of equivalent perceived authenticity would require an equivalence margin and a measure that captures that judgment.</p><p>Full-precision downloads: <a href='table5.csv'>Table 5</a> · <a href='table6.csv'>Table 6</a> · <a href='authenticity_means.csv'>Authenticity means</a>.</p></main></html>")
(HERE/"comparison.html").write_text("\n".join(html),encoding="utf-8")
