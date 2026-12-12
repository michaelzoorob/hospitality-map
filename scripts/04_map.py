"""Static choropleth (world + Europe close-up) and a regional bar chart for the Substack post."""
from pathlib import Path

import geopandas as gpd
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parents[1]
DATA, FIG = ROOT / "data", ROOT / "figures"
FIG.mkdir(exist_ok=True)
SHP = DATA / "naturalearth_lowres" / "naturalearth_lowres.shp"  # Natural Earth 1:110m countries (public domain)

COLORS = {1: "#1b64be", 2: "#84b9f3", 3: "#f4908b", 4: "#c8373a"}
LABELS = {1: "Yes", 2: "Yes-ish", 3: "No-ish", 4: "No"}
DESCR = {1: "opens with “Yes”", 2: "affirms without saying yes",
         3: "“not uniquely X”, “not a defining trait”", 4: "“No”, “Not really”, “Not especially”"}
NODATA, BORDER, INK, INK2 = "#e4e4e4", "#ffffff", "#191919", "#666666"

# countries too small for the 1:110m outlines, drawn as dots (lon, lat)
SMALL = {
    "BHR": (50.55, 26.07), "BRB": (-59.55, 13.19), "COM": (43.87, -11.88), "CPV": (-23.6, 15.1),
    "FSM": (158.2, 6.9), "GRD": (-61.68, 12.12), "KIR": (173.0, 1.4), "LCA": (-60.98, 13.91),
    "MDV": (73.5, 4.2), "MLT": (14.4, 35.9), "MUS": (57.55, -20.25), "SGP": (103.82, 1.35),
    "STP": (6.6, 0.25), "SYC": (55.45, -4.62), "TON": (-175.2, -21.2), "VCT": (-61.2, 13.25),
    "WSM": (-172.1, -13.75),
}

plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "svg.fonttype": "none"})


def load_world():
    w = gpd.read_file(SHP)
    fix = {"France": "FRA", "Norway": "NOR", "Kosovo": "XKX", "N. Cyprus": "CYP", "Somaliland": "SOM"}
    w["iso3"] = [fix.get(n, i) for n, i in zip(w.name, w.iso_a3)]
    w = w[~w.iso3.isin(["ATA", "ATF"])]
    # French Guiana ships inside France's outline; draw it as not asked rather than as France
    fra = w[w.iso3 == "FRA"].explode(index_parts=False)
    guiana = fra[fra.geometry.centroid.x < -40].assign(iso3="GUF")
    w = pd.concat([w[w.iso3 != "FRA"], fra[fra.geometry.centroid.x >= -40], guiana], ignore_index=True)
    w = gpd.GeoDataFrame(w, geometry="geometry", crs="EPSG:4326")
    w = w.dissolve(by="iso3", as_index=False)[["iso3", "geometry"]]
    return w


def main():
    df = pd.read_csv(DATA / "hospitality_coded.csv")
    # Greenland (searched the next day) is drawn so the map has no gray gap, but it isn't counted
    gl = pd.read_csv(DATA / "greenland_coded.csv")
    shown = pd.concat([df, gl], ignore_index=True)[["iso3", "country", "category"]]
    world = load_world().merge(shown, on="iso3", how="left")
    dots = gpd.GeoDataFrame(
        df[df.iso3.isin(SMALL)][["iso3", "country", "category"]],
        geometry=[Point(*SMALL[i]) for i in df[df.iso3.isin(SMALL)].iso3], crs="EPSG:4326")
    assert len(dots) == len(SMALL)
    missing = set(df.iso3) - set(world.iso3) - set(SMALL)
    assert not missing, missing

    counts = df.category.value_counts().to_dict()
    eqe = "EPSG:8857"  # Equal Earth
    w, d = world.to_crs(eqe), dots.to_crs(eqe)

    # ---- world map
    # the map fills its frame top to bottom, so the legend gets its own band well below the frame
    fig = plt.figure(figsize=(12, 7.7), dpi=200)
    ax = fig.add_axes([0.01, 0.226, 0.98, 0.67])
    fig.patch.set_facecolor("white")
    w[w.category.isna()].plot(ax=ax, color=NODATA, edgecolor=BORDER, linewidth=0.3)
    for c, col in COLORS.items():
        sub = w[w.category == c]
        if len(sub):
            sub.plot(ax=ax, color=col, edgecolor=BORDER, linewidth=0.3)
        ds = d[d.category == c]
        if len(ds):
            ds.plot(ax=ax, color=col, markersize=16, edgecolor=BORDER, linewidth=0.6, zorder=5)
    ax.set_axis_off()
    minx, miny, maxx, maxy = w.total_bounds
    ax.set_xlim(minx - 2e5, maxx + 2e5)
    # Antarctica is dropped, so miny is already the tip of South America: never trim above it
    ax.set_ylim(miny - 1.5e5, maxy + 3e5)

    fig.text(0.04, 0.958, "Is it very [X] to let someone stay at your home?", fontsize=19, weight="bold", color=INK)
    fig.text(0.04, 0.92, "How Google’s AI Overview answered for 185 countries, scored by how the answer opens",
             fontsize=11.5, color=INK2)
    handles = [Patch(facecolor=COLORS[c], edgecolor="none", label=f"{LABELS[c]}  ({counts.get(c, 0)})  — {DESCR[c]}")
               for c in [1, 2, 3, 4]]
    handles.append(Patch(facecolor=NODATA, edgecolor="none", label="Not asked (territories, microstates)"))
    handles.append(Line2D([0], [0], marker="o", color="w", markerfacecolor=INK2, markersize=5,
                          label="Dot = country too small to see"))
    order = [0, 1, 2, 3, 4, 5]  # fills column-wise: Yes, Yes-ish | No-ish, No | not asked, dot
    fig.legend(handles=[handles[i] for i in order], loc="upper left", bbox_to_anchor=(0.04, 0.171), ncol=3,
               frameon=False, fontsize=8.6, labelcolor=INK, handlelength=1.4, handleheight=1.0,
               columnspacing=2.2)
    fig.text(0.04, 0.025,
             "Query typed into Google in a signed-in Chrome session from New York, Dec. 11, 2026, one search per country. "
             "Countries under ~100k people excluded.\n"
             "“Congolese” answered once for both Congos; Saint Vincent searched as “Vincy”, the CAR by country name. "
             "Greenland, a territory of Denmark, searched Dec. 12 and not counted. "
             "Source: Google AI Overviews; coding by the author.", fontsize=7.2, color=INK2, linespacing=1.4)
    fig.savefig(FIG / "map_world.png", dpi=200)
    fig.savefig(FIG / "map_world.svg")
    plt.close(fig)

    # ---- Europe close-up (LAEA Europe)
    laea = "EPSG:3035"
    we, de = world.to_crs(laea), dots.to_crs(laea)
    fig = plt.figure(figsize=(8, 8.9), dpi=200)
    ax = fig.add_axes([0.02, 0.045, 0.96, 0.81])  # the header band above the map holds title, subtitle and legend
    we[we.category.isna()].plot(ax=ax, color=NODATA, edgecolor=BORDER, linewidth=0.5)
    for c, col in COLORS.items():
        sub = we[we.category == c]
        if len(sub):
            sub.plot(ax=ax, color=col, edgecolor=BORDER, linewidth=0.5)
        ds = de[de.category == c]
        if len(ds):
            ds.plot(ax=ax, color=col, markersize=30, edgecolor=BORDER, linewidth=0.8, zorder=5)
    ax.set_xlim(2.5e6, 6.6e6)
    ax.set_ylim(1.35e6, 5.45e6)
    ax.set_axis_off()
    # label countries at an interior point, as outlined text with no box, so every fill stays visible;
    # the three Baltic states are too small for full names and get short ones
    halo = [pe.withStroke(linewidth=2.4, foreground="white")]
    lab = {"NOR": "Norway", "FIN": "Finland", "FRA": "France", "DEU": "Germany", "ESP": "Spain", "ITA": "Italy",
           "GRC": "Greece", "IRL": "Ireland", "GBR": "U.K.", "POL": "Poland", "UKR": "Ukraine", "SWE": "Sweden",
           "ROU": "Romania", "CZE": "Czechia", "EST": "Est.", "LVA": "Lat.", "LTU": "Lith."}
    nudge = {"ITA": (-0.6e5, 0.6e5), "GBR": (0.4e5, -2e5)}
    fixed = {"NOR": (4.2e6, 4.22e6), "SWE": (4.63e6, 3.98e6)}
    small = {"EST", "LVA", "LTU"}
    for iso, name in lab.items():
        geom = we.loc[we.iso3 == iso, "geometry"].iloc[0]
        parts = getattr(geom, "geoms", [geom])
        p = max(parts, key=lambda g: g.area).representative_point()
        dx, dy = nudge.get(iso, (0, 0))
        x, y = fixed.get(iso, (p.x + dx, p.y + dy))
        ax.text(x, y, name, fontsize=6.3 if iso in small else 7.5, color=INK, ha="center", va="center",
                path_effects=halo, zorder=6)
    fig.text(0.05, 0.962, "Most of northern and western Europe got a no or no-ish answer", fontsize=15, weight="bold",
             color=INK)
    fig.text(0.05, 0.935, "Same question and scoring as the world map, zoomed in on Europe.", fontsize=10.5,
             color=INK2)
    handles = [Patch(facecolor=COLORS[c], edgecolor="none", label=LABELS[c]) for c in [1, 2, 3, 4]]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.045, 0.918), frameon=False, fontsize=9,
               labelcolor=INK, ncol=4, handlelength=1.4, columnspacing=1.8)
    fig.text(0.05, 0.018, "Source: Google AI Overviews, Dec. 11, 2026; coding by the author.", fontsize=7.5, color=INK2)
    fig.savefig(FIG / "map_europe.png", dpi=200)
    plt.close(fig)

    # ---- regional bars (100% stacked)
    region = df.wb_region.replace({"Middle East, North Africa, Afghanistan & Pakistan": "Middle East & North Africa*"})
    tab = pd.crosstab(region, df.category).reindex(columns=[1, 2, 3, 4], fill_value=0)
    share = tab.div(tab.sum(axis=1), axis=0)
    share = share.sort_values([1, 2], ascending=True)
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=200)
    left = pd.Series(0.0, index=share.index)
    for c in [1, 2, 3, 4]:
        ax.barh(share.index, share[c], left=left, color=COLORS[c], edgecolor="white", linewidth=1.5,
                height=0.62, label=LABELS[c])
        for i, (idx, v) in enumerate(share[c].items()):
            if v >= 0.035:
                ax.text(left[idx] + v / 2, i, str(int(tab.loc[idx, c])), ha="center", va="center",
                        fontsize=8 if v >= 0.07 else 7, color="white" if c in (1, 4) else INK)
        left += share[c]
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"], color=INK2, fontsize=8.5)
    ax.tick_params(axis="y", length=0, labelsize=9.5, labelcolor=INK)
    ax.tick_params(axis="x", length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_yticks(range(len(share)))
    ax.set_yticklabels([f"{r}  (n={int(tab.loc[r].sum())})" for r in share.index])
    ax.legend(loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=4, frameon=False, fontsize=9, labelcolor=INK)
    fig.text(0.01, 0.955, "Every Middle Eastern and South Asian country got a yes or yes-ish answer", fontsize=14,
             weight="bold", color=INK)
    fig.text(0.01, 0.015, "Numbers in bars are country counts. World Bank regions. *Includes Afghanistan and Pakistan.",
             fontsize=7.5, color=INK2)
    fig.subplots_adjust(left=0.29, right=0.98, top=0.83, bottom=0.1)
    fig.savefig(FIG / "bars_region.png", dpi=200)
    plt.close(fig)
    print("wrote", sorted(p.name for p in FIG.iterdir()))


if __name__ == "__main__":
    main()
