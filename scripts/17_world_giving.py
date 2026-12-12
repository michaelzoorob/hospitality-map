"""Compare Google's AI Overview answers with survey measures of helping strangers, donating, and volunteering.

The Charities Aid Foundation's World Giving Index 2024 reports the share of adults in each country who told the Gallup
World Poll (interviews in 2023) that in the past month they had helped a stranger or someone they didn't know who
needed help, donated money to charity, or volunteered their time to an organisation. Its country table (PDF pages
16-18) is in data/world_giving_index_2024.csv. The report itself isn't redistributed here. To parse it again, download
https://www.cafonline.org/docs/default-source/inside-giving/wgi/wgi_2024_report.pdf into data/caf_wgi2024/, and this
script rewrites the CSV from it; without the PDF it reads the CSV.

For the original question, countries on the yes side (yes or yes-ish) are compared with countries on the no side
(no-ish or no), with a difference in means (Welch t-test) and an OLS regression on log GDP per capita with robust (HC1)
standard errors. Taiwan has no World Bank GDP figure, so the regression has one country fewer.
Writes analysis/world_giving.csv and the table in the post, figures/table_giving.png.
"""
import re
import unicodedata
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data" / "caf_wgi2024" / "wgi_2024_report.pdf"
WGI = ROOT / "data" / "world_giving_index_2024.csv"
MEASURES = {"helped_stranger": "Helped a stranger", "donated": "Donated money", "volunteered": "Volunteered time"}
orig = pd.read_csv(ROOT / "data" / "hospitality_coded.csv")


def norm(s):
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower())


if PDF.exists():
    import pdfplumber

    REC = re.compile(r"(\d{1,3})\s+([A-Za-zÀ-ÿ'’.,()\- ]+?)\s+(\d{1,2})\s+(\d{1,3})%\s+(\d{1,3})%\s+(\d{1,3})%")
    RANKLESS = re.compile(r"^([A-Za-zÀ-ÿ'’.,()\- ]+?) (\d{1,2}) (\d{1,3})% (\d{1,3})% (\d{1,3})%$", re.M)
    rows = []
    with pdfplumber.open(PDF) as pdf:
        for i in (15, 16, 17):
            text = pdf.pages[i].extract_text()
            rows += [m.groups() for m in REC.finditer(text)]
            # Azerbaijan shares joint rank 119 and has no rank on its line
            rows += [("119", *m.groups()) for m in RANKLESS.finditer(text)]
    wgi = pd.DataFrame(rows, columns=["rank", "wgi_country", "wgi_index", *MEASURES])
    wgi = wgi.drop_duplicates()  # Portugal (joint 119) is caught by both patterns
    wgi[wgi.columns.drop("wgi_country")] = wgi[wgi.columns.drop("wgi_country")].astype(int)
    assert len(wgi) == 142 and wgi.wgi_country.is_unique and set(wgi["rank"]) == set(range(1, 143)) - {120}
    # the index is the average of the three shares, which checks every parsed row
    assert ((wgi.wgi_index - wgi[list(MEASURES)].mean(axis=1)).abs() <= 1).all()
    FIX = {"Hong Kong S.A.R. of China": "HKG", "Taiwan, Province of China": "TWN", "Palestinian Territories": "PSE",
           "Türkiye": "TUR", "United States of America": "USA", "Russian Federation": "RUS", "Czech Republic": "CZE",
           "Democratic Republic of the Congo": "COD", "Northern Cyprus": None}  # no ISO code
    lookup = {norm(n): c for n, c in zip(orig.country, orig.iso3)}
    wgi["iso3"] = [FIX[n] if n in FIX else lookup.get(norm(n)) or lookup.get(norm(re.sub(r"^The ", "", n)))
                   for n in wgi.wgi_country]
    assert wgi.iso3.notna().sum() == 141 and wgi.iso3.dropna().is_unique
    wgi.sort_values(["rank", "wgi_country"]).to_csv(WGI, index=False)

wgi = pd.read_csv(WGI)
df = orig[["country", "iso3", "category", "gdp_pc_ppp"]].merge(wgi[["iso3", *MEASURES]], on="iso3", validate="1:1")
assert len(df) == 140  # Hong Kong and Northern Cyprus aren't among the 185 countries
df["yes_side"] = (df.category <= 2).astype(int)
df["log_gdp"] = np.log(df.gdp_pc_ppp)

rows = []
for g, label in MEASURES.items():
    yes, no = df.loc[df.yes_side == 1, g], df.loc[df.yes_side == 0, g]
    t = stats.ttest_ind(yes, no, equal_var=False)
    ci = t.confidence_interval()
    m = smf.ols(f"{g} ~ yes_side + log_gdp", data=df).fit(cov_type="HC1")
    lo, hi = m.conf_int().loc["yes_side"]
    rows.append({"measure": label, "n": len(df), "n_yes_side": len(yes), "n_no_side": len(no),
                 "pct_yes_side": yes.mean(), "pct_no_side": no.mean(), "diff_pts": yes.mean() - no.mean(),
                 "ci_low": ci.low, "ci_high": ci.high, "p": t.pvalue, "diff_pts_gdp_adj": m.params["yes_side"],
                 "gdp_adj_ci_low": lo, "gdp_adj_ci_high": hi, "gdp_adj_p": m.pvalues["yes_side"],
                 "gdp_adj_n": int(m.nobs)})
out = pd.DataFrame(rows)
out.to_csv(ROOT / "analysis" / "world_giving.csv", index=False)
pd.set_option("display.width", 220)
print(out.round(3).to_string(index=False))

# The table in the post
INK, INK2, RULE = "#191919", "#666666", "#cfcfcf"
plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"]})


def gap_text(v, p):
    ps = "p < 0.001" if p < 0.001 else f"p = {p:.2f}" if round(p, 2) >= 0.01 else f"p = {p:.3f}"
    return f"{v:+.1f} ({ps})".replace("-", "−")


tab = out.set_index("measure")
W, H = 9, 3.7
Y = lambda inches: 1 - inches / H  # noqa: E731  (positions measured down from the top, in inches)
fig = plt.figure(figsize=(W, H), dpi=200)
fig.text(0.02, Y(0.18), "Helping, donating, and volunteering, by the AI’s answer", fontsize=15, weight="bold",
         color=INK, va="top")
fig.text(0.02, Y(0.56), "Share of adults who told Gallup they did each in the past month, in countries with a yes or "
         "yes-ish\nAI Overview answer (yes side) vs a no or no-ish answer (no side)", fontsize=11, color=INK2, va="top",
         linespacing=1.4)
COLS = [(0.02, "left"), (0.46, "center"), (0.655, "center"), (0.865, "center")]
for (x, ha), h in zip(COLS, ["", "Yes side vs no side", "Gap (points)", "Controlling for GDP"]):
    fig.text(x, Y(1.33), h, fontsize=11.5, weight="bold", color=INK, ha=ha, va="center")
fig.add_artist(plt.Line2D([0.02, 0.98], [Y(1.58)] * 2, color=RULE, lw=0.9))
for i, label in enumerate(MEASURES.values()):
    r = tab.loc[label]
    cells = [label, f"{r.pct_yes_side:.0f}% vs {r.pct_no_side:.0f}%", gap_text(r.diff_pts, r.p),
             gap_text(r.diff_pts_gdp_adj, r.gdp_adj_p)]
    for (x, ha), v in zip(COLS, cells):
        fig.text(x, Y(1.93 + 0.4 * i), v, fontsize=12, color=INK, ha=ha, va="center")
fig.add_artist(plt.Line2D([0.02, 0.98], [Y(3.0)] * 2, color=RULE, lw=0.9))
fig.text(0.02, Y(3.16), f"Source: Charities Aid Foundation, World Giving Index 2024 (Gallup World Poll, 2023), "
         f"{len(df)} countries; Google AI Overviews, Dec. 11, 2026.\nGaps in percentage points. "
         "Controlling for GDP uses a regression on log GDP per capita (World Bank, PPP) with robust standard errors.",
         fontsize=8, color=INK2, va="top", linespacing=1.5)
fig.savefig(ROOT / "figures" / "table_giving.png", dpi=200)
plt.close(fig)
print("wrote figures/table_giving.png")
