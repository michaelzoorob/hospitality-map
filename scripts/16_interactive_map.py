"""Interactive world map for GitHub Pages: both questions and every answer → docs/index.html.

One self-contained page with no outside requests. Country outlines come from 04_map.py (Natural Earth
1:110m), projected to Equal Earth like the static maps, with the same colors and the same dots for
countries too small to see.
"""
import html
import importlib.util
import json
import re
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import MultiPolygon, Point, Polygon, box

ROOT = Path(__file__).resolve().parents[1]


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


m = load("m", "04_map.py")
wk = load("wk", "15_sharper_map.py")

OUT = ROOT / "docs"
REPO = "https://github.com/michaelzoorob/hospitality-map"
EQE = "EPSG:8857"  # Equal Earth
W, PAD = 1000, 4   # viewBox width and padding (px)

QUESTIONS = [
    {"label": "Is it very [demonym] to let someone stay at your home?", "descr": m.DESCR},
    {"label": "In [country], would most families let a friend of a friend stay with them for a week?",
     "descr": wk.DESCR},
]
NOTES = {  # (question index, iso3) → shown under that answer
    (0, "COD"): "“Congolese” was searched once and counts for both Congos.",
    (0, "COG"): "“Congolese” was searched once and counts for both Congos.",
    (0, "VCT"): "Searched as “Vincy” because “Vincentian” came back about the St. Vincent de Paul charity.",
    (0, "CAF"): "Searched by name because “Central African” came back about the whole region.",
    (1, "GEO"): "“In Georgia” came back about the U.S. state, so I searched “In the country of Georgia” instead.",
}

END = re.compile(r"[.!?…][\"”’)]*$")


def clean(t):
    """Answer text for display. Captures cut off mid-sentence lose the partial last word and get an ellipsis."""
    t = re.sub(r"\s+", " ", str(t)).strip()
    if END.search(t):
        return t
    if t.endswith(":"):  # the answer goes on to a list
        return t[:-1].rstrip() + "…"
    t = t[: t.rfind(" ")] if " " in t else t
    return t.rstrip(" ,;:—–-(") + "…"


# ---- answers ---------------------------------------------------------------------------------------------
orig = pd.read_csv(ROOT / "data" / "hospitality_coded.csv")
week = pd.read_csv(ROOT / "data" / "sharper_coded.csv")
assert len(orig) == len(week) == 185 and set(orig.iso3) == set(week.iso3)

data = {}
for qi, df in enumerate([orig, week]):
    for _, r in df.iterrows():
        d = data.setdefault(r["iso3"], {"n": r["country"], "a": [None, None]})
        d["a"][qi] = [int(r["category"]), clean(r["first_two_sentences"]), r["query_used"],
                      NOTES.get((qi, r["iso3"]), "")]
assert all(None not in d["a"] for d in data.values())

# Greenland, a territory of Denmark, was searched the next day so the map has no gap. It is on the map and in the
# country list, but "x" keeps it out of the counts and the table of 185 countries.
GL_NOTE = "Greenland, a territory of Denmark, was searched on December 12 so the map has no gap. It isn’t counted."
for qi, f in enumerate(["greenland_coded.csv", "greenland_sharper_coded.csv"]):
    r = pd.read_csv(ROOT / "data" / f).iloc[0]
    d = data.setdefault(r["iso3"], {"n": r["country"], "a": [None, None], "x": 1})
    d["a"][qi] = [int(r["category"]), clean(r["first_two_sentences"]), r["query_used"], GL_NOTE]
assert None not in data["GRL"]["a"] and sum("x" not in d for d in data.values()) == 185

# every example quoted in the page text has to appear in the answers
ot = " ".join(orig.first_two_sentences)
wt = " ".join(week.first_two_sentences)
for q in ["fits right into Chilean hospitality", "isn't uniquely \"Belgian\"", "Not uniquely"]:
    assert q in ot, q
assert orig.first_two_sentences.str.startswith("Not automatically").any()
for q in ["Yes, most families", "Culturally, yes", "It depends heavily on how close the mutual friend is",
          "Probably not most families", "No, most families in Austria probably wouldn", "Generally, no"]:
    assert q in wt, q

# ---- outlines ---------------------------------------------------------------------------------------------
world = m.load_world().to_crs(EQE)
world["geometry"] = world.geometry.simplify(8000, preserve_topology=True)  # ~0.25 px
minx, miny, maxx, maxy = world.total_bounds
S = (W - 2 * PAD) / (maxx - minx)
H = round((maxy - miny) * S + 2 * PAD)


def px(x, y):
    return (x - minx) * S + PAD, (maxy - y) * S + PAD


def num(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def ring(coords):
    pts = []
    for x, y in coords:
        p = tuple(round(v, 1) for v in px(x, y))
        if not pts or p != pts[-1]:
            pts.append(p)
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts.pop()
    if len(pts) < 3:
        return ""
    return "M" + "L".join(f"{num(a)},{num(b)}" for a, b in pts) + "Z"


def path_d(g):
    polys = [g] if isinstance(g, Polygon) else list(g.geoms) if isinstance(g, MultiPolygon) else []
    return "".join(ring(p.exterior.coords) + "".join(ring(i.coords) for i in p.interiors) for p in polys)


paths = []
for r in world.itertuples():
    d = path_d(r.geometry)
    if d:
        paths.append(f'<path data-iso="{r.iso3}" class="c{data[r.iso3]["a"][0][0] if r.iso3 in data else 0}" d="{d}"/>')

small = [i for i in m.SMALL if i in data]
pts = gpd.GeoSeries([Point(*m.SMALL[i]) for i in small], crs="EPSG:4326").to_crs(EQE)
dot_xy = {i: tuple(round(v, 1) for v in px(p.x, p.y)) for i, p in zip(small, pts)}
dots = "".join(f'<circle data-iso="{i}" class="c{data[i]["a"][0][0]}" cx="{num(x)}" cy="{num(y)}" r="3.2"/>'
               for i, (x, y) in dot_xy.items())
hits = "".join(f'<circle data-iso="{i}" cx="{num(x)}" cy="{num(y)}" r="9"/>' for i, (x, y) in dot_xy.items())
missing = set(data) - set(world.iso3) - set(small)
assert not missing, missing

# Europe close-up: the viewBox around lon -25..45, lat 34..71.5
eu = gpd.GeoSeries([box(-25, 34, 45, 71.5).segmentize(1)], crs="EPSG:4326").to_crs(EQE).total_bounds
ex0, ey1 = px(eu[0], eu[1])
ex1, ey0 = px(eu[2], eu[3])
ew = (ey1 - ey0) * W / H  # widen to the world map's aspect ratio so the page doesn't jump when switching views
ecx = (ex0 + ex1) / 2
EUROPE = [round(ecx - ew / 2), round(ey0), round(ew), round(ey1 - ey0)]

svg = (f'<svg id="map" viewBox="0 0 {W} {H}" data-world="0 0 {W} {H}" data-europe="{" ".join(map(str, EUROPE))}" '
       f'role="img" aria-labelledby="map-title"><title id="map-title">World map of Google AI Overview answers, '
       f'colored by answer category</title><g id="countries">{"".join(paths)}</g><g id="dots">{dots}</g>'
       f'<path id="hover-ring" d=""/><path id="sel-ring" d=""/><g id="hits">{hits}</g></svg>')

# ---- page -------------------------------------------------------------------------------------------------
page = (Path(__file__).with_name("16_interactive_map_template.html").read_text()
        .replace("__SVG__", svg)
        .replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
        .replace("__QUESTIONS__", json.dumps([{"label": q["label"], "descr": q["descr"]} for q in QUESTIONS],
                                             ensure_ascii=False, separators=(",", ":")))
        .replace("__DOTS__", json.dumps(dot_xy, separators=(",", ":")))
        .replace("__Q0__", html.escape(QUESTIONS[0]["label"]))
        .replace("__Q1__", html.escape(QUESTIONS[1]["label"]))
        .replace("__REPO__", REPO))
assert not re.search(r"__[A-Z0-9]+__", page), "unfilled token"
OUT.mkdir(exist_ok=True)
(OUT / "index.html").write_text(page)
(OUT / ".nojekyll").write_text("")
print(f"wrote docs/index.html ({len(page) / 1024:.0f} KB; map {len(svg) / 1024:.0f} KB, {len(paths)} outlines, "
      f"{len(small)} dots; viewBox {W}x{H}; Europe {EUROPE})")
