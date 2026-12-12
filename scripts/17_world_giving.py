"""Compare Google's AI Overview answers with survey measures of helping strangers, donating, and volunteering.

The Charities Aid Foundation's World Giving Index 2024 reports the share of adults in each country who told the Gallup
World Poll (interviews in 2023) that in the past month they had helped a stranger or someone they didn't know who
needed help, donated money to charity, or volunteered their time to an organisation. Its country table (PDF pages
16-18) is in data/world_giving_index_2024.csv. The report itself isn't redistributed here. To parse it again, download
https://www.cafonline.org/docs/default-source/inside-giving/wgi/wgi_2024_report.pdf into data/caf_wgi2024/, and this
script rewrites the CSV from it; without the PDF it reads the CSV.

For the original question, countries on the yes side (yes or yes-ish) are compared with countries on the no side
(no-ish or no), with a difference in means (Welch t-test) and an OLS regression on log GDP per capita with robust (HC1)
standard errors. The same comparison is repeated for flat yes vs flat no, leaving out the hedged answers.
Taiwan has no World Bank GDP figure, so the regression has one country fewer.
Writes analysis/world_giving.csv and the figure in the post, figures/giving_gaps.png.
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
df["log_gdp"] = np.log(df.gdp_pc_ppp)


def compare(d, yes, comparison, measures=MEASURES):
    """Difference in means (Welch) and OLS on log GDP per capita (HC1), group `yes` minus the rest of `d`."""
    d = d.assign(yes_group=yes.astype(int))
    rows = []
    for g, label in measures.items():
        a, b = d.loc[d.yes_group == 1, g], d.loc[d.yes_group == 0, g]
        t = stats.ttest_ind(a, b, equal_var=False)
        ci = t.confidence_interval()
        m = smf.ols(f"{g} ~ yes_group + log_gdp", data=d).fit(cov_type="HC1")
        lo, hi = m.conf_int().loc["yes_group"]
        rows.append({"comparison": comparison, "measure": label, "n_yes": len(a), "n_no": len(b),
                     "pct_yes": a.mean(), "pct_no": b.mean(), "diff_pts": a.mean() - b.mean(), "ci_low": ci.low,
                     "ci_high": ci.high, "p": t.pvalue, "diff_pts_gdp_adj": m.params["yes_group"],
                     "gdp_adj_ci_low": lo, "gdp_adj_ci_high": hi, "gdp_adj_p": m.pvalues["yes_group"],
                     "gdp_adj_n": int(m.nobs)})
    return rows


# yes side (yes or yes-ish) vs no side (no-ish or no), and flat yes vs flat no (hedged answers left out)
flat = df[df.category.isin([1, 4])]
rows = compare(df, df.category <= 2, "yes side vs no side") + compare(flat, flat.category == 1, "flat yes vs flat no")
# how much the flat comparison of helping strangers depends on any one flat-no country
for c in flat.loc[flat.category == 4, "country"]:
    d = flat[flat.country != c]
    rows += compare(d, d.category == 1, f"flat yes vs flat no, without {c}", {"helped_stranger": "Helped a stranger"})
out = pd.DataFrame(rows)
out.to_csv(ROOT / "analysis" / "world_giving.csv", index=False)
pd.set_option("display.width", 240)
print(out.drop(columns=["ci_low", "ci_high", "gdp_adj_n"]).round(3).to_string(index=False))

# The figure in the post: a coefficient plot, one panel per comparison
INK, INK2, GRID, ZERO, SURFACE = "#191919", "#666666", "#e6e6e6", "#a8a8a8", "#ffffff"
SERIES = [("Raw gap", "diff_pts", "ci_low", "ci_high", "#257de0", "o"),
          ("Controlling for GDP per capita", "diff_pts_gdp_adj", "gdp_adj_ci_low", "gdp_adj_ci_high", "#f47230", "D")]
PANELS = {"yes side vs no side": ("Yes side vs no side", "yes or yes-ish ({}) vs no-ish or no ({} countries)"),
          "flat yes vs flat no": ("Flat yes vs flat no", "yes ({}) vs no ({} countries)")}
plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"]})
fig, axes = plt.subplots(1, 2, figsize=(9, 4.6), dpi=200, sharey=True, sharex=True)
fig.subplots_adjust(left=0.175, right=0.98, top=0.68, bottom=0.215, wspace=0.08)
labels = list(MEASURES.values())
for ax, (comp, (head, sub)) in zip(axes, PANELS.items()):
    t = out[out.comparison == comp].set_index("measure").loc[labels]
    for k, (name, est, lo, hi, color, marker) in enumerate(SERIES):
        y = len(labels) - 1 - np.arange(len(labels)) + (0.15 if k == 0 else -0.15)
        ax.hlines(y, t[lo], t[hi], color=color, lw=2, capstyle="round", zorder=2)
        ax.plot(t[est], y, marker, color=color, ms=8.5 if marker == "o" else 7.5, mec=SURFACE, mew=1.5, ls="none",
                zorder=3, label=name)
    ax.axvline(0, color=ZERO, lw=1, zorder=1)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    for side in ax.spines.values():
        side.set_visible(False)
    ax.tick_params(length=0, labelsize=10, labelcolor=INK2)
    first = t.iloc[0]
    ax.text(0, 1.13, head, transform=ax.transAxes, fontsize=12, weight="bold", color=INK)
    ax.text(0, 1.045, sub.format(int(first.n_yes), int(first.n_no)), transform=ax.transAxes, fontsize=9.5, color=INK2)
    ax.set_xlabel("Gap in percentage points", fontsize=9.5, color=INK2, labelpad=6)
axes[0].set_yticks(range(len(labels)))
axes[0].set_yticklabels(labels[::-1], fontsize=11.5, color=INK)
axes[0].set_ylim(-0.6, len(labels) - 0.4)
axes[0].set_xlim(-31, 26)
axes[0].set_xticks([-30, -20, -10, 0, 10, 20])
axes[0].set_xticklabels(["−30", "−20", "−10", "0", "+10", "+20"])
fig.text(0.02, 0.952, "Survey-reported generosity by country’s Google AI Search hospitality label", fontsize=15, weight="bold", color=INK)
fig.text(0.02, 0.89, "Gap in the share of adults who told Gallup they did each in the past month (yes minus no), "
         "with 95% confidence intervals", fontsize=10.5, color=INK2)
handles, names = axes[0].get_legend_handles_labels()
fig.legend(handles, names, loc="upper left", bbox_to_anchor=(0.012, 0.87), ncol=2, frameon=False, fontsize=10,
           labelcolor=INK, handletextpad=0.4, columnspacing=1.6)
fig.text(0.02, 0.035, f"Source: Charities Aid Foundation, World Giving Index 2024 (Gallup World Poll, 2023), "
         f"{len(df)} countries; Google AI Overviews, Dec. 11, 2026. Flat yes vs flat no leaves out the yes-ish and\n"
         "no-ish answers. Controlling for GDP uses a regression on log GDP per capita (World Bank, PPP) with robust "
         "standard errors.", fontsize=7.5, color=INK2, linespacing=1.5)
fig.savefig(ROOT / "figures" / "giving_gaps.png", dpi=200)
plt.close(fig)
print("wrote figures/giving_gaps.png")
