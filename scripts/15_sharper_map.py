"""World map of the sharper wording, laid out like map_world.png so the two can be compared."""
import importlib.util
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("m", ROOT / "scripts" / "04_map.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

DESCR = {1: "opens with “Yes”", 2: "“It depends”, “plausible for many families”",
         3: "“Probably not most families”", 4: "“No, most families probably wouldn’t”"}


def main():
    df = pd.read_csv(ROOT / "data" / "sharper_coded.csv")
    gl = pd.read_csv(ROOT / "data" / "greenland_sharper_coded.csv")  # drawn, not counted
    shown = pd.concat([df, gl], ignore_index=True)[["iso3", "country", "category"]]
    world = m.load_world().merge(shown, on="iso3", how="left")
    small = df[df.iso3.isin(m.SMALL)]
    dots = gpd.GeoDataFrame(small[["iso3", "country", "category"]],
                            geometry=[Point(*m.SMALL[i]) for i in small.iso3], crs="EPSG:4326")
    assert len(dots) == len(m.SMALL)
    assert not set(df.iso3) - set(world.iso3) - set(m.SMALL)
    counts = df.category.value_counts().to_dict()
    w, d = world.to_crs("EPSG:8857"), dots.to_crs("EPSG:8857")

    fig = plt.figure(figsize=(12, 7.7), dpi=200)
    ax = fig.add_axes([0.01, 0.226, 0.98, 0.67])
    w[w.category.isna()].plot(ax=ax, color=m.NODATA, edgecolor=m.BORDER, linewidth=0.3)
    for c, col in m.COLORS.items():
        sub = w[w.category == c]
        if len(sub):
            sub.plot(ax=ax, color=col, edgecolor=m.BORDER, linewidth=0.3)
        ds = d[d.category == c]
        if len(ds):
            ds.plot(ax=ax, color=col, markersize=16, edgecolor=m.BORDER, linewidth=0.6, zorder=5)
    ax.set_axis_off()
    minx, miny, maxx, maxy = w.total_bounds
    ax.set_xlim(minx - 2e5, maxx + 2e5)
    ax.set_ylim(miny - 1.5e5, maxy + 3e5)  # keep Tierra del Fuego and New Zealand whole

    fig.text(0.04, 0.958, "In [country], would most families let a friend of a friend stay with them for a week?",
             fontsize=16.5, weight="bold", color=m.INK)
    fig.text(0.04, 0.92, "How Google’s AI Overview answered for 185 countries, scored by how the answer opens",
             fontsize=11.5, color=m.INK2)
    handles = [Patch(facecolor=m.COLORS[c], edgecolor="none", label=f"{m.LABELS[c]}  ({counts.get(c, 0)})  — {DESCR[c]}")
               for c in [1, 2, 3, 4]]
    handles.append(Patch(facecolor=m.NODATA, edgecolor="none", label="Not asked (territories, microstates)"))
    handles.append(Line2D([0], [0], marker="o", color="w", markerfacecolor=m.INK2, markersize=5,
                          label="Dot = country too small to see"))
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.04, 0.171), ncol=3, frameon=False,
               fontsize=8.6, labelcolor=m.INK, handlelength=1.4, handleheight=1.0, columnspacing=2.2)
    fig.text(0.04, 0.025,
             "Query typed into Google in a signed-in Chrome session from New York, Dec. 11, 2026, one search per country "
             "by country name. Countries under ~100k people excluded.\n"
             "Georgia searched as “the country of Georgia”. Greenland, a territory of Denmark, searched Dec. 12 and not "
             "counted. Source: Google AI Overviews; coding by the author.",
             fontsize=7.2, color=m.INK2, linespacing=1.4)
    fig.savefig(m.FIG / "map_world_week.png", dpi=200)
    fig.savefig(m.FIG / "map_world_week.svg")
    print("wrote map_world_week.png/.svg")


if __name__ == "__main__":
    main()
