"""Slide 6 within R-squared and a descriptives slide (counts and map) for the Dec 1 election deck.

Exact mode (default) needs the local caches listed in updated_analysis_12-1/README.md:
    python followups/slide_revisions/slide6_r2_descriptives.py --geojson <counties.geojson>
It rebuilds the slide 6 sample with symmetric_baba code, checks the AfterZ estimates against the
saved election_4_pre_regressions.csv, and writes outputs to followups/slide_revisions/output/.

Preview mode runs from the committed frozen files only:
    python followups/slide_revisions/slide6_r2_descriptives.py --preview --geojson <counties.geojson>
It uses frozen election cells (bins -4..0), the original WPME flag and the original baba flag for ME.
It leaves out restaurants added by the wider baba spelling rule, so its counts and estimates are an
approximation of slide 6 and must not go on a slide. Only the 4/1 model is available in preview.

Within R-squared = 1 - SSR / (sum of squared outcome after absorbing restaurant and county x block FE).
Overall R-squared = 1 - SSR / (sum of squared deviations of the outcome from its mean).
The county geojson must have five-digit FIPS feature ids (for example the public plotly
geojson-counties-fips.json). Only aggregate counts are written; no restaurant identifiers.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
sys.path.insert(0, str(BASE))
from common import FROZEN, Fit, absorb, zscore  # noqa: E402

STATES = {"01": "AL", "04": "AZ", "05": "AR", "06": "CA", "08": "CO", "09": "CT", "10": "DE", "11": "DC", "12": "FL",
          "13": "GA", "15": "HI", "16": "ID", "17": "IL", "18": "IN", "19": "IA", "20": "KS", "21": "KY", "22": "LA",
          "23": "ME", "24": "MD", "25": "MA", "26": "MI", "27": "MN", "28": "MS", "29": "MO", "30": "MT", "31": "NE",
          "32": "NV", "33": "NH", "34": "NJ", "35": "NM", "36": "NY", "37": "NC", "38": "ND", "39": "OH", "40": "OK",
          "41": "OR", "42": "PA", "44": "RI", "45": "SC", "46": "SD", "47": "TN", "48": "TX", "49": "UT", "50": "VT",
          "51": "VA", "53": "WA", "54": "WV", "55": "WI", "56": "WY", "02": "AK", "72": "PR"}
TERMS = ["After", "AfterZ", "lnn"]


def finish(cells):
    cells["cb"] = cells.county_fips + "|" + cells.bin.astype(str)
    cells["lnn"] = np.log(cells.n)
    cells["After"] = (cells.WP & cells.bin.ge(0)).astype(float)
    cells["AfterZ"] = cells.After * zscore(cells.trump_share, "continuous")
    return cells


def exact_cells():
    sys.path.insert(0, str(BASE / "followups/symmetric_baba"))
    from fit_models import symmetric_election_data
    from plot_election_windows import reviews
    primary = symmetric_election_data()
    ratings = reviews(primary)
    keys = ["gmap_id", "county_fips", "trump_share", "WP", "ME", "bin"]
    cells = ratings.assign(bin=ratings.week // 6).groupby(keys).rating.agg(y="mean", n="size").reset_index()
    saved = pd.read_csv(BASE / "followups/symmetric_baba/election_4_pre_regressions.csv").query("term == 'AfterZ'")
    return finish(cells), saved.set_index(["pre_blocks", "post_blocks"])


def preview_cells():
    s = pd.read_csv(FROZEN / "restaurants.csv", dtype={"county_fips": str})
    ev = pd.read_csv(FROZEN / "event_cells.csv.gz")
    ev = ev[ev.kind.eq("event") & ev.event.eq("2016 election") & ev.bin.between(-4, 0)]
    g = s.assign(WP=s.wpme, ME=s.me_national & s.baba)
    g = g[(g.WP | g.ME) & g.trump_share.notna()]
    cells = ev.rename(columns={"mean": "y"})[["gmap_id", "bin", "y", "n"]].merge(
        g[["gmap_id", "county_fips", "trump_share", "WP", "ME"]], on="gmap_id", validate="many_to_one")
    return finish(cells), None


def fit(data):
    f = Fit(data, "y", TERMS, ["gmap_id", "cb"])
    fs = [pd.factorize(data[k])[0] for k in ["gmap_id", "cb"]]
    yy = absorb(data.y.to_numpy(float), fs)
    ssr = ((yy - absorb(data[TERMS].to_numpy(float), fs) @ f.b) ** 2).sum()
    return f, 1 - ssr / (yy ** 2).sum(), 1 - ssr / ((data.y - data.y.mean()) ** 2).sum()


def descriptives(data, out):
    r = data.groupby("gmap_id").agg(county_fips=("county_fips", "first"), WP=("WP", "first"),
                                    blocks=("bin", "size"), reviews=("n", "sum")).reset_index()
    r["group"] = np.where(r.WP, "WPME", "ME")
    r["state"] = r.county_fips.str[:2].map(STATES)
    both = r.groupby("county_fips").group.nunique().eq(2)
    rows = []
    for name, g in [("WPME", r[r.WP]), ("ME", r[~r.WP]), ("Both groups", r)]:
        rows.append(dict(group=name, restaurants=len(g), restaurant_blocks=int(g.blocks.sum()), reviews=int(g.reviews.sum()),
                         counties=g.county_fips.nunique(), states=g.state.nunique(),
                         counties_with_both_groups=int(both[both.index.isin(g.county_fips)].sum())))
    pd.DataFrame(rows).to_csv(out / "descriptives_groups.csv", index=False)
    st = r.pivot_table(index="state", columns="group", values="gmap_id", aggfunc="count", fill_value=0)
    st["Total"] = st.sum(axis=1)
    st["Counties"] = r.groupby("state").county_fips.nunique()
    st = st.sort_values("Total", ascending=False)
    st.reset_index().to_csv(out / "descriptives_states.csv", index=False)
    cty = r.pivot_table(index="county_fips", columns="group", values="gmap_id", aggfunc="count", fill_value=0)
    cty["Total"] = cty.sum(axis=1)
    cty.reset_index().to_csv(out / "descriptives_counties.csv", index=False)
    return pd.DataFrame(rows), st, cty


def albers(lon, lat):
    p1, p2, p0, l0 = map(np.radians, (29.5, 45.5, 23.0, -96.0))
    n = (np.sin(p1) + np.sin(p2)) / 2
    c = np.cos(p1) ** 2 + 2 * n * np.sin(p1)
    rho0 = np.sqrt(c - 2 * n * np.sin(p0)) / n
    lon, lat = np.radians(lon), np.radians(lat)
    rho = np.sqrt(c - 2 * n * np.sin(lat)) / n
    th = n * (lon - l0)
    return rho * np.sin(th), rho0 - rho * np.cos(th)


def draw_map(cty, geojson, out, title):
    feats = json.loads(Path(geojson).read_text(encoding="latin-1"))["features"]
    shapes, edges = {}, {}
    for f in feats:
        fips = str(f["id"]).zfill(5)
        if fips[:2] in ("02", "15", "72"):
            continue
        geom = f["geometry"]
        polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        rings = []
        for poly in polys:
            ring = np.array(poly[0], float)
            x, y = albers(ring[:, 0], ring[:, 1])
            rings.append(np.column_stack([x, -y]))
            for a, b in zip(poly[0][:-1], poly[0][1:]):
                key = tuple(sorted([(round(a[0], 4), round(a[1], 4)), (round(b[0], 4), round(b[1], 4))]))
                edges.setdefault(key, set()).add(fips[:2])
        shapes[fips] = rings
    allpts = np.vstack([r for rings in shapes.values() for r in rings])
    lo, hi = allpts.min(0), allpts.max(0)
    W = 960
    scale = W / (hi[0] - lo[0])
    H = int((hi[1] - lo[1]) * scale) + 1

    def pts(r):
        q = (r - lo) * scale
        return " ".join("%.1f,%.1f" % (a, b + 60) for a, b in q)

    bins = [(1, "#c9dde6"), (2, "#8fbccd"), (4, "#4f93ad"), (8, "#1f6a87"), (16, "#0d3f54")]
    labels = ["1", "2-3", "4-7", "8-15", "16+"]

    def color(n):
        c = "#f2f2f2"
        for t, col in bins:
            if n >= t:
                c = col
        return c

    total = cty["Total"].to_dict()
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" font-family="Arial, Helvetica, sans-serif">'
           % (W, H + 110, W, H + 110), '<rect width="100%" height="100%" fill="white"/>',
           '<text x="10" y="28" font-size="20" font-weight="bold">%s</text>' % title]
    for fips, rings in shapes.items():
        for r in rings:
            svg.append('<polygon points="%s" fill="%s" stroke="#ffffff" stroke-width="0.2"/>' % (pts(r), color(total.get(fips, 0))))
    seg = []
    for (a, b), st in edges.items():
        if len(st) > 1:
            pa = np.column_stack(albers(np.array([a[0], b[0]]), np.array([a[1], b[1]])))
            pa[:, 1] *= -1
            q = (pa - lo) * scale
            seg.append("M%.1f,%.1fL%.1f,%.1f" % (q[0, 0], q[0, 1] + 60, q[1, 0], q[1, 1] + 60))
    svg.append('<path d="%s" stroke="#7a7a7a" stroke-width="0.6" fill="none"/>' % "".join(seg))
    y0 = H + 75
    svg.append('<text x="10" y="%d" font-size="14">Restaurants in the county</text>' % (y0 - 8))
    for i, ((_, col), lab) in enumerate(zip(bins, labels)):
        svg.append('<rect x="%d" y="%d" width="40" height="14" fill="%s"/><text x="%d" y="%d" font-size="13">%s</text>'
                   % (250 + i * 95, y0 - 20, col, 295 + i * 95, y0 - 8, lab))
    missing = sorted(set(total) - set(shapes))
    svg.append('<text x="10" y="%d" font-size="12" fill="#555">Lower 48 states. Grey counties have no restaurant in the sample.%s</text>'
               % (y0 + 20, " Not drawn (outside the lower 48 or not in the map file): %d sample count%s." % (len(missing), "y" if len(missing) == 1 else "ies") if missing else ""))
    svg.append("</svg>")
    (out / "map_counties.svg").write_text("\n".join(svg), encoding="utf8")
    png(shapes, total, color, seg, lo, scale, W, H, bins, labels, title, missing, out)
    return missing


def png(shapes, total, color, seg, lo, scale, W, H, bins, labels, title, missing, out, k=3):
    """Raster copy of the map with Pillow, for slides. Skipped if Pillow is not installed."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return
    def font(size, bold=False):
        try:
            return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size * k)
        except OSError:
            return ImageFont.load_default()
    img = Image.new("RGB", (W * k, (H + 110) * k), "white")
    dr = ImageDraw.Draw(img)
    def xy(r):
        q = (r - lo) * scale
        return [(a * k, (b + 60) * k) for a, b in q]
    for fips, rings in shapes.items():
        for r in rings:
            dr.polygon(xy(r), fill=color(total.get(fips, 0)), outline="#ffffff")
    for d in seg:
        a, b = d[1:].split("L")
        (x0, y0), (x1, y1) = [tuple(float(v) * k for v in t.split(",")) for t in (a, b)]
        dr.line([(x0, y0), (x1, y1)], fill="#7a7a7a", width=max(1, k // 2))
    dr.text((10 * k, 10 * k), title, fill="black", font=font(20, True))
    y0 = H + 75
    dr.text((10 * k, (y0 - 22) * k), "Restaurants in the county", fill="black", font=font(14))
    for i, ((_, col), lab) in enumerate(zip(bins, labels)):
        dr.rectangle([(250 + i * 95) * k, (y0 - 20) * k, (290 + i * 95) * k, (y0 - 6) * k], fill=col)
        dr.text(((295 + i * 95) * k, (y0 - 21) * k), lab, fill="black", font=font(13))
    note = "Lower 48 states. Grey counties have no restaurant in the sample."
    if missing:
        note += " Not drawn (outside the lower 48 or not in the map file): %d sample count%s." % (len(missing), "y" if len(missing) == 1 else "ies")
    dr.text((10 * k, (y0 + 8) * k), note, fill="#555555", font=font(12))
    img.resize((W * 2, (H + 110) * 2), Image.LANCZOS).save(out / "map_counties.png")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--geojson")
    ap.add_argument("--out")
    a = ap.parse_args()
    out = Path(a.out) if a.out else HERE / ("output_preview" if a.preview else "output")
    out.mkdir(parents=True, exist_ok=True)
    cells, saved = preview_cells() if a.preview else exact_cells()
    windows = [(4, 1)] if a.preview else [(4, 1), (4, 4)]
    rows = []
    for pre, post in windows:
        data = cells[cells.bin.between(-pre, post - 1)].copy()
        f, within, overall = fit(data)
        est = f.lin(AfterZ=1)
        if saved is not None:
            ref = saved.loc[(pre, post)]
            assert abs(est["est"] - ref.est) < 1e-8 and abs(est["se"] - ref.se) < 1e-8 and f.n == ref.periods, (pre, post)
        rows.append(dict(sample="preview from frozen files" if a.preview else "slide 6 sample", pre_blocks=pre, post_blocks=post,
                         restaurant_blocks=f.n, counties=f.G, wpme=data.loc[data.WP, "gmap_id"].nunique(),
                         me=data.loc[~data.WP, "gmap_id"].nunique(), afterz_est=est["est"], afterz_se=est["se"], afterz_p=est["p"],
                         within_r2=within, r2=overall))
        if (pre, post) == (4, 1):
            groups, states, cty = descriptives(data, out)
    r2 = pd.DataFrame(rows)
    r2.to_csv(out / "r2.csv", index=False)
    print(r2.round(4).to_string(index=False))
    print(groups.to_string(index=False))
    print(states.head(12).to_string())
    if a.geojson:
        missing = draw_map(cty, a.geojson, out, "Where the restaurants in the election sample are" + (" (PREVIEW, not slide 6 sample)" if a.preview else ""))
        print("map written; counties not drawn:", len(missing))


if __name__ == "__main__":
    main()
