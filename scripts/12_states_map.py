"""Tile-grid map of the U.S. state answers (one equal square per state, NPR-style layout).

Equal tiles keep Rhode Island and Delaware as visible as Montana, and each tile carries its postal code, so
identity never rests on color alone. Colors match the world map; "Law only" takes the neutral gray midpoint.
"""
import importlib.util
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("m", ROOT / "scripts" / "04_map.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

ORDER = ["Yes", "Yes-ish", "Law only", "No-ish", "No"]
COLORS = {"Yes": m.COLORS[1], "Yes-ish": m.COLORS[2], "Law only": m.NODATA, "No-ish": m.COLORS[3], "No": m.COLORS[4]}
INK_ON = {"Yes": "#ffffff", "Yes-ish": m.INK, "Law only": m.INK, "No-ish": m.INK, "No": "#ffffff"}
DESCR = {"Yes": "“Culturally, yes”", "Yes-ish": "“fits right into … hospitality”",
         "Law only": "says it’s allowed, nothing on culture", "No-ish": "“isn’t uniquely [State],” “normal anywhere”",
         "No": "opens with “No”"}


def main():
    df = pd.read_csv(ROOT / "data" / "states_coded.csv")
    assert len(df) == 50 and set(df.category) <= set(ORDER)
    counts = df.category.value_counts()
    ncol, nrow = df.tile_col.max() + 1, df.tile_row.max() + 1

    H = 7.25  # inches; positions below are set in inches from the edges
    fig = plt.figure(figsize=(9, H), dpi=200)
    pitch_in = 0.64
    w_in, h_in = ncol * pitch_in, nrow * pitch_in
    left = (9 - w_in) / 2 / 9
    ax = fig.add_axes([left, 1.30 / H, w_in / 9, h_in / H])
    ax.set_xlim(-0.5, ncol - 0.5)
    ax.set_ylim(nrow - 0.5, -0.5)
    ax.set_aspect("equal")
    ax.set_axis_off()
    size = 0.9
    for r in df.itertuples():
        ax.add_patch(FancyBboxPatch((r.tile_col - size / 2, r.tile_row - size / 2), size, size,
                                    boxstyle="round,pad=0,rounding_size=0.09", linewidth=0,
                                    facecolor=COLORS[r.category]))
        ax.text(r.tile_col, r.tile_row, r.postal, ha="center", va="center", fontsize=10.5, weight="bold",
                color=INK_ON[r.category])

    fig.text(0.04, 1 - 0.31 / H, "Is it very [State] to let someone stay at your home?", fontsize=17, weight="bold",
             color=m.INK)
    fig.text(0.04, 1 - 0.57 / H, "How Google’s AI Overview answered for each U.S. state, scored by how the answer opens",
             fontsize=10.5, color=m.INK2)
    handles = [Patch(facecolor=COLORS[k], edgecolor="none", label=f"{k}  ({counts.get(k, 0)})  — {DESCR[k]}")
               for k in ORDER]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.04, 1.08 / H), ncol=3, frameon=False,
               fontsize=8.3, labelcolor=m.INK, handlelength=1.4, handleheight=1.0, columnspacing=1.6)
    fig.text(0.04, 0.16 / H,
             "Typed into Google in a signed-in Chrome session from New York, Dec. 11, 2026, one search per state, with the "
             "state’s name as the adjective\n(“Is it very Texas…”); Washington searched as “Washington State.” "
             "Source: Google AI Overviews; coding by the author.", fontsize=7.0, color=m.INK2, linespacing=1.4)

    # the legend must sit fully below the lowest tile
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    leg_top = fig.legends[0].get_window_extent(rend).y1
    tile_bottom = ax.transData.transform((0, nrow - 0.5 + (1 - size) / 2))[1]
    assert leg_top < tile_bottom - 20, (leg_top, tile_bottom)
    sub_bottom = fig.texts[1].get_window_extent(rend).y0
    tile_top = ax.transData.transform((0, -0.5 + (1 - size) / 2))[1]
    assert tile_top < sub_bottom - 20, (tile_top, sub_bottom)
    for ext in ("png", "svg"):
        fig.savefig(m.FIG / f"map_states_tiles.{ext}", dpi=200)
    print(f"wrote map_states_tiles.png/svg (gap below tiles {tile_bottom - leg_top:.0f}px, above tiles {sub_bottom - tile_top:.0f}px)")


if __name__ == "__main__":
    main()
