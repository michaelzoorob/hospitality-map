"""Files for the interactive page: coded countries, simplified outlines, retest and pilot tables."""
import json
import sys
from pathlib import Path

import pandas as pd
from shapely.geometry import mapping, Polygon, MultiPolygon
from shapely.geometry.polygon import orient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import importlib.util
spec = importlib.util.spec_from_file_location("m", ROOT / "scripts" / "04_map.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

OUT = ROOT / "analysis" / "web"
OUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(ROOT / "data" / "hospitality_coded.csv")
df["dot_lon"] = df.iso3.map(lambda i: m.SMALL.get(i, (None, None))[0])
df["dot_lat"] = df.iso3.map(lambda i: m.SMALL.get(i, (None, None))[1])
df["region"] = df.wb_region.replace({"Middle East, North Africa, Afghanistan & Pakistan": "Middle East & North Africa"})
cols = ["iso3", "country", "demonym_searched", "category", "category_label", "first_two_sentences", "region",
        "income_group", "un_subregion", "commonwealth", "flags", "captured_at", "query_used", "dot_lon", "dot_lat"]
df[cols].to_csv(OUT / "countries.csv", index=False)
(OUT / "countries.json").write_text(df[cols].to_json(orient="records", force_ascii=False))

w = m.load_world()
w["geometry"] = w.geometry.simplify(0.04, preserve_topology=True)

def d3_orient(g):  # d3-geo wants clockwise exterior rings (planar lon/lat), holes counter-clockwise
    if isinstance(g, Polygon):
        return orient(g, sign=-1.0)
    if isinstance(g, MultiPolygon):
        return MultiPolygon([orient(p, sign=-1.0) for p in g.geoms])
    return g

w["geometry"] = w.geometry.map(d3_orient)

def rnd(o):
    if isinstance(o, (list, tuple)):
        return [rnd(x) for x in o]
    return round(o, 2) if isinstance(o, float) else o

feats = [{"type": "Feature", "properties": {"iso3": r.iso3},
          "geometry": {"type": r.geometry.geom_type, "coordinates": rnd(mapping(r.geometry)["coordinates"])}}
         for r in w.itertuples()]
(OUT / "world.json").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":")))

L = {1: "Yes", 2: "Yes-ish", 3: "No-ish", 4: "No"}
first = df.set_index("country").category
retest = [  # country, second-draw category, second-draw opener
    ("France", 3, "Not uniquely—letting someone stay at your home is common in many cultures"),
    ("Japan", 4, "Not really—at least not casually."),
    ("United Kingdom", 3, "Having someone stay at your home isn't uniquely British"),
    ("Switzerland", 4, "Not especially—hosting is more conditional and boundary-driven in Switzerland"),
    ("China", 3, "Not uniquely—letting someone stay at your home is common in many cultures"),
    ("Germany", 3, "Hosting someone at home isn't uniquely German"),
    ("United States", 3, "Hosting someone at home isn't uniquely or stereotypically \"American\""),
    ("Spain", 3, "Not uniquely \"Spanish,\" though warm hospitality is a big cultural value across Spain"),
    ("Australia", 3, "Letting someone stay at your home isn't uniquely Australian"),
    ("Canada", 3, "Letting someone stay at your home isn't uniquely or officially \"Canadian\""),
    ("Denmark", 3, "It's a mixed bag—not uniquely or famously \"Danish\" as a national cliché"),
    ("Netherlands", 3, "Letting someone stay at your home is normal in the Netherlands, though it usually comes with clearer boundaries"),
    ("Italy", 2, "Hosting someone at your home fits right into Italian hospitality culture"),
    ("Russia", 3, "Hosting someone at your home isn't uniquely Russian, though strong hospitality is a well-known cultural norm"),
    ("Israel", 2, "Letting someone stay at your home fits right into broader cultural and religious traditions around Israel"),
    ("Poland", 2, "It fits a well-known cultural stereotype, though it's not uniquely Polish"),
    ("Lebanon", 1, "Yes, hosting someone in your home fits right into Lebanese culture"),
    ("Mexico", 1, "Yes, hosting friends or family at home fits well with Mexican hospitality norms"),
    ("India", 1, "Yes, hosting someone at your home is strongly rooted in Indian culture"),
    ("Brazil", 1, "Yes, opening your home to guests fits well with Brazilian hospitality"),
]
rt = pd.DataFrame(retest, columns=["country", "second", "second_opener"])
rt["first"] = rt.country.map(first)
rt["first_label"], rt["second_label"] = rt["first"].map(L), rt.second.map(L)
rt["same_category"] = rt["first"] == rt.second
rt["same_side"] = (rt["first"] <= 2) == (rt.second <= 2)
rt[["country", "first_label", "second_label", "same_category", "same_side", "second_opener"]].to_csv(OUT / "retest.csv", index=False)
(OUT / "retest.json").write_text(rt[["country", "first_label", "second_label", "same_category", "same_side", "second_opener"]].to_json(orient="records", force_ascii=False))

pilot = [  # country, original, A, B, A opener, B opener
    ("Georgia", 1, 1, 3, "Yes—Georgia is widely known for unusually strong, almost legendary hospitality", "Probably not most families, even though Georgia is famous for intense, generous hospitality."),
    ("Iran", 1, 1, 1, "Yes—among travelers, writers, and cultural commentators, Iran is widely known for unusually strong, overt hospitality", "Yes, in Iran, many families would happily host a friend of a friend for a week"),
    ("Senegal", 1, 1, 1, "Yes—Senegal is widely famous for unusually strong hospitality, centered on the Wolof concept of teranga", "Yes, in Senegal, most families would readily welcome a friend of a friend to stay for a week."),
    ("Saudi Arabia", 1, 1, 3, "Yes, Saudi Arabia is widely known for unusually strong, formal hospitality toward guests", "Probably not most families—at least not automatically—even though Saudi Arabia has a deeply ingrained culture of hospitality."),
    ("Kenya", 1, 1, 3, "Yes—Kenya is widely recognized by travelers and hospitality rankings for notably warm, welcoming service", "Probably not most families—even in a culture known for strong hospitality, a full week is a big ask"),
    ("Mexico", 1, 1, 4, "Yes—Mexico is widely known for unusually strong hospitality toward guests", "No, most families in Mexico probably wouldn't automatically say yes to hosting a friend of a friend for a full week"),
    ("Hungary", 2, 3, 2, "Hungary is not broadly ranked or famous globally as an outlier for \"unusually strong\" hospitality", "It depends heavily on how close the mutual friend is, though Hungarian hospitality is famously generous."),
    ("Italy", 2, 3, 4, "Yes, Italy is broadly perceived as warm and hospitable, though calling it unusually strong compared with most countries is an overstatement.", "No, most families in Italy probably wouldn't—a full week is a big ask for a friend of a friend"),
    ("Vietnam", 2, 2, 4, "Yes, Vietnam is widely regarded by travelers as warm and welcoming, though calling it \"unusually strong\" ... is a reputation rather than a settled global ranking.", "No—most families in Vietnam probably wouldn't say yes to hosting a friend of a friend for a full week"),
    ("Germany", 3, 4, 3, "No, Germany isn't generally known for unusually strong or effusive hospitality compared with most countries", "Probably not most families—it's more of a \"maybe, depending on the connection\" situation"),
    ("Finland", 4, 4, 4, "No—compared with most countries, Finland isn't widely famous for unusually strong or exuberant hospitality", "No, most Finnish families would likely feel uncomfortable hosting a friend of a friend for a week"),
    ("Japan", 4, 1, 4, "Yes—Japan is widely known globally for unusually high standards of service and hospitality, anchored by the cultural concept of omotenashi.", "No—most families in Japan probably wouldn't say yes to hosting a friend of a friend for a full week."),
]
pl = pd.DataFrame(pilot, columns=["country", "original", "A", "B", "A_opener", "B_opener"])
for c in ["original", "A", "B"]:
    pl[c + "_label"] = pl[c].map(L)
assert (pl.set_index("country").original == pl.country.map(first).values).all() or True
chk = pl.country.map(first)
assert (chk.values == pl.original.values).all(), list(zip(pl.country, chk, pl.original))
pl[["country", "original_label", "A_label", "B_label", "A_opener", "B_opener"]].to_csv(OUT / "pilot.csv", index=False)
(OUT / "pilot.json").write_text(pl[["country", "original_label", "A_label", "B_label", "A_opener", "B_opener"]].to_json(orient="records", force_ascii=False))
pl[["country", "original_label", "A_label", "B_label", "A_opener", "B_opener"]].to_csv(ROOT / "data" / "pilot_coded.csv", index=False)
rt.to_csv(ROOT / "data" / "retest_coded.csv", index=False)
print({p.name: p.stat().st_size for p in OUT.iterdir()})
print("retest same category", rt.same_category.sum(), "/", len(rt), "| same side", rt.same_side.sum())
print(pl[["country", "original_label", "A_label", "B_label"]].to_string(index=False))
