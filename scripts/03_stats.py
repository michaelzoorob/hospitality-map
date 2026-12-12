"""Descriptive stats: how the four answer categories split across country groups."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "data", ROOT / "analysis"
OUT.mkdir(exist_ok=True)

df = pd.read_csv(DATA / "hospitality_coded.csv")
df["yes"] = df.category == 1
df["yes_side"] = df.category <= 2
df["no_side"] = df.category >= 3
df["flat_no"] = df.category == 4
df["score"] = 4 - df.category  # 3 = Yes ... 0 = No
df["continent"] = df.un_subregion.map(
    lambda s: "Africa" if "Africa" in s else "Europe" if "Europe" in s else
    "Americas" if s in {"Caribbean", "Central America", "South America", "Northern America"} else
    "Oceania" if s in {"Australia and New Zealand", "Melanesia", "Micronesia", "Polynesia"} else "Asia"
)
df["wb_region_short"] = df.wb_region.replace({
    "Middle East, North Africa, Afghanistan & Pakistan": "Middle East & N. Africa (+AFG, PAK)",
    "Latin America & Caribbean": "Latin America & Caribbean",
})
INCOME_ORDER = ["Low income", "Lower middle income", "Upper middle income", "High income"]


def summarize(by, order=None):
    g = df.groupby(by)
    t = pd.DataFrame({
        "n": g.size(),
        "% Yes": g.yes.mean() * 100,
        "% Yes or Yes-ish": g.yes_side.mean() * 100,
        "% No-ish or No": g.no_side.mean() * 100,
        "% flat No": g.flat_no.mean() * 100,
        "No-side countries": g.apply(lambda x: ", ".join(x.loc[x.no_side, "country"]), include_groups=False),
    })
    if order:
        t = t.reindex(order)
    else:
        t = t.sort_values("% No-ish or No")
    return t.round(0)


def md(t, title):
    lines = [f"### {title}", "", "| " + " | ".join([t.index.name or ""] + list(t.columns)) + " |",
             "|" + "---|" * (len(t.columns) + 1)]
    for idx, row in t.iterrows():
        def fmt(v):
            if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, np.integer, np.floating)) or pd.isna(v):
                return str(v)
            return str(int(round(v))) if abs(v - round(v)) < 1e-9 else f"{v:.1f}"
        vals = [fmt(v) for v in row]
        lines.append("| " + " | ".join([str(idx)] + vals) + " |")
    return "\n".join(lines) + "\n"


sections = []
overall = df.category_label.value_counts().reindex(["Yes", "Yes-ish", "No-ish", "No"])
pop = df.groupby("category_label").population.sum().reindex(overall.index)
ov = pd.DataFrame({"countries": overall, "% of countries": (overall / len(df) * 100).round(1),
                   "population (bn)": (pop / 1e9).round(2), "% of population": (pop / pop.sum() * 100).round(1)})
ov.index.name = "category"
sections.append(md(ov, "Overall (185 countries)"))

for by, title, order in [
    ("wb_region_short", "By World Bank region", None),
    ("income_group", "By World Bank income group", INCOME_ORDER),
    ("continent", "By continent", None),
    ("un_subregion", "By UN subregion", None),
    ("commonwealth", "Commonwealth members vs. not", None),
    ("oecd", "OECD members vs. not", None),
    ("eu", "EU members vs. not", None),
    ("arab_league", "Arab League vs. not", None),
    ("muslim_majority", "Muslim-majority vs. not", None),
]:
    t = summarize(by, order)
    t.index.name = by
    sections.append(md(t, title))
    t.assign(grouping=by).to_csv(OUT / f"group_stats_{by}.csv")

# Europe close-up
eu_rows = df[df.continent == "Europe"].sort_values(["category", "country"])
sections.append("### Europe, country by country\n\n" + "\n".join(
    f"- {r.country}: {r.category_label}" for r in eu_rows.itertuples()) + "\n")

# income gradient and GDP
gdp = df.dropna(subset=["gdp_pc_ppp"]).copy()
gdp["log_gdp"] = np.log(gdp.gdp_pc_ppp)
r_gdp = np.corrcoef(gdp.log_gdp, gdp.no_side.astype(float))[0, 1]
med = gdp.groupby("category_label").gdp_pc_ppp.median().reindex(["Yes", "Yes-ish", "No-ish", "No"]).round(-2)
gdp["gdp_quintile"] = pd.qcut(gdp.gdp_pc_ppp, 5, labels=["Q1 (poorest)", "Q2", "Q3", "Q4", "Q5 (richest)"])
q = gdp.groupby("gdp_quintile", observed=True).agg(n=("country", "size"), no_side=("no_side", "mean"),
                                                   flat_no=("flat_no", "mean"))
sections.append(
    "### Income gradient\n\n"
    f"- Correlation between log GDP per capita (PPP) and landing on the no side: r = {r_gdp:.2f} "
    f"(n = {len(gdp)} with GDP data)\n"
    + "- Median GDP per capita (PPP) by category: " + ", ".join(f"{k} ${v:,.0f}" for k, v in med.items()) + "\n"
    + "- Share on the no side by GDP-per-capita quintile: "
    + ", ".join(f"{i} {row.no_side*100:.0f}% (n={row.n})" for i, row in q.iterrows()) + "\n"
)

# rich countries on the yes side, poorer countries on the no side
rich_yes = df[(df.income_group == "High income") & (df.category == 1)].country.tolist()
nonrich_no = df[(df.income_group != "High income") & df.no_side].country.tolist()
sections.append(
    "### Exceptions to the income pattern\n\n"
    f"- High-income countries that got a flat Yes ({len(rich_yes)}): {', '.join(rich_yes)}\n"
    f"- Non-high-income countries on the no side ({len(nonrich_no)}): {', '.join(nonrich_no)}\n"
)

(OUT / "stats_tables.md").write_text("# Descriptive stats\n\n" + "\n".join(sections))
print((OUT / "stats_tables.md").read_text()[:6000])
