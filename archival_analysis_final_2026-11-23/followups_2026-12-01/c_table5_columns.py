"""Open question 5 (meeting item 6): travel-ban-only and election-only columns for Table 5, and options for column 3.

Usage: python c_table5_columns.py   (reads ../frozen only)
Table 5 (tab:main) is model 2 of REGRESSIONS.md: restaurant-by-42-day-period cells on one timeline (five pre-election periods,
6 weeks after the election = bin 100, 6 weeks after the travel ban = bin 200), restaurant FE, county-by-period FE,
American-first restaurants as the reference group, county-clustered SEs, and (in the Overleaf table) log reviews in the period.
Specifications, each for three outcomes (mean rating; one-star share in %; rating relative to the reviewer's usual):
  joint        both events in one model with separate coefficients (current Table 5; reproduced first)
  ban_only     pre-period + travel-ban window only (election window dropped)
  election_only pre-period + election window only (travel-ban window dropped)
  pooled_post  both windows, one After indicator for either event (option for new column 3)
  joint_average  the average of the two event coefficients from the joint model (option for new column 3)
Each with and without the log-reviews control.
Writes outputs/table5_columns.csv and outputs/table5_reproduction_check.txt
"""
import sys, pathlib
import numpy as np, pandas as pd
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import FROZEN, Fit, absorb, zscore

s = pd.read_csv(FROZEN / "restaurants.csv", dtype={"county_fips": str}).dropna(subset=["trump_share"])
s = s[s.wpme | s.me_national | s.american][["gmap_id", "county_fips", "trump_share", "wpme", "me_national"]]


def cells(path, y):
    c = pd.read_csv(path)
    if y == "one_star_pct":
        c["n"] = c[["n1", "n2", "n3", "n4", "n5"]].sum(axis=1)
        c[y] = 100 * c.n1 / c.n
    elif y == "rel_mean":
        pass
    c = c[c.bin.lt(0) | c.bin.isin([100, 200])].merge(s, on="gmap_id")
    c["cb"] = c.county_fips + "_" + c.bin.astype(str)
    c["logn"] = np.log(c.n)
    z = zscore(c.trump_share, "continuous")
    c["WP"], c["ME"] = c.wpme.astype(float), (c.me_national & ~c.wpme).astype(float)
    for g in ["ME", "WP"]:
        for k, bn in [("E", 100), ("B", 200)]:
            c[g + k] = c[g] * c.bin.eq(bn)
            c[g + k + "Z"] = c[g + k] * z
        c[g + "P"] = c[g] * c.bin.ge(100)
        c[g + "PZ"] = c[g + "P"] * z
    return c


def r2(f, d, y, cols, fes):
    fs = [pd.factorize(d[k])[0] for k in fes]
    yy = absorb(d[y].to_numpy(float), fs)
    X = absorb(d[cols].to_numpy(float), fs)
    ssr = ((yy - X @ f.b) ** 2).sum()
    return 1 - ssr / ((d[y] - d[y].mean()) ** 2).sum()


OUTCOMES = [("mean rating", "timeline_cells.csv.gz", "mean"), ("one-star reviews (%)", "star_cells.csv.gz", "one_star_pct"),
            ("rating relative to reviewer's usual", "leniency_cells.csv.gz", "rel_mean")]
EV = {"E": "election", "B": "travel ban"}
rows = []
for olab, path, y in OUTCOMES:
    c0 = cells(FROZEN / path, y)
    for ctrl in [True, False]:
        extra = ["logn"] if ctrl else []
        specs = {"joint": (c0, ["MEB", "MEBZ", "MEE", "MEEZ", "WPB", "WPBZ", "WPE", "WPEZ"]),
                 "ban_only": (c0[c0.bin.ne(100)], ["MEB", "MEBZ", "WPB", "WPBZ"]),
                 "election_only": (c0[c0.bin.ne(200)], ["MEE", "MEEZ", "WPE", "WPEZ"]),
                 "pooled_post": (c0, ["MEP", "MEPZ", "WPP", "WPPZ"])}
        for spec, (d, cols) in specs.items():
            d = d.dropna(subset=[y])
            f = Fit(d, y, cols + extra, ["gmap_id", "cb"])
            base = dict(outcome=olab, log_reviews_control=ctrl, spec=spec, restaurant_periods=len(d), counties=f.G,
                        n_me=int(d[d.ME.eq(1)].gmap_id.nunique()), n_wpme=int(d[d.WP.eq(1)].gmap_id.nunique()),
                        n_american=int(d[(d.ME + d.WP).eq(0)].gmap_id.nunique()), r2=r2(f, d, y, cols + extra, ["gmap_id", "cb"]))
            for k in cols + extra:
                g = {"ME": "Middle Eastern", "WP": "WPME"}.get(k[:2], "")
                if k == "logn":
                    term = "Reviews in the period (log)"
                else:
                    ev = {"E": "After election", "B": "After travel ban", "P": "After either event"}[k[2]]
                    term = "%s x %s%s" % (g, ev, " x Trump share" if k.endswith("Z") else "")
                rows.append(dict(**base, term=term, **f.lin(**{k: 1})))
            if spec == "joint":
                for g, gl in [("ME", "Middle Eastern"), ("WP", "WPME")]:
                    rows.append(dict(**base | dict(spec="joint_average"), term="%s x average of the two events x Trump share" % gl,
                                     **f.lin(**{g + "EZ": .5, g + "BZ": .5})))
                rows.append(dict(**base | dict(spec="joint_average"), term="WPME minus Middle Eastern, average x Trump share",
                                 **f.lin(WPEZ=.5, WPBZ=.5, MEEZ=-.5, MEBZ=-.5)))
            if spec == "pooled_post":
                rows.append(dict(**base, term="WPME minus Middle Eastern x After either event x Trump share", **f.lin(WPPZ=1, MEPZ=-1)))
r = pd.DataFrame(rows)
r.to_csv(HERE / "outputs" / "table5_columns.csv", index=False)

# reproduction check against the Overleaf Table 5 (tab:main, read 2026-12-01) and the committed exhibit3_which_group_moves.csv
TAB = {("mean rating", "Middle Eastern x After travel ban x Trump share"): (-0.035, 0.014), ("mean rating", "Middle Eastern x After election x Trump share"): (-0.019, 0.014),
       ("mean rating", "WPME x After travel ban x Trump share"): (-0.008, 0.015), ("mean rating", "WPME x After election x Trump share"): (0.019, 0.017),
       ("mean rating", "Middle Eastern x After travel ban"): (-0.037, 0.025), ("mean rating", "Middle Eastern x After election"): (-0.041, 0.025),
       ("mean rating", "WPME x After travel ban"): (-0.035, 0.020), ("mean rating", "WPME x After election"): (-0.057, 0.024),
       ("mean rating", "Reviews in the period (log)"): (-0.003, 0.005),
       ("one-star reviews (%)", "Middle Eastern x After travel ban x Trump share"): (0.662, 0.275), ("one-star reviews (%)", "Middle Eastern x After election x Trump share"): (0.822, 0.333),
       ("one-star reviews (%)", "Reviews in the period (log)"): (0.142, 0.105),
       ("rating relative to reviewer's usual", "Middle Eastern x After travel ban x Trump share"): (-0.038, 0.014),
       ("rating relative to reviewer's usual", "WPME x After travel ban x Trump share"): (-0.026, 0.015),
       ("rating relative to reviewer's usual", "Reviews in the period (log)"): (-0.008, 0.004)}
lines = []
for ctrl in [True, False]:
    j = r[r.spec.eq("joint") & r.log_reviews_control.eq(ctrl)].set_index(["outcome", "term"])
    worst = max(abs(round(j.loc[k, "est"], 3) - v[0]) for k, v in TAB.items() if k in j.index)
    worst_se = max(abs(round(j.loc[k, "se"], 3) - v[1]) for k, v in TAB.items() if k in j.index)
    lines.append("log-reviews control=%s: largest gap to Overleaf Table 5 after rounding to 3 decimals: est %.3f, se %.3f (over %d cells)" % (ctrl, worst, worst_se, sum(k in j.index for k in TAB)))
    lines.append("   N and R2: " + "; ".join("%s N=%d R2=%.3f" % (o, g.restaurant_periods.iloc[0], g.r2.iloc[0]) for o, g in r[r.spec.eq("joint") & r.log_reviews_control.eq(ctrl)].groupby("outcome")))
w = pd.read_csv(HERE.parent / "outputs" / "exhibit3_which_group_moves.csv").query("me_list == 'national'").set_index("quantity")
j = r[r.spec.eq("joint") & ~r.log_reviews_control & r.outcome.eq("mean rating")].set_index("term")
pairs = [("ME vs American: after travel ban, per 10 pts", "Middle Eastern x After travel ban x Trump share"), ("ME vs American: after election, per 10 pts", "Middle Eastern x After election x Trump share"),
         ("WPME vs American: after travel ban, per 10 pts", "WPME x After travel ban x Trump share"), ("WPME vs American: after election, per 10 pts", "WPME x After election x Trump share")]
lines.append("no control vs committed exhibit3_which_group_moves.csv: max abs diff est %.2e, se %.2e" % (max(abs(w.loc[a, "est"] - j.loc[b, "est"]) for a, b in pairs), max(abs(w.loc[a, "se"] - j.loc[b, "se"]) for a, b in pairs)))
(HERE / "outputs" / "table5_reproduction_check.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
pd.set_option("display.width", 250)
v = r[r.log_reviews_control & r.outcome.eq("mean rating") & r.term.str.contains("Trump")]
print(v[["spec", "term", "restaurant_periods", "est", "se", "p"]].round(4).to_string(index=False))
