"""Render the nested election regressions as a paste-ready figure and HTML report."""
import argparse
import base64
from html import escape
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import pandas as pd

HERE = Path(__file__).resolve().parent
TITLE = "WPME and ME ratings after the 2016 election"
TERM = "WPME × Post-election × Trump vote share"
OUTCOME = "Outcome  ·  Mean star rating per restaurant-block"
BUILD_HEADERS = ["Pooled OLS", "Restaurant FE", "+ County × block FE", "Full model"]
BUILD_CONTROLS = [
    "Controls. The Controls row indicates log review count in each restaurant-block. All models include",
    "WPME × Post-election. Other lower-order terms enter directly or are absorbed by fixed effects.",
]
WINDOW_CONTROLS = [
    "Controls. Both models include log review count in each restaurant-block and WPME × Post-election.",
    "The fixed effects absorb the other lower-order terms.",
]
INFERENCE = [
    "Trump vote share is centered at 40% and scaled per 10 percentage points. Standard errors in",
    "parentheses and 95% confidence intervals are clustered by county. Each observed block gets equal weight.",
    "Markers use two-sided tests. + p < .10, * p < .05, ** p < .01, *** p < .001.",
]


def significance(p):
    stars = "*" * sum(p < threshold for threshold in (.05, .01, .001))
    return stars or ("+" if p < .10 else "")


def table_rows(results):
    return [
        (TERM, [f"{est:+.3f}{significance(p)}" for est, p in zip(results.est, results.p)], "term"),
        ("County-clustered SE", [f"({x:.3f})" for x in results.se], "se"),
        ("95% CI", [f"{a:+.3f} to {b:+.3f}" for a, b in zip(results.low, results.high)], ""),
        ("p value", ["<0.0001" if x < 0.0001 else f"{x:.4f}" for x in results.p], ""),
        ("Controls", ["Yes" if x else "No" for x in results.controls], "divider"),
        ("Restaurant FE", ["Yes" if x else "No" for x in results.restaurant_fe], ""),
        ("County × six-week block FE", ["Yes" if x else "No" for x in results.county_block_fe], ""),
        ("Restaurant-blocks", [f"{x:,}" for x in results.restaurant_blocks], "divider"),
        ("Restaurants", [f"{x:,}" for x in results.restaurants], ""),
        ("Counties", [f"{x:,}" for x in results.counties], ""),
    ]


def render_image(rows, headers, highlighted, sample, notes, path):
    ink, muted, blue = "#18242B", "#46606B", "#164D60"
    fig = plt.figure(figsize=(11.7, 6.15), facecolor="white")
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "DejaVu Sans"]})
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    left, right = .044, .962
    start = .405 if len(headers) == 4 else .48
    column_width = (right - start) / len(headers)
    centers = [start + (i + .5) * column_width for i in range(len(headers))]
    ax.text(left, .94, TITLE, fontsize=23, fontweight="bold", color=ink, va="center")
    ax.text(left, .885, OUTCOME, fontsize=12, color=muted, va="center")
    ax.add_patch(Rectangle((start + highlighted * column_width, .267), column_width, .55,
                           color="#EBF3F6", linewidth=0))
    ax.hlines([.817, .74, .267], left, right, colors=ink, linewidths=[1.25, .85, 1.25])
    for i, (x, header) in enumerate(zip(centers, headers)):
        ax.text(x, .779, f"({i + 1})  {header}", ha="center", va="center", fontsize=10.4,
                color=blue if i == highlighted else ink, weight="bold" if i == highlighted else "semibold")
    step = .415 / (len(rows) - 1)
    for i, (label, values, kind) in enumerate(rows):
        y = .712 - i * step
        if kind == "divider":
            ax.hlines(y + step / 2, left, right, color="#AEC0C7", linewidth=.7)
        ax.text(left + .005, y, label, va="center", fontsize=11,
                weight="semibold" if kind == "term" else "normal", color=muted if kind == "se" else ink)
        for j, (x, value) in enumerate(zip(centers, values)):
            ax.text(x, y, value, fontsize=11, va="center", ha="center", color=blue if j == highlighted else ink,
                    weight="bold" if kind == "term" else "normal")
    for i, line in enumerate(sample):
        ax.text(left, .224 - .031 * i, line, fontsize=10.1, color=muted)
    for i, line in enumerate(notes):
        ax.text(left, .150 - .028 * i, line, fontsize=9.8, color=ink)
    fig.savefig(path, dpi=260, facecolor="white")
    plt.close(fig)


def render_report(rows, headers, highlighted, sample, notes, image, path, event_study=None):
    figure = base64.b64encode(image.read_bytes()).decode("ascii")
    robustness = ""
    if event_study is not None:
        study = base64.b64encode(event_study.read_bytes()).decode("ascii")
        robustness = f"""
<h2>Robustness with four blocks on each side</h2>
<p>The event study estimates each block separately relative to the final pre-election block. Column 2 of the table estimates a single average change across the four post-election blocks.</p>
<figure><img alt="WPME–ME event study with four six-week blocks per side and county-clustered 95% confidence intervals" src="data:image/png;base64,{study}"></figure>
"""
    header_cells = "".join(f'<th scope="col" class="{("primary" if i == highlighted else "")}">({i + 1}) {escape(header)}</th>'
                           for i, header in enumerate(headers))
    body = []
    for label, values, kind in rows:
        cells = "".join(f'<td class="{("primary" if i == highlighted else "")}">{escape(value)}</td>'
                        for i, value in enumerate(values))
        body.append(f'<tr class="{kind}"><th scope="row">{escape(label)}</th>{cells}</tr>')
    note = " ".join(notes).removeprefix("Controls. ")
    text = f"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}</title>
<style>
body{{font:16px/1.5 system-ui,sans-serif;color:#18242b;max-width:1120px;margin:2.3rem auto;padding:0 1.2rem}}
h1{{line-height:1.14;margin-bottom:.65rem}}
figure{{margin:2rem 0}}img{{display:block;width:100%;height:auto}}
.table-wrap{{overflow-x:auto}}
table{{border-collapse:collapse;border-block:2px solid #18242b;width:100%;min-width:720px;font-variant-numeric:tabular-nums}}
thead{{border-bottom:1px solid #18242b}} th,td{{padding:.52rem .64rem;text-align:center}}
th:first-child{{text-align:left}}tbody th{{font-weight:450}}thead th{{font-weight:650}}
.primary{{background:#ebf3f6;color:#164d60}}
tr.term th,tr.term td{{font-weight:700}}tr.se{{color:#46606b}}tr.divider{{border-top:1px solid #aec0c7}}
caption{{text-align:left;margin-bottom:.75rem;font-weight:650}}
.notes{{font-size:.91rem;color:#344953}}
@media print{{.table-wrap{{overflow:visible}}table{{min-width:0}}figure,table{{break-inside:avoid}}}}
</style></head><body><main>
<h1>{TITLE}</h1>
<p>WPME restaurants list Mediterranean as their primary category. ME restaurants list Middle Eastern or a national cuisine label.</p>
<div class="table-wrap"><table>
<caption>Outcome · Mean star rating per restaurant-block</caption>
<thead><tr><th scope="col">Model</th>{header_cells}</tr></thead>
<tbody>{"".join(body)}</tbody></table></div>
<p class="notes"><strong>Controls.</strong> {escape(note)}</p>
<p class="notes">{escape(" ".join(sample))}</p>
<h2>Fitted change in the WPME–ME gap from the primary model</h2>
<figure><img alt="Fitted post-election change in the WPME–ME rating gap by county Trump vote share from the full model" src="data:image/png;base64,{figure}"></figure>
{robustness}
</main></body></html>
"""
    path.write_text(text, encoding="utf-8")


def render_model_build():
    result = pd.read_csv(HERE / "election_model_build.csv").sort_values("column")
    assert list(result.column) == [1, 2, 3, 4]
    rows = table_rows(result)
    full = result.iloc[-1]
    sample = [
        "Both groups have a baba ghanoush review. Five six-week blocks before the election (Apr 12–Nov 7, 2016)",
        f"and one after (Nov 8–Dec 19, 2016). {full.wpme_restaurants:,} WPME and {full.me_restaurants:,} ME restaurants.",
    ]
    notes = BUILD_CONTROLS + INFERENCE
    render_image(rows, BUILD_HEADERS, 3, sample, notes, HERE / "primary_election_regression_table.png")
    render_report(rows, BUILD_HEADERS, 3, sample, notes, HERE / "election_only_wpme_me.png", HERE / "election_model_build.html")


def render_windows():
    result = pd.read_csv(HERE / "election_4_pre_regressions.csv").query("term == 'AfterZ'").sort_values("post_blocks").copy()
    assert list(result.pre_blocks) == [4, 4] and list(result.post_blocks) == [1, 4]
    result = result.assign(controls=True, restaurant_fe=True, county_block_fe=True,
                           restaurant_blocks=result.periods, restaurants=result.n_wpme + result.n_me)
    rows = table_rows(result)
    rows[-2:-1] = [
        ("WPME restaurants", [f"{n:,}" for n in result.n_wpme], ""),
        ("ME restaurants", [f"{n:,}" for n in result.n_me], ""),
    ]
    headers = ["4 before / 1 after (primary)", "4 before / 4 after"]
    sample = [
        "Both groups have a baba ghanoush review. The common baseline is May 24–Nov 7, 2016.",
        "Post-election windows start Nov 8 and end Dec 19, 2016 in the primary model and Apr 24, 2017 in the balanced model.",
    ]
    notes = WINDOW_CONTROLS + INFERENCE
    render_image(rows, headers, 0, sample, notes, HERE / "election_four_pre_regression_table.png")
    render_report(rows, headers, 0, sample, notes, HERE / "election_only_wpme_me_4pre.png",
                  HERE / "primary_election_regression.html", event_study=HERE / "election_trends_4pre_4post.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-build", action="store_true", help="render the earlier five-block model build")
    if parser.parse_args().model_build:
        render_model_build()
    else:
        render_windows()
