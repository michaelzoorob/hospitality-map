"""Every number quoted in the Substack post except the World Giving Index figure (scripts/17_world_giving.py),
written to analysis/post_numbers.csv."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_csv(ROOT / "data" / "hospitality_coded.csv")
resp = pd.read_csv(ROOT / "data" / "responses_coded.csv")
retest = pd.read_csv(ROOT / "data" / "retest_coded.csv")
pilot = pd.read_csv(ROOT / "data" / "pilot_coded.csv")

no_side = df.category >= 3
rows = []


def add(key, value, note=""):
    rows.append({"key": key, "value": value, "note": note})


add("n_countries", len(df))
add("n_searches", len(resp), "distinct queries (the two Congos share one)")
for c, lab in {1: "yes", 2: "yesish", 3: "noish", 4: "no"}.items():
    n = int((df.category == c).sum())
    add(f"n_{lab}", n)
    add(f"pct_{lab}", round(100 * n / len(df)))
add("n_no_side", int(no_side.sum()))
add("n_no_side_high_income", int((no_side & (df.income_group == "High income")).sum()))
pop = df.groupby("category").population.sum()
add("pct_pop_yes", round(100 * pop[1] / pop.sum()), "share of the 185 countries' population")

for inc in ["Low income", "Lower middle income", "Upper middle income", "High income"]:
    g = df[df.income_group == inc]
    add(f"{inc}: n", len(g))
    add(f"{inc}: pct_yes", round(100 * (g.category == 1).mean()))
    add(f"{inc}: n_no_side", int((g.category >= 3).sum()))
    add(f"{inc}: pct_no_side", round(100 * (g.category >= 3).mean()))

gdp = df.dropna(subset=["gdp_pc_ppp"]).copy()
gdp["q"] = pd.qcut(gdp.gdp_pc_ppp, 5, labels=False)
for q, g in gdp.groupby("q"):
    add(f"gdp_quintile_{int(q) + 1}: pct_no_side", round(100 * (g.category >= 3).mean()), f"n={len(g)}")
add("r_loggdp_noside", round(np.corrcoef(np.log(gdp.gdp_pc_ppp), (gdp.category >= 3).astype(float))[0, 1], 2))

for flag in ["commonwealth", "arab_league", "muslim_majority", "oecd", "eu"]:
    for val in [True, False]:
        g = df[df[flag] == val]
        add(f"{flag}={val}: n", len(g))
        add(f"{flag}={val}: pct_yes", round(100 * (g.category == 1).mean()))
        add(f"{flag}={val}: pct_no_side", round(100 * (g.category >= 3).mean()))
        add(f"{flag}={val}: n_no_side", int((g.category >= 3).sum()))

for sub in ["Western Europe", "Northern Europe", "Eastern Asia", "Southern Europe", "Eastern Europe"]:
    g = df[df.un_subregion == sub]
    add(f"{sub}: n", len(g))
    add(f"{sub}: n_no_side", int((g.category >= 3).sum()))
    add(f"{sub}: yes_side_countries", "; ".join(g.loc[g.category <= 2, "country"]))
add("South Asia (World Bank): n_yes", int(((df.wb_region == "South Asia") & (df.category == 1)).sum()))
add("South Asia (World Bank): n", int((df.wb_region == "South Asia").sum()))

r = resp.copy()
for c, lab in {1: "yes", 3: "noish"}.items():
    g = r[r.category == c]
    add(f"not_unique_in_first_two_sentences: {lab}", int(g.not_unique_disclaimer.sum()), f"of {len(g)} searches")
add("not_unique_in_first_two_sentences: yes, by country", int(df.loc[df.category == 1, "not_unique_disclaimer"].sum()),
    f"of {int((df.category == 1).sum())} countries (the Congolese answer counts for both Congos)")
add("leaked_planning_or_prefetched", int(r.leaked_planning_text.sum()))
add("mentions_new_york", int(r.mentions_new_york.sum()), "in the first ~650 characters captured")

add("retest_n", len(retest))
add("retest_same_side", int(retest.same_side.sum()))
add("retest_same_category", int(retest.same_category.sum()))
for col in ["original_label", "A_label", "B_label"]:
    add(f"pilot_no_side_{col}", int(pilot[col].isin(["No-ish", "No"]).sum()), f"of {len(pilot)}")

# Week-long-stay wording, all 185 countries (scripts 13-15)
wk = pd.read_csv(ROOT / "data" / "sharper_coded.csv").merge(df[["iso3", "arab_league"]], on="iso3", validate="1:1")
wk_yes = wk.side == "yes side"
add("week_n", len(wk))
for lab in ["Yes", "Yes-ish", "No-ish", "No"]:
    add(f"week_n_{lab}", int((wk.category_label == lab).sum()))
add("week_n_yes_side", int(wk_yes.sum()))
add("week_pct_yes_side", round(100 * wk_yes.mean()))
add("week_n_no_side", int((~wk_yes).sum()))
add("week_pct_no_side", round(100 * (~wk_yes).mean()))
orig_yes = wk.original_side == "yes side"
add("week_original_n_yes_side", int(orig_yes.sum()))
add("week_original_n_no_side", int((~orig_yes).sum()))
add("week_moved_yes_to_no", int((orig_yes & ~wk_yes).sum()))
add("week_moved_no_to_yes", "; ".join(wk.loc[~orig_yes & wk_yes, "country"]))
wns = wk[~wk_yes]
add("week_no_side_noish_probably_not", int((wns.category_label == "No-ish").sum()), f"of {len(wns)}")
add("week_no_side_mentions_hospitality", int(wns.concedes_hospitality.sum()), f"of {len(wns)}, first sentence")
add("week_no_side_pct_mentions_hospitality", round(100 * wns.concedes_hospitality.mean()))
add("week_flat_no_with_probably", int(wk.no_says_probably.sum()), f"of {int((wk.category_label == 'No').sum())}")
for c in ["Georgia", "Saudi Arabia", "Turkey", "Jordan", "Libya", "Morocco", "Senegal", "Kazakhstan"]:
    add(f"week {c}", wk.loc[wk.country == c, "category_label"].item())
al = wk[wk.arab_league]
add("week_arab_league_yes_side", int((al.side == "yes side").sum()),
    f"of {len(al)}: " + "; ".join(al.loc[al.side == "yes side", "country"]))
add("week_arab_league_flat_no", "; ".join(al.loc[al.category_label == "No", "country"]))
for reg, g in wk.groupby("wb_region"):
    add(f"week {reg}: yes_side", int((g.side == "yes side").sum()), "; ".join(g.loc[g.side == "yes side", "country"]))
flat_no = wk.category_label == "No"
add("week_flat_no_high_income", int((flat_no & (wk.income_group == "High income")).sum()), f"of {int(flat_no.sum())} flat noes")
for inc in ["Low income", "High income"]:
    g = wk[wk.income_group == inc]
    add(f"week {inc}: n", len(g))
    add(f"week {inc}: n_flat_no", int((g.category_label == "No").sum()),
        "; ".join(g.loc[g.category_label == "No", "country"]) if inc == "Low income" else "")
wrep = pilot.merge(wk[["country", "category_label"]], on="country", validate="1:1")
side_of = {"Yes": "yes", "Yes-ish": "yes", "No-ish": "no", "No": "no"}
same_side = wrep.B_label.map(side_of) == wrep.category_label.map(side_of)
add("week_repeat_n", len(wrep))
add("week_repeat_same_side", int(same_side.sum()))
add("week_repeat_switched_no_and_noish", int((same_side & (wrep.B_label != wrep.category_label)
                                              & wrep.B_label.isin(["No", "No-ish"])).sum()))

# U.S. states (scripts 09-12)
st = pd.read_csv(ROOT / "data" / "states_coded.csv").merge(
    pd.read_csv(ROOT / "data" / "states.csv")[["state", "demonym_is_adjective"]], on="state")
chk = pd.read_csv(ROOT / "data" / "states_checks_coded.csv")
add("states_n", len(st))
for lab in ["Yes", "Yes-ish", "Law only", "No-ish", "No"]:
    add(f"states_n_{lab}", int((st.category == lab).sum()))
add("states_yes_side", int((st.side == "yes side").sum()))
add("states_pct_yes_side", round(100 * (st.side == "yes side").mean()))
add("states_no_side", int((st.side == "no side").sum()))
add("countries_pct_yes_side", round(100 * (df.category <= 2).mean()))
add("states_talks_law", int(st.talks_law.sum()), "captured text mentions tenants, leases, landlords, eviction, zoning or occupancy")
add("states_southern_hospitality", "; ".join(st.loc[st.mentions_southern_hospitality, "state"]), "first two sentences")
add("states_midwest", "; ".join(st.loc[st.mentions_midwest, "state"]), "first two sentences")
for reg in ["South", "Midwest", "Northeast", "West"]:
    g = st[st.census_region == reg]
    add(f"states {reg}: n", len(g))
    add(f"states {reg}: yes_side", int((g.side == "yes side").sum()))
    add(f"states {reg}: no_side", int((g.side == "no side").sum()))
for w, who in [("R", "Trump"), ("D", "Harris")]:
    g = st[st.winner_2024 == w]
    add(f"states won by {who} in 2024: n", len(g))
    add(f"states won by {who} in 2024: yes_side", int((g.side == "yes side").sum()))
    add(f"states won by {who} in 2024: pct_yes_side", round(100 * (g.side == "yes side").mean()))
terc = pd.qcut(st.median_hh_income_2023, 3, labels=["poorest third", "middle third", "richest third"])
for t, g in st.groupby(terc, observed=True):
    add(f"states {t} by income: n", len(g))
    add(f"states {t} by income: yes_side", int((g.side == "yes side").sum()))
pop = st.groupby("side").population_2020.sum() / st.population_2020.sum()
for side in ["yes side", "no side", "law only"]:
    add(f"states pct_population {side}", round(100 * pop[side]), "2020 census")
add("states_noun_demonyms", int((~st.demonym_is_adjective).sum()))
ne = st.census_region == "Northeast"
add("states_noun_demonyms_northeast", int((~st.demonym_is_adjective & ne).sum()), f"of {int(ne.sum())} Northeastern states")
dem, ret = chk[chk.kind == "demonym wording"], chk[chk.kind == "same query again"]
add("states_demonym_n", len(dem))
add("states_demonym_changed_side", int((~dem.same_side).sum()))
add("states_demonym_same_side", int(dem.same_side.sum()))
law = dem.main_category == "Law only"
add("states_demonym_law_only_to_culture", int((law & (dem.check_category != "Law only")).sum()), f"of {int(law.sum())}")
add("states_retest_n", len(ret))
add("states_retest_same_side", int(ret.same_side.sum()))
flat = ret.main_category == "No"
add("states_retest_flat_no_softened", int((flat & (ret.check_category == "No-ish")).sum()), f"of {int(flat.sum())}")

out = pd.DataFrame(rows)
out.to_csv(ROOT / "analysis" / "post_numbers.csv", index=False)
print(out.to_string(index=False))
