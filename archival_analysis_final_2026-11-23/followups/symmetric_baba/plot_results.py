"""Show the WPME–ME contrast before and after requiring baba in both groups."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import pandas as pd

HERE = Path(__file__).resolve().parent
INK = "#1B2932"
MUTED = "#566872"
BLUE = "#166C8D"
GRID = "#DFE7EA"


def run():
    result = pd.read_csv(HERE / "results.csv")
    pop = pd.read_csv(HERE / "population.csv").set_index("group")
    joint = result[result.model.eq("rating") & result.term.str.startswith("WPME minus ME")].copy()
    joint["event"] = joint.term.str.split(" | ", regex=False).str[-1]
    event_specific = result[result.term.eq("AfterZ")].rename(columns={"model": "event"})
    rows = [
        (joint, ["2016 election", "Travel ban"], "A   Common pre-election baseline", "Table 5"),
        (event_specific, ["2016 election", "Travel ban", "pooled"], "B   Event-specific baselines", "Table 6"),
    ]
    specs = [
        ("original_food_screen", "Baba mention required for WPME", MUTED, "o", .13),
        ("both_groups_baba", "Baba mention required for both groups", BLUE, "s", -.13),
    ]
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "DejaVu Sans"],
                         "font.size": 11, "text.color": INK, "axes.labelcolor": INK})
    fig = plt.figure(figsize=(13.5, 5.6), facecolor="white")
    panels = fig.add_gridspec(1, 2, left=.14, right=.97, bottom=.25, top=.65, wspace=.56)
    joint_limits = pd.concat([joint, event_specific])
    low, high = min(0, joint_limits.low.min()), max(0, joint_limits.high.max())
    pad = .09 * (high - low)
    for i, (data, event_names, title, label) in enumerate(rows):
        slots = panels[i].subgridspec(1, 2, width_ratios=[5.2, 1.2], wspace=.10)
        ax = fig.add_subplot(slots[0])
        pvalues = fig.add_subplot(slots[1], sharey=ax)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=GRID, linewidth=.8)
        ax.axvline(0, color=MUTED, linestyle=(0, (4, 3)), linewidth=1)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(axis="both", length=0, pad=8)
        ax.set_xlim(low - pad, high + pad)
        ax.xaxis.set_major_locator(plt.MaxNLocator(5))
        ax.set_xlabel("WPME minus ME rating change (stars)")
        ax.set_title(title, loc="left", fontsize=13, weight="semibold", pad=23)
        positions = list(reversed(range(len(event_names))))
        ax.set_yticks(positions, ["Both events pooled" if e == "pooled" else e for e in event_names])
        ax.set_ylim(-.5, len(event_names) - .5)
        pvalues.axis("off")
        pvalues.text(0, 1.015, "p value", transform=pvalues.transAxes, fontsize=10, weight="semibold")
        for y, event in zip(positions, event_names):
            for key, _, color, marker, offset in specs:
                r = data.loc[data.event.eq(event) & data["sample"].eq(key)].iloc[0]
                ax.errorbar(r.est, y + offset, xerr=[[r.est - r.low], [r.high - r.est]],
                            marker=marker, markersize=5.5, color=color, capsize=3, elinewidth=1.5)
                pvalues.text(0, y + offset, f"{r.p:.4f}", transform=pvalues.get_yaxis_transform(),
                             color=color, va="center")
        ax.text(0, 1.015, label, transform=ax.transAxes, color=MUTED, fontsize=10)
    fig.text(.04, .93, "What changes when both groups have baba ghanoush reviews?", fontsize=20, weight="bold")
    fig.text(.04, .867, "Election and travel-ban rating comparisons by county Trump vote share", fontsize=12, color=MUTED)
    handles = [Line2D([], [], marker=m, color=c, linestyle="none", label=l) for _, l, c, m, _ in specs]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(.034, .827), ncol=2, frameon=False)
    fig.text(.04, .105, "Estimates are per 10 percentage points higher county Trump vote share. Bars show 95% county-clustered confidence intervals.",
             color=MUTED, fontsize=10)
    fig.text(.04, .059,
             f"National restaurant counts under the shared screen: {pop.loc['WPME', 'symmetric_rule']:,} WPME and "
             f"{pop.loc['ME', 'symmetric_rule']:,} ME. Each post-event window is six weeks.", color=MUTED, fontsize=10)
    fig.savefig(HERE / "symmetric_baba_events.png", dpi=180, facecolor="white")


if __name__ == "__main__":
    run()
