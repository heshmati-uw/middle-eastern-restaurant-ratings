"""Publication chart from the verified eleven-period model in 21_each_group_over_time.py."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

here = Path(__file__).resolve().parent
out = here/"results"
out.mkdir(exist_ok=True)
d = pd.read_csv(here.parent/"outputs/figure7_data.csv")
plt.rcParams.update({"font.family":"Arial","font.size":10,"pdf.fonttype":42})
fig, axes = plt.subplots(2,1,figsize=(8.2,6.7),sharex=True,sharey=True)
election, ban = pd.Timestamp("2016-11-08"), pd.Timestamp("2017-01-27")
for ax,group,col in zip(axes,["ME","WPME"],["#99422e","#216789"]):
    s = d[d.series.eq(group+" vs American")]
    p = s.loc[s.period.eq("pre-period joint test (p only)"),"p"].item()
    t = s.dropna(subset=["mid"])
    ax.axvspan(pd.Timestamp("2016-04-12"),election,color="#f2f1ee",zorder=0)
    ax.axhline(0,color="#777",lw=.7)
    for day in [election,ban]:
        ax.axvline(day,color="#56515d",ls="--",lw=.9)
    ax.errorbar(pd.to_datetime(t.mid),t.est,yerr=1.96*t.se,color=col,fmt="o-",ms=4,lw=1.4,elinewidth=1,capsize=3)
    ax.set_title(f"{group} relative to American restaurants     ·     Joint pre-election test p = {p:.3f}",loc="left",fontsize=10.5)
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(axis="y",alpha=.16)
    ax.set_ylabel("Rating gradient\n(stars per 10 points)")
axes[0].text(election,.94," Election\n Nov 8",transform=axes[0].get_xaxis_transform(),va="top",fontsize=8)
axes[0].text(ban,.94," Travel ban\n Jan 27",transform=axes[0].get_xaxis_transform(),va="top",fontsize=8)
axes[-1].xaxis.set_major_locator(mdates.MonthLocator(interval=2))
axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b\n%Y"))
fig.subplots_adjust(left=.12,right=.97,top=.86,bottom=.195,hspace=.39)
fig.text(.12,.96,"Restaurant ratings before and after the election and travel ban",weight="bold",fontsize=14)
fig.text(.12,.92,"Association with county Trump vote share across eleven periods",fontsize=11)
fig.text(.12,.075,"Shading covers the five pre-election periods. Each series is centered on its own pre-election average.\nPoints mark period midpoints. Bars show pointwise 95% county-clustered intervals (±1.96 SE).\nRestaurant and county-by-period fixed effects. Each restaurant-period receives equal weight.",fontsize=8,va="center",linespacing=1.5)
for ext in ["png","pdf"]:
    fig.savefig(out/f"appendix_pretrends.{ext}",dpi=220)
