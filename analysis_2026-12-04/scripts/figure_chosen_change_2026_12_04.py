"""Figure and table for the chosen change comparison: Nov 8, 2016 to Mar 9, 2017 against the 122 days before the election."""
import math
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import hybrid_any_year_baba_split_2026_12_04 as h
import change_for_chosen_levels_spec_2026_12_04 as c

captured = {}
original = c.change
def keep(d):
    captured[len(captured)] = d.copy(); return original(d)
c.change = keep
c.PRES = {k: v for k, v in c.PRES.items() if k.startswith("122")}; c.POSTS = {k: v for k, v in c.POSTS.items() if k.startswith("C")}
c.main(save=False)
d = captured[0]; d.reset_index(drop=True).to_csv(c.OUT + "chosen_change_restaurant_rows_no_ids.csv", index=False)
X = d[["WP", "WPZ", "dlnn"]].to_numpy(float); y = d.dy.to_numpy(float); g = d.county_fips.to_numpy()
X = X - pd.DataFrame(X).groupby(g).transform("mean").to_numpy(); y = y - pd.Series(y).groupby(g).transform("mean").to_numpy()
bread = np.linalg.inv(X.T @ X); b = bread @ X.T @ y; u = y - X @ b
S = pd.DataFrame(X * u[:, None]).groupby(g).sum().to_numpy(); G = S.shape[0]; V = bread @ (S.T @ S) @ bread * G / (G - 1); crit = h.t_crit(G - 1)
share = d.trump_share.to_numpy() * 100
print("restaurants", len(d), "counties", G, "| county share range", share.min().round(1), share.max().round(1), "| 5th-95th pct", np.percentile(share, [5, 95]).round(1), "| restaurants above 50%:", int((share > 50).sum()), "| above 60%:", int((share > 60).sum()))
rows = []
for s in (10, 20, 30, 40, 50, 60, 70):
    a = np.array([1, (s - 40) / 10, 0]); est = a @ b; se = math.sqrt(a @ V @ a); rows.append(dict(trump_share=s, change_in_gap=est, se=se, p=h.t_p(est / se, G - 1), low=est - crit * se, high=est + crit * se))
t = pd.DataFrame(rows); t.to_csv(c.OUT + "chosen_change_fitted_by_trump_share.csv", index=False); print(t.round(4).to_string(index=False))
xs = np.linspace(max(5, share.min()), min(75, share.max()), 200); A = np.column_stack([np.ones_like(xs), (xs - 40) / 10, np.zeros_like(xs)])
est = A @ b; se = np.sqrt(np.einsum("ij,jk,ik->i", A, V, A))
fig, ax = plt.subplots(figsize=(6.4, 4.3))
ax.axhline(0, color="#555555", linewidth=.8)
ax.fill_between(xs, est - crit * se, est + crit * se, color="#1f5fa8", alpha=.15, linewidth=0)
ax.plot(xs, est, color="#1f5fa8", linewidth=2)
counts, edges = np.histogram(share, bins=np.arange(5, 80, 2.5)); base = ax.get_ylim()[0]
ax.bar(edges[:-1], counts / counts.max() * 0.06, width=2.5, bottom=base, align="edge", color="#999999", alpha=.5, linewidth=0)
ax.set_xlabel("2016 county Trump vote share (%)"); ax.set_ylabel("Change in WPME–ME rating gap (stars)")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig(c.OUT + "figure1_change_in_gap_chosen_spec.png", dpi=300)
