"""Open question 4 (meeting item 5): Table 4 as a decomposition into WPME and MED.

Usage: python b_table4_decomposition.py   (reads ../frozen only)
Definitions (first Google category, 2021):
  WPME = first category Mediterranean AND at least one review mentions baba ghanoush (as in the paper)
  MED  = first category Mediterranean, no baba ghanoush mention
  ME   = explicit Middle Eastern or national label (me_national; me_original as a check)
Same estimator, controls, state fixed effects and county clustering as 05_label_choice.py (Table 4).

Panel A (decomposition). Sample: ME + all Mediterranean-first restaurants. Three linear probability models:
  y = any Mediterranean first category (WPME or MED), y = WPME, y = MED.
  Because any Mediterranean = WPME + MED, the WPME and MED coefficients add up to the any-Mediterranean coefficient.
Panel B (pairwise). Table 4 as published (WPME vs ME), MED vs ME, and WPME vs MED within Mediterranean-first restaurants.
Writes outputs/table4_decomposition.csv and outputs/table4_decomposition_check.txt
"""
import sys, pathlib
import numpy as np, pandas as pd
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import FROZEN, OUT, ME_LISTS, CONTROLS, Fit, zscore

s = pd.read_csv(FROZEN / "restaurants.csv", dtype={"county_fips": str, "state_fips": str})
s = s.dropna(subset=["trump_share", "n_reviews"] + CONTROLS)
s["med_nobaba"] = s.med_first & ~s.wpme
SETS = [("(1) state FE only", []), ("(2) + population, density", ["log_pop", "log_density"]),
        ("(3) + Middle Eastern ancestry", ["log_pop", "log_density", "mena"]), ("(4) + college, foreign-born", CONTROLS)]
TERMS = ["T", "mena", "log_pop", "log_density", "college", "foreign"]
rows = []


def run(panel, model, d, y, lname, measure):
    d = d.copy()
    d["y"] = d[y].astype(float)
    d["T"] = zscore(d.trump_share, measure)
    for sl, ctr in SETS:
        f = Fit(d, "y", ["T"] + ctr, ["state_fips"], dof_adjust=True)
        for term in ["T"] + ctr:
            rows.append(dict(panel=panel, model=model, me_list=lname, trump_measure=measure, column=sl,
                             term={"T": "Trump share, per 10 pts" if measure == "continuous" else "Trump share above 50%"}.get(term, term),
                             n=len(d), counties=f.G, mean_y=d.y.mean(), n_y1=int(d.y.sum()), **f.lin(**{term: 1})))


for lname, col in ME_LISTS.items():
    me = s[col] & ~s.med_first
    for measure in ["continuous", "majority"]:
        a = s[me | s.med_first]
        run("A decomposition", "any Mediterranean first vs ME", a, "med_first", lname, measure)
        run("A decomposition", "WPME (outcome), sample ME + all Mediterranean", a, "wpme", lname, measure)
        run("A decomposition", "MED (outcome), sample ME + all Mediterranean", a, "med_nobaba", lname, measure)
        run("B pairwise", "WPME vs ME (Table 4 as published)", s[me | s.wpme], "wpme", lname, measure)
        run("B pairwise", "MED vs ME", s[me | s.med_nobaba], "med_nobaba", lname, measure)
        run("B pairwise", "WPME vs MED (within Mediterranean first)", s[s.med_first], "wpme", lname, measure)
r = pd.DataFrame(rows)
r.to_csv(HERE / "outputs" / "table4_decomposition.csv", index=False)

# checks: (i) Table 4 as published reproduces exhibit1; (ii) WPME + MED = any Mediterranean
chk = []
e1 = pd.read_csv(OUT / "exhibit1_label_choice.csv")
pub = r[r.model.eq("WPME vs ME (Table 4 as published)")].assign(controls=lambda x: x.column.str[4:])
m = pub[pub.term.str.startswith("Trump")].merge(e1, on=["me_list", "trump_measure", "controls"])
chk.append("Table 4 as published vs committed exhibit1: Trump est max abs diff %.2e, se %.2e, n %d, over %d rows" % ((m.est - m.trump_est).abs().max(), (m.se - m.trump_se).abs().max(), (m.n_x - m.n_y).abs().max(), len(m)))
m = pub[pub.term.eq("mena")].merge(e1, on=["me_list", "trump_measure", "controls"])
chk.append("Table 4 as published vs committed exhibit1: ancestry est max abs diff %.2e over %d rows" % ((m.est - m.mena_est).abs().max(), len(m)))
A = r[r.panel.str.startswith("A")].pivot_table(index=["me_list", "trump_measure", "column", "term"], columns="model", values="est")
gap = (A["WPME (outcome), sample ME + all Mediterranean"] + A["MED (outcome), sample ME + all Mediterranean"] - A["any Mediterranean first vs ME"]).abs().max()
chk.append("WPME + MED minus any Mediterranean, all coefficients: max abs diff %.2e" % gap)
(HERE / "outputs" / "table4_decomposition_check.txt").write_text("\n".join(chk) + "\n")
print("\n".join(chk))
pd.set_option("display.width", 250)
v = r[r.me_list.eq("national") & r.trump_measure.eq("continuous") & r.term.isin(["Trump share, per 10 pts", "mena"])]
print(v[["panel", "model", "column", "term", "n", "counties", "mean_y", "est", "se", "p"]].round(4).to_string(index=False))
