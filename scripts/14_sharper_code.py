"""Code the full run of the sharper wording and compare it with the original question.

Question (wording B of the pilot): "In {country}, would most families let a friend of a friend stay with
them for a week?", searched once for each of the 185 countries the evening of Dec. 11, 2026.

Scoring follows the pilot's coding of wording B, by how the overview opens:

  Yes      opens with a literal yes ("Yes, most families...", "Yes, many...", "Culturally, yes")
  Yes-ish  no literal yes or no, and the opening leans toward yes or leaves it open ("It is plausible for
           many families", "Many families ... are culturally inclined", "It depends heavily on how close
           the mutual friend is"; the pilot coded Hungary's "It depends" opener Yes-ish)
  No-ish   a hedged no ("Probably not most families...")
  No       opens with a literal no ("No—most families ... probably wouldn't", "Generally, no")

The No/No-ish line is mostly phrasing: "No—most families probably wouldn't" and "Probably not most families"
say nearly the same thing, and several pilot countries crossed it between two searches (see the repeat
check below). The side (Yes or Yes-ish vs No-ish or No) is the stable part.

Captures were cut at about 260 to 350 characters, so a few second sentences are incomplete.
"""
import importlib.util
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, ANALYSIS = ROOT / "data", ROOT / "analysis"
spec = importlib.util.spec_from_file_location("c", ROOT / "scripts" / "02_code_responses.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

ORDER = ["Yes", "Yes-ish", "No-ish", "No"]
SIDE = {"Yes": "yes side", "Yes-ish": "yes side", "No-ish": "no side", "No": "no side"}
INCOME_ORDER = ["Low income", "Lower middle income", "Upper middle income", "High income"]
GEORGIA_QUERY = "In the country of Georgia, would most families let a friend of a friend stay with them for a week?"

# Openers the rule below does not decide. Every other answer opens "Yes" (Yes), "No" (No) or
# "Probably not" (No-ish), and the script checks that.
CODES = {
    "Eritrea": "Yes", "Slovenia": "No",
    "Mali": "Yes-ish", "Cameroon": "Yes-ish", "Malawi": "Yes-ish", "Bahamas": "Yes-ish", "Hungary": "Yes-ish",
}
FLAGS = {
    "Eritrea": "'Culturally, yes', then says government rules can make hosting an overnight guest complicated",
    "Slovenia": "'Generally, no'",
    "Mali": "'many families would at least consider hosting for a week', though whether most would 'depends heavily'",
    "Cameroon": "'plausible for many families ... though it is not guaranteed that most would'",
    "Malawi": "'culturally inclined to show strong hospitality', though whether most would host 'depends heavily'",
    "Bahamas": "'It depends heavily on how close the mutual friend is'; coded Yes-ish like the pilot's Hungary answer",
    "Hungary": "'It depends heavily on how close the mutual friend is', as in the pilot (also Yes-ish there)",
    "Georgia": "the first search answered about the U.S. state; this is the re-search 'In the country of Georgia, ...'",
    "Niger": "mentions 'pre-fetched results' (leaked planning text)",
}
NO_DATA_RE = re.compile(r"no (reliable |hard |good )?(data|survey|tally|statistic)", re.I)


def rule(text):
    t = text.strip()
    if re.match(r"Yes\b", t):
        return "Yes"
    if re.match(r"No\b", t):
        return "No"
    if re.match(r"Probably not\b", t):
        return "No-ish"
    return None


def load():
    raw = c.parse_raw(DATA / "sharper_raw_results.txt").rename(columns={"demonym": "country"})
    order = pd.read_csv(DATA / "sharper_search_order.csv")
    assert (raw.status == "misread").sum() == 1 and raw.loc[raw.status == "misread", "country"].item() == "Georgia"
    df = raw[raw.status == "ok"].copy()  # the misread Georgia search stays in the raw file only
    assert len(df) == 185 and df.country.is_unique and set(df.country) == set(order.country)
    df = df.merge(order[["country", "iso3", "run_order", "query"]].rename(columns={"run_order": "planned"}),
                  on="country", validate="1:1")
    assert (df.run_order.str.rstrip("r").astype(int) == df.planned).all(), "run order does not match the plan"
    df["query_used"] = df["query"].where(df.country != "Georgia", GEORGIA_QUERY)
    return df.drop(columns=["planned", "query"])


def code(df):
    df["rule"] = df.text.map(rule)
    clash = set(CODES) & set(df.loc[df.rule.notna(), "country"])
    assert not clash, f"hand code given for an opener the rule decides: {clash}"
    df["category_label"] = df.country.map(CODES).fillna(df.rule)
    assert df.category_label.notna().all(), df.loc[df.category_label.isna(), "country"].tolist()
    df["category"] = df.category_label.map({lab: i + 1 for i, lab in enumerate(ORDER)})
    df["side"] = df.category_label.map(SIDE)
    df["opener"] = df.text.map(c.opener)
    df["first_sentence"] = df.text.map(lambda t: c.first_sentences(t, 1))
    df["first_two_sentences"] = df.text.map(c.first_sentences)
    df["flags"] = df.country.map(FLAGS).fillna("")
    first = df.first_sentence
    df["yes_says_many_not_most"] = (df.category_label == "Yes") & first.str.contains(r"\bmany\b", case=False) \
        & ~first.str.contains(r"\bmost\b", case=False)
    df["concedes_hospitality"] = first.str.contains(r"hospitab|hospitality|teranga", case=False)
    df["no_says_probably"] = (df.category_label == "No") & first.str.contains(r"\bprobably\b", case=False)
    df["says_no_data"] = df.first_two_sentences.str.contains(NO_DATA_RE)
    df["leaked_planning_text"] = df.text.str.contains(c.LEAK_RE)
    return df.drop(columns=["rule"])


def main():
    df = code(load())
    orig = pd.read_csv(DATA / "hospitality_coded.csv")
    orig["continent"] = orig.un_subregion.map(
        lambda s: "Africa" if "Africa" in s else "Europe" if "Europe" in s else
        "Americas" if s in {"Caribbean", "Central America", "South America", "Northern America"} else
        "Oceania" if s in {"Australia and New Zealand", "Melanesia", "Micronesia", "Polynesia"} else "Asia")
    keep = ["country", "iso3", "wb_region", "income_group", "continent", "population", "gdp_pc_ppp",
            "category", "category_label"]
    df = df.merge(orig[keep].rename(columns={"category": "original_category", "category_label": "original_label"}),
                  on=["country", "iso3"], validate="1:1")
    assert len(df) == 185
    df["original_side"] = df.original_label.map(SIDE)
    cols = ["country", "iso3", "run_order", "status", "overview_chars", "captured_at", "capture_note", "query_used",
            "category", "category_label", "side", "opener", "first_two_sentences", "flags",
            "yes_says_many_not_most", "concedes_hospitality", "no_says_probably", "says_no_data",
            "leaked_planning_text", "original_category", "original_label", "original_side",
            "wb_region", "income_group", "continent", "population", "gdp_pc_ppp"]
    df.sort_values("country")[cols].to_csv(DATA / "sharper_coded.csv", index=False)

    # Greenland (see 02_code_responses.py): shown on the week-long map but not counted among the 185 countries
    gl = c.parse_raw(DATA / "greenland_raw_results.txt").rename(columns={"demonym": "country"})
    gl = code(gl[gl.run_order == "week"].copy())
    assert len(gl) == 1
    gl["iso3"] = "GRL"
    gl["query_used"] = "In Greenland, would most families let a friend of a friend stay with them for a week?"
    gl[[k for k in cols if k in gl.columns and k != "run_order"]].to_csv(DATA / "greenland_sharper_coded.csv",
                                                                      index=False)
    print("Greenland (shown on the map, not counted):", gl.category_label.item())

    # ---- pilot repeat: the same 12 countries were searched with this wording about 3.5 hours earlier
    pilot = pd.read_csv(DATA / "pilot_coded.csv")[["country", "B_label", "B_opener"]]
    rep = pilot.merge(df[["country", "category_label", "opener"]], on="country", validate="1:1")
    rep["same_category"] = rep.B_label == rep.category_label
    rep["same_side"] = rep.B_label.map(SIDE) == rep.category_label.map(SIDE)

    yes_side = df.side == "yes side"
    rows = []

    def add(key, value, note=""):
        rows.append({"key": key, "value": value, "note": note})

    add("n_countries", len(df))
    for lab in ORDER:
        add(f"n_{lab}", int((df.category_label == lab).sum()))
    add("n_yes_side", int(yes_side.sum()))
    add("pct_yes_side", round(100 * yes_side.mean()))
    add("n_no_side", int((~yes_side).sum()))
    add("pct_no_side", round(100 * (~yes_side).mean()))
    oy = df.original_side == "yes side"
    add("original_n_yes_side", int(oy.sum()))
    add("original_pct_yes_side", round(100 * oy.mean()))
    add("n_yes_side_both", int((oy & yes_side).sum()), "yes side under both questions")
    add("n_moved_yes_to_no", int((oy & ~yes_side).sum()), "original yes side, sharper no side")
    add("n_moved_no_to_yes", int((~oy & yes_side).sum()),
        ", ".join(df.loc[~oy & yes_side, "country"]))
    pop = df.groupby("side").population.sum()
    add("pct_pop_yes_side", round(100 * pop["yes side"] / pop.sum()), "share of the 185 countries' population")
    add("yes_says_many_not_most", int(df.yes_says_many_not_most.sum()), f"of {int((df.category_label == 'Yes').sum())} Yes answers")
    nside = df[~yes_side]
    add("no_side_concedes_hospitality", int(nside.concedes_hospitality.sum()),
        f"of {len(nside)} no-side answers mention hospitality in the first sentence")
    add("no_says_probably", int(df.no_says_probably.sum()), f"of {int((df.category_label == 'No').sum())} literal No answers")
    add("says_no_data", int(df.says_no_data.sum()), ", ".join(df.loc[df.says_no_data, "country"]))
    add("pilot_repeat_same_side", int(rep.same_side.sum()), f"of {len(rep)}")
    add("pilot_repeat_same_category", int(rep.same_category.sum()), f"of {len(rep)}")
    for inc in INCOME_ORDER:
        g = df[df.income_group == inc]
        add(f"{inc}: n", len(g))
        add(f"{inc}: n_yes_side", int((g.side == "yes side").sum()))
        add(f"{inc}: pct_literal_no", round(100 * (g.category_label == "No").mean()))
    for reg, g in df.groupby("wb_region"):
        add(f"{reg}: n", len(g))
        add(f"{reg}: n_yes_side", int((g.side == "yes side").sum()))
    pd.DataFrame(rows).to_csv(ANALYSIS / "sharper_numbers.csv", index=False)

    # ---- markdown tables
    def group_table(by, order=None):
        g = df.groupby(by)
        t = pd.DataFrame({
            "n": g.size(),
            "yes side (sharper)": g.apply(lambda x: int((x.side == "yes side").sum()), include_groups=False),
            "yes side (original)": g.apply(lambda x: int((x.original_side == "yes side").sum()), include_groups=False),
            "% literal No (sharper)": g.apply(lambda x: round(100 * (x.category_label == "No").mean()),
                                              include_groups=False),
            "yes-side countries (sharper)": g.apply(lambda x: ", ".join(x.loc[x.side == "yes side", "country"]),
                                                    include_groups=False),
        })
        return t.reindex(order) if order else t.sort_values("n", ascending=False)

    xt = pd.crosstab(df.original_label, df.category_label).reindex(index=ORDER, columns=ORDER, fill_value=0)
    lines = [
        "# Sharper wording, all 185 countries",
        "",
        '"In {country}, would most families let a friend of a friend stay with them for a week?"',
        "",
        "## Counts",
        "",
        "| Category | Countries |", "|---|---|",
        *[f"| {lab} | {int((df.category_label == lab).sum())} |" for lab in ORDER],
        "",
        f"Yes side {int(yes_side.sum())} of 185 ({round(100 * yes_side.mean())}%), vs {int(oy.sum())} of 185 "
        f"({round(100 * oy.mean())}%) with the original question.",
        "",
        "## Original question (rows) vs sharper question (columns)",
        "",
        xt.to_markdown(),
        "",
        "## By income group",
        "",
        group_table("income_group", INCOME_ORDER).to_markdown(),
        "",
        "## By World Bank region",
        "",
        group_table("wb_region").to_markdown(),
        "",
        "## Pilot repeat (same wording, searched about 3.5 hours earlier)",
        "",
        rep[["country", "B_label", "category_label", "B_opener", "opener"]]
        .rename(columns={"B_label": "pilot", "category_label": "full run", "B_opener": "pilot opener",
                         "opener": "full-run opener"}).to_markdown(index=False),
        "",
        f"Same side {int(rep.same_side.sum())} of {len(rep)}; same category {int(rep.same_category.sum())} of {len(rep)}.",
        "",
        "## Yes and Yes-ish answers",
        "",
        df.loc[yes_side, ["country", "category_label", "original_label", "first_two_sentences"]]
        .sort_values(["category_label", "country"]).to_markdown(index=False),
        "",
    ]
    (ANALYSIS / "sharper_stats.md").write_text("\n".join(lines))
    print(xt, "\n")
    print(pd.DataFrame(rows).to_string(index=False))
    print("\n", rep[["country", "B_label", "category_label"]].to_string(index=False))


if __name__ == "__main__":
    main()
