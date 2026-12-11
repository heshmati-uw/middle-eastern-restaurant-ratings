"""Raw-file items of PLAN.md (B1, B3, C2, C3, D3, D4, D5 partial, G1-G4, I1, J2, J4, K1, K2, K3).

Usage: python3 -I code/raw/raw_runs.py PRIVATE_DIR
PRIVATE_DIR holds restaurants.pkl and reviews.pkl from build_private_tables.py (outside the repo).
Writes aggregate CSVs to results/raw/. No review text, reviewer IDs, business names or business IDs
are written. Main specification throughout is the December 8 model,
change ~ WPME + Trump10 + WPME x Trump10 + change in log review count, county-clustered CR1.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from common import OUT, contrast, county_covariates, ols_cluster, table, vote_shares  # noqa

PRIV = Path(sys.argv[1])
RES = OUT / "raw"
RES.mkdir(exist_ok=True)
DAY = 86_400_000
def utc(s):
    return int(pd.Timestamp(s, tz="UTC").value // 10**6)
ELECTION, BAN = utc("2016-11-08"), utc("2017-01-27")
HALF, BAN_OFF = 122 * DAY, BAN - ELECTION

rest = pd.read_pickle(PRIV / "restaurants.pkl")
rev = pd.read_pickle(PRIV / "reviews.pkl")
stars = rev.drop_duplicates(["gmap_id", "time", "rating"])[["gmap_id", "time", "rating"]]
share = vote_shares()
rest["county_int"] = pd.to_numeric(rest.county, errors="coerce")
rest["share"] = rest.county_int.map(share)
rest["vote10"] = (rest.share - 0.4) * 10
rest["grp"] = rest.group.replace({"Other MED": "MED"})
saved = {}


def save(name, df):
    df.to_csv(RES / f"{name}.csv", index=False)
    saved[name] = df


def window_pairs(ids, center=ELECTION, coverage="full", data=None):
    """Restaurant pre/post stats in 122-day windows around center, with the Dec 8 coverage rule shifted."""
    s = stars if data is None else data
    s = s[s.gmap_id.isin(ids) & s.time.between(center - HALF, center + HALF - 1)]
    if coverage == "full":
        c = s[s.time.ge(center - 28 * DAY) & s.time.lt(center + BAN_OFF + 42 * DAY)]
        per = np.where(c.time >= center + BAN_OFF, 2, np.where(c.time >= center, 1, 0))
        seen = pd.Series(per, index=c.index).groupby(c.gmap_id).nunique()
        s = s[s.gmap_id.isin(seen.index[seen.eq(3)])]
    side = np.where(s.time >= center, "post", "pre")
    g = s.assign(side=side, one=s.rating.eq(1), five=s.rating.eq(5)).groupby(["gmap_id", "side"])
    a = g.agg(mean=("rating", "mean"), n=("rating", "size"), one=("one", "mean"), five=("five", "mean"),
              sd=("rating", lambda x: x.std(ddof=0)))
    for k in (2, 3, 4):
        a[f"s{k}"] = g.rating.apply(lambda x, k=k: (x == k).mean())
    a = a.unstack("side").dropna()
    a.columns = [f"{x}_{y}" for x, y in a.columns]
    return a


def frame(p, groups=("ME", "WPME")):
    d = p.join(rest[["grp", "county_int", "share", "vote10", "med_first"]], how="inner")
    d = d[d.grp.isin(groups) & d.share.notna()].copy() if groups else d[d.share.notna()].copy()
    d["county"] = d.county_int.astype(int)
    d["change"] = d.mean_post - d.mean_pre
    d["dlog_n"] = np.log(d.n_post) - np.log(d.n_pre)
    d["wpme"] = (d.grp == "WPME").astype(float)
    return d


def main_fit(d, y="change", treat="wpme", extra=None, w=None, label=None):
    cols = [np.ones(len(d)), d[treat], d.vote10, d[treat] * d.vote10, d.dlog_n]
    names = ["Intercept", "WPME at 40%", "Trump10 (ME slope)", "WPME x Trump10", "Change in log review count"]
    for nm, col in (extra or {}).items():
        cols.append(col); names.append(nm)
    X, yy = np.column_stack(cols), d[y].to_numpy(float)
    if w is not None:
        sw = np.sqrt(np.asarray(w, float)); X, yy = X * sw[:, None], yy * sw
    f = ols_cluster(yy, X, d.county, names)
    t = table(f)
    if label:
        t.insert(0, "model", label)
    return f, t


# ---------- Check. Raw-file pairs reproduce the December 8 estimate ----------
cohort = rest.index[rest.grp.isin(["ME", "WPME", "MED"]) & rest.county.notna()]
base = frame(window_pairs(cohort))
f0, t0 = main_fit(base, label="December 8 main model rebuilt from raw files")
row = t0[t0.term == "WPME x Trump10"].iloc[0]
assert abs(row.estimate - 0.0277) < 5e-4 and len(base) == 1741, (row.estimate, len(base))
save("R00_rebuild_check", t0)
print("Rebuild check", round(row.estimate, 4), round(row.p, 3), len(base), base.county.nunique())


def pick(t, terms=("WPME x Trump10", "Trump10 (ME slope)")):
    return t[t.term.isin(terms)]


# ---------- B1. No dish requirement ----------
any_dip = rest.filter(like="first_").drop(columns=["first_hummus", "first_zaalouk", "first_text_time"], errors="ignore").notna().any(axis=1)
rest["dish"] = any_dip.astype(float)
elig = rest.index[rest.county.notna()]
b = frame(window_pairs(elig), groups=None)
b["wpme"] = b.med_first.astype(float)  # Mediterranean-first versus Middle Eastern or country-first
b = b.join(rest.dish)
rows = [main_fit(b, label="B1 all eligible listings, Mediterranean-first vs ME-first")[1]]
ex = {"Dish": b.dish, "Dish x MedFirst": b.dish * b.wpme, "Dish x Trump10": b.dish * b.vote10,
      "Dish x MedFirst x Trump10": b.dish * b.wpme * b.vote10}
fb, tb = main_fit(b, extra=ex, label="B1 with dish-mention moderator")
rows.append(tb)
rows.append(pd.DataFrame([dict(model="B1 with dish-mention moderator", **contrast(fb, {"WPME x Trump10": 1, "Dish x MedFirst x Trump10": 1}, "MedFirst x Trump10 among dish-mentioning"))]))
for flag, lab in ((0, "no dish mention"), (1, "dish mention")):
    rows.append(main_fit(b[b.dish == flag], label=f"B1 subsample, {lab}")[1])
save("B1_no_dish_requirement", pd.concat(rows, ignore_index=True))
save("B1_counts", b.groupby(["wpme", "dish"]).agg(restaurants=("change", "size"), counties=("county", "nunique")).reset_index()
     .rename(columns={"wpme": "med_first"}))

# ---------- B3. Looser coverage and inverse-probability weights ----------
two = rest.index[rest.grp.isin(["ME", "WPME"]) & rest.county.notna()]
loose = frame(window_pairs(two, coverage="loose"))
full_ids = set(base.index)
loose["full"] = loose.index.isin(full_ids).astype(float)
rows = [main_fit(loose, label="B3 at least one rating before and after")[1]]
# logistic model of meeting the full rule (Newton steps)
Z = np.column_stack([np.ones(len(loose)), loose.wpme, loose.vote10, loose.wpme * loose.vote10,
                     np.log(loose.n_pre), np.log(loose.n_post), loose.mean_pre])
yv, beta = loose.full.to_numpy(), np.zeros(Z.shape[1])
for _ in range(50):
    pr = 1 / (1 + np.exp(-Z @ beta))
    step = np.linalg.solve(Z.T @ (Z * (pr * (1 - pr))[:, None]), Z.T @ (yv - pr))
    beta += step
    if np.abs(step).max() < 1e-10:
        break
loose["p_full"] = 1 / (1 + np.exp(-Z @ beta))
fw = loose[loose.full == 1]
rows.append(main_fit(fw, w=1 / fw.p_full, label="B3 full-rule sample weighted by 1/P(meet rule)")[1])
save("B3_looser_coverage", pd.concat(rows, ignore_index=True))
save("B3_counts", pd.DataFrame([dict(sample="at least one before and after", restaurants=len(loose), meet_full_rule=int(loose.full.sum()),
                                     p_full_min=loose.p_full.min(), p_full_max=loose.p_full.max())]))

# ---------- C2 and C3. Tails, dispersion and each star level ----------
rows = []
for col, lab in (("one", "Share of one-star ratings"), ("five", "Share of five-star ratings"), ("sd", "Within-restaurant SD"),
                 ("s2", "Share of two-star ratings"), ("s3", "Share of three-star ratings"), ("s4", "Share of four-star ratings")):
    base[f"d_{col}"] = base[f"{col}_post"] - base[f"{col}_pre"]
    rows.append(main_fit(base, y=f"d_{col}", label=lab)[1])
save("C2_C3_distribution", pd.concat(rows, ignore_index=True))
desc = base.groupby("grp")[[f"{c}_{s}" for c in ("one", "five", "sd") for s in ("pre", "post")]].mean().reset_index()
save("C2_descriptives", desc)
print("B1 B3 C2 done", flush=True)

# ---------- Review-level frame for the three-group cohort in the two windows ----------
coh3 = frame(window_pairs(cohort), groups=("ME", "WPME", "MED"))
rw = rev[rev.gmap_id.isin(coh3.index) & rev.time.between(ELECTION - HALF, ELECTION + HALF - 1)].copy()
rw = rw.join(rest[["grp", "county_int", "vote10"]], on="gmap_id")
rw["post"] = (rw.time >= ELECTION).astype(float)
rw["county"] = rw.county_int.astype(int)
low = rw.text.fillna("").str.casefold()

# ---------- D3. Dish content ----------
DISTINCT = re.compile(r"\b(?:baba\s*(?:g|gh)a?n[ou]{1,2}[sj]h?|babaganoush|baba ganoush|mutabb?al|moutabb?al|kashk|mirza|borani|zaalou?k|kibb?eh?|kibbi|fatt?oush|tabb?oul[ei]h?|tabouli|labneh|lebneh|manak[ie]e?sh|za'?atar|ful medames|foul|koobideh|kubideh|tahdig|ghormeh|fesenjan|joojeh|barg|sabzi|shirazi|mujadd?ar[ae]h?|mansaf|maqluba|makloubeh|shish\s*tawook|tawook|sumac|muhammara|halloumi|kunafa|knafeh|kanafeh|baklava|zhug|sahlab|koshari|tagine|harira|bastilla|pastilla)\b")
FAMILIAR = re.compile(r"\b(?:h[ou]{1,2}m+[ou]?s|falafel|gyros?|pita|kebabs?|kabobs?|kababs?|shawarma|schwarma)\b")
rw["dish_class"] = np.where(low.str.contains(DISTINCT), "distinctive", np.where(low.str.contains(FAMILIAR), "familiar only", "none or no text"))
rw.loc[rw.text.isna(), "dish_class"] = "none or no text"
rw["red"] = np.where(rw.vote10 > 1, "Trump > 50%", "Trump <= 50%")
d3 = rw.groupby(["grp", "red", "post", "dish_class"]).rating.agg(["mean", "size"]).reset_index()
d3["share_of_cell"] = d3["size"] / d3.groupby(["grp", "red", "post"])["size"].transform("sum")
save("D3_dish_content", d3)

# ---------- D4. Identity and political language (dictionary pass only) ----------
IDENT = re.compile(r"\b(?:muslims?|islam(?:ic)?|mosque|hijab|sharia|immigra\w*|refugees?|terroris\w*|isis|jihad\w*|trump|maga|travel ban|muslim ban|deport\w*|politic\w*|election|president|racis\w*|bigot\w*|xenophob\w*|america first|go back to)\b")
rw["identity_term"] = low.str.contains(IDENT)
d4 = rw[rw.text.notna()].groupby(["grp", "red", "post"]).agg(text_reviews=("identity_term", "size"), with_term=("identity_term", "sum"),
                                                               mean_rating_with_term=("rating", lambda s: np.nan)).reset_index()
m = rw[rw.text.notna() & rw.identity_term].groupby(["grp", "red", "post"]).rating.mean()
d4["mean_rating_with_term"] = d4.set_index(["grp", "red", "post"]).index.map(m)
d4["share_with_term"] = d4.with_term / d4.text_reviews
save("D4_identity_language", d4)

# ---------- D5 (part). One-star reviews without text ----------
one = rw[rw.rating == 1]
d5 = one.assign(no_text=one.text.isna()).groupby(["grp", "red", "post"]).agg(one_star=("no_text", "size"), share_no_text=("no_text", "mean")).reset_index()
save("D5_one_star_no_text", d5)

# ---------- J4. Owner responses ----------
resp = rw.groupby(["gmap_id", "post"]).has_resp.mean().unstack().dropna()
j4 = coh3.join(resp.rename(columns={0.0: "resp_pre", 1.0: "resp_post"}))
j4["d_resp"] = j4.resp_post - j4.resp_pre
save("J4_owner_responses", pd.concat([main_fit(j4[j4.grp.isin(["ME", "WPME"])], y="d_resp", label="Change in share of reviews with an owner reply")[1]]))
save("J4_descriptives", rw.groupby(["grp", "post"]).has_resp.mean().reset_index())
print("D3 D4 D5 J4 done", flush=True)

# ---------- G1 to G4. Names, secondary categories, offerings, ban-country labels ----------
CUE = re.compile(r"\b(?:middle\s+eastern|north\s+african|persian|iranian|iraqi|syrian|yemeni|yemenite|libyan|somali|somalian|sudanese|lebanese|egyptian|moroccan|afghan|afghani|armenian|palestinian|jordanian|kuwaiti|qatari|bahraini|omani|turkish|arabian|arabic|beirut|tehran|shiraz|isfahan|persepolis|damascus|aleppo|baghdad|cairo|marrakech|casablanca|fez|kabul|yerevan|jerusalem|byblos|phoenicia|sahara|babylon|shahrzad|sultan)\b", re.I)
GREEK = re.compile(r"\b(?:mediterranean|greek|greece|gyros?|aegean|athens|santorini|mykonos|opa|zorba|olive|souvlaki|taverna|hellas|hellenic|cyprus|cypriot|crete|sparta|acropolis|apollo)\b", re.I)
SECOND = re.compile(r"(?:middle eastern|north african|persian|iranian|iraqi|syrian|yemenite|lebanese|egyptian|moroccan|afghani|armenian|palestinian|jordanian|kuwaiti|qatari|bahraini|omani|turkish|israeli) restaurant", re.I)
nm = rest.name.fillna("")
rest["name_me"] = nm.str.contains(CUE).astype(float)
rest["name_med"] = (~nm.str.contains(CUE) & nm.str.contains(GREEK)).astype(float)
cats = rest.all_categories.fillna("[]").map(lambda s: __import__("json").loads(s))
rest["second_me"] = cats.map(lambda c: any(SECOND.fullmatch(x.strip()) for x in c[1:])).astype(float)
BANNED = re.compile(r"^(?:persian|iranian|syrian|yemenite|libyan|somali|sudanese|iraqi) restaurant$", re.I)
rest["ban_label"] = rest.primary_category.fillna("").str.contains(BANNED).astype(float)
for c in ("alcohol", "halal", "has_offerings"):
    rest[c] = rest[c].astype(float)
g = base.join(rest[["name_me", "name_med", "second_me", "ban_label", "alcohol", "halal", "has_offerings"]])
rows, counts = [], []


def moderated(d, flag, label):
    ex = {flag: d[flag], f"{flag} x WPME": d[flag] * d.wpme, f"{flag} x Trump10": d[flag] * d.vote10,
          f"{flag} x WPME x Trump10": d[flag] * d.wpme * d.vote10}
    f, t = main_fit(d, extra=ex, label=label)
    t = pd.concat([t, pd.DataFrame([dict(model=label, **contrast(f, {"WPME x Trump10": 1, f"{flag} x WPME x Trump10": 1}, f"WPME x Trump10 when {flag}=1"))])])
    return t


# G1. WPME split by name: does a WPME restaurant with a Middle Eastern name move like ME?
g["wpme_me_name"] = g.wpme * g.name_me
f, t = main_fit(g, extra={"WPME with ME name": g.wpme_me_name, "WPME with ME name x Trump10": g.wpme_me_name * g.vote10},
                label="G1 WPME split by Middle Eastern name")
rows.append(t)
rows.append(pd.DataFrame([dict(model="G1 WPME split by Middle Eastern name",
                               **contrast(f, {"WPME x Trump10": 1, "WPME with ME name x Trump10": 1}, "WPME with ME name, slope gap vs ME"))]))
counts.append(g.groupby(["grp", "name_me", "name_med"]).size().rename("restaurants").reset_index().assign(item="G1 name"))
# G2. WPME with a Middle Eastern or national secondary category
g["wpme_second"] = g.wpme * g.second_me
f, t = main_fit(g, extra={"WPME with ME secondary category": g.wpme_second,
                          "WPME with ME secondary category x Trump10": g.wpme_second * g.vote10},
                label="G2 WPME split by secondary category")
rows.append(t)
rows.append(pd.DataFrame([dict(model="G2 WPME split by secondary category",
                               **contrast(f, {"WPME x Trump10": 1, "WPME with ME secondary category x Trump10": 1}, "WPME with ME secondary category, slope gap vs ME"))]))
counts.append(g.groupby(["grp", "second_me"]).size().rename("restaurants").reset_index().assign(item="G2 secondary category"))
# G3. Alcohol and halal flags
for flag in ("alcohol", "halal"):
    rows.append(moderated(g, flag, f"G3 {flag} flag"))
    counts.append(g.groupby(["grp", flag]).size().rename("restaurants").reset_index().assign(item=f"G3 {flag}"))
# G4. Ban-country labels within ME
me = g[g.grp == "ME"].copy()
X = np.column_stack([np.ones(len(me)), me.ban_label, me.vote10, me.ban_label * me.vote10, me.dlog_n])
rows.append(table(ols_cluster(me.change, X, me.county, ["Intercept", "Ban-country label", "Trump10 (other ME)",
                                                         "Ban-country label x Trump10", "Change in log review count"])).assign(model="G4 within ME"))
counts.append(me.groupby("ban_label").size().rename("restaurants").reset_index().assign(item="G4 ban label", grp="ME"))
save("G1_G4_positioning_signals", pd.concat(rows, ignore_index=True))
save("G_counts", pd.concat(counts, ignore_index=True))
print("G done", flush=True)

# ---------- I1. Review-level returns to authenticity language ----------
import json as _json
from common import DEC08  # noqa
weights = {k.lower(): v for k, v in _json.loads((DEC08 / "reference/followups/authenticity_dictionary.json").read_text(encoding="utf-8")).items()}
terms = re.compile(r"\b(?:" + "|".join(re.escape(t).replace(r"\ ", r"\s+") for t in weights) + r")\b")
def score(txt):
    if not isinstance(txt, str):
        return np.nan
    words = txt.lower().replace("‑", "-").replace("‐", "-")
    m = [" ".join(x.group().split()) for x in terms.finditer(words)]
    return sum(weights[x] for x in m) / (50 * len(m)) - 1 if m else np.nan
rw["auth"] = rw.text.map(score)
sc = rw[rw.auth.notna()].copy()
codes = {gid: i for i, gid in enumerate(sc.gmap_id.unique())}
sc["rid"] = sc.gmap_id.map(codes)
rows = []
for grp in ("ME", "WPME", "MED"):
    s = sc[sc.grp == grp]
    X = np.column_stack([s.auth, s.post, s.auth * s.post, s.post * s.vote10, s.auth * s.vote10, s.auth * s.post * s.vote10])
    f = ols_cluster(s.rating, X, s.county, ["Authenticity score", "Post", "Score x Post", "Post x Trump10",
                                            "Score x Trump10", "Score x Post x Trump10"], fe=s.rid)
    rows.append(table(f).assign(model=f"I1 {grp}, restaurant fixed effects", reviews=len(s)))
save("I1_review_level_authenticity", pd.concat(rows, ignore_index=True))

# ---------- J2. Exit ----------
MAR20, MAR19 = utc("2020-03-01"), utc("2019-03-01")
last = rev[rev.time < MAR20].groupby("gmap_id").time.max()
j = coh3.join(last.rename("last")).join(rest.state)
j["exit_proxy"] = (j["last"] < MAR19).astype(float)
j["closed_snapshot"] = j.state.fillna("").str.contains("Permanently closed").astype(float)
rows = []
for y, lab in (("exit_proxy", "No review in the year before March 2020"), ("closed_snapshot", "Listed as permanently closed in the 2021 snapshot")):
    dd = j[j.grp.isin(["ME", "WPME"])]
    X = np.column_stack([np.ones(len(dd)), dd.wpme, dd.vote10, dd.wpme * dd.vote10])
    rows.append(table(ols_cluster(dd[y], X, dd.county, ["Intercept", "WPME at 40%", "Trump10 (ME slope)", "WPME x Trump10"])).assign(model=lab))
save("J2_exit", pd.concat(rows, ignore_index=True))
save("J2_descriptives", j.groupby("grp")[["exit_proxy", "closed_snapshot"]].mean().reset_index())

# ---------- K3. Market size and competition ----------
cov = county_covariates()
cnt = rest[rest.county.notna()].groupby("county_int").size()
k = base.join(cov[["log_pop"]], on="county").copy()
k["log_count"] = np.log(k.county.map(cnt))
k = k.dropna(subset=["log_pop", "log_count"])
for c in ("log_pop", "log_count"):
    k[c] = k[c] - k[c].mean()
ex = {"Log population (centered)": k.log_pop, "WPME x log population": k.wpme * k.log_pop,
      "Log count of ME and Mediterranean listings (centered)": k.log_count, "WPME x log count": k.wpme * k.log_count}
save("K3_market_size", main_fit(k, extra=ex, label="K3 market size and competition")[1])

# ---------- K1. Calendar placebo and K2. Date permutation ----------
def at(center):
    d = frame(window_pairs(two, center=center))
    if len(d) < 200 or d.wpme.nunique() < 2:
        return None
    t = main_fit(d)[1].set_index("term").loc["WPME x Trump10"]
    return dict(center=pd.Timestamp(center, unit="ms").date().isoformat(), estimate=t.estimate, se=t.se, p=t.p,
                n=int(t.n), counties=int(t.counties))
rows = [r for r in (at(utc(d)) for d in ("2015-11-08", "2017-11-08", "2018-11-08")) if r]
save("K1_calendar_placebo", pd.DataFrame(rows))
centers = [c for c in pd.date_range("2013-03-01", "2019-07-01", freq="14D")
           if abs(int(c.value // 10**6) - ELECTION) >= 2 * HALF]
perm = pd.DataFrame([r for r in (at(int(c.value // 10**6)) for c in centers) if r])
actual = 0.0277
perm["abs_ge_actual"] = perm.estimate.abs() >= actual
save("K2_date_permutation", perm)
save("K2_summary", pd.DataFrame([dict(min_restaurants=lo, placebo_dates=len(q), first_date=q.center.min(), last_date=q.center.max(),
                                      share_abs_ge_actual=q.abs_ge_actual.mean(), share_ge_actual=(q.estimate >= actual).mean(),
                                      mean_estimate=q.estimate.mean(), sd_estimate=q.estimate.std())
                                 for lo in (0, 1000) for q in [perm[perm.n >= lo]]]))
print("I1 J2 K done", flush=True)
