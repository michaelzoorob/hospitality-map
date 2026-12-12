"""Code the U.S. state answers and the two robustness checks, and write light descriptive stats.

Same scoring as the countries, by how the overview opens, with one category the states needed:

  Yes        an explicit cultural yes ("Culturally, yes—", "Yes—culturally")
  Yes-ish    no literal yes, but the opening affirms a cultural fit ("fits right into ... Southern hospitality")
  Law only   the opening answers whether hosting is legal or allowed in the state ("Yes, hosting a guest is
             generally allowed in Tennessee", "Legally, yes") and says nothing about whether it is
             characteristic of the state. Several open with a literal "Yes", but the yes is about the law,
             so they are not counted as cultural yeses.
  No-ish     no literal no, but the opening denies distinctiveness or calls hosting ordinary
             ("isn't uniquely Utah", "normal anywhere", "common everywhere"), as with "Not uniquely" for countries
  No         opens with a literal "No" (as with North Korea, the only literal "No" among the countries)

Main-clause rule as before: "fits general Midwestern hospitality, though it isn't uniquely Iowa" is Yes-ish,
"common everywhere, though Texas leans heavily on a reputation for neighborly hospitality" is No-ish.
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

ORDER = ["Yes", "Yes-ish", "Law only", "No-ish", "No"]
SIDE = {"Yes": "yes side", "Yes-ish": "yes side", "Law only": "law only", "No-ish": "no side", "No": "no side"}

# Hand codes for the main run; every state not listed is No-ish (checked below).
CODES = {
    "New York": "Yes", "Kentucky": "Yes", "South Carolina": "Yes", "Mississippi": "Yes", "Oklahoma": "Yes",
    "South Dakota": "Yes", "North Carolina": "Yes", "Hawaii": "Yes",
    "Louisiana": "Yes-ish", "Nebraska": "Yes-ish", "Wyoming": "Yes-ish", "Minnesota": "Yes-ish",
    "Vermont": "Yes-ish", "Iowa": "Yes-ish",
    "Tennessee": "Law only", "Kansas": "Law only", "Virginia": "Law only", "Arkansas": "Law only",
    "Missouri": "Law only", "Montana": "Law only", "Indiana": "Law only", "Maryland": "Law only",
    "New Hampshire": "Law only",
    "Delaware": "No", "Ohio": "No", "Alabama": "No",
}
FLAGS = {
    "Delaware": "literal 'No' that there is a Delaware rule or tradition; also asks whether 'very demure' was meant; "
                "a second search opened 'There is no special Delaware tradition' (No-ish)",
    "Ohio": "literal 'No', but what it denies is uniqueness ('isn't uniquely Ohio'); a second search dropped the 'No' (No-ish)",
    "Alabama": "literal 'No', but what it denies is uniqueness; a second search dropped the 'No' (No-ish)",
    "Tennessee": "opens 'Yes', but the yes is about legality ('generally allowed')",
    "Indiana": "opens 'Yes', but the yes is about legality ('generally allowed')",
    "Maryland": "opens 'Yes', but the yes is about legality; a second search opened 'completely normal in Maryland' (No-ish)",
    "New Hampshire": "opens 'Yes' to 'normal and generally allowed'; the rest is legal",
    "Kansas": "'Legally, yes'; its one cultural line says only that 'very Kansas' isn't a legal standard",
    "Nevada": "borderline: 'totally normal in Nevada', with no explicit denial of distinctiveness",
    "Idaho": "borderline: 'normal day-to-day life' in Idaho, then 'no special statewide Idaho rule'",
    "Texas": "borderline: 'common everywhere, though Texas leans heavily on a reputation for neighborly hospitality'; "
             "the demonym 'Texan' got Yes-ish",
    "Iowa": "borderline: 'fits general Midwestern hospitality, though it isn't uniquely Iowa'",
    "Minnesota": "unstable: a second search and the demonym 'Minnesotan' both came back No-ish",
    "Georgia": "notes the state/country ambiguity, then answers about the U.S. state",
    "New York": "answer is about New York City",
    "Washington": "searched as 'Washington State'",
}
CHECK_CODES = {
    "D1": "Yes-ish", "D2": "No", "D3": "No-ish", "D4": "Yes", "D5": "Yes", "D6": "No-ish", "D7": "Yes",
    "D8": "Yes-ish", "D9": "No-ish", "D10": "No-ish", "D11": "No-ish", "D12": "No",
    "R1": "No-ish", "R2": "No-ish", "R3": "No-ish", "R4": "Law only", "R5": "No-ish", "R6": "No-ish", "R7": "Yes",
    "R8": "No-ish",
}
LAW_OPEN_RE = re.compile(r"allowed|legal", re.I)
NOISH_RE = re.compile(r"uniquely|normal (anywhere|everywhere|in|day|socially)|common everywhere|universal|"
                      r"not just|completely normal|totally normal", re.I)
LAW_TALK_RE = re.compile(r"tenan|lease|landlord|evict|zoning|occupan", re.I)


def parse_blocks(path, fields):
    rows, cur = [], None
    for line in Path(path).read_text().splitlines():
        if line.startswith("#"):
            continue
        if line.startswith("=== "):
            if cur:
                rows.append(cur)
            cur = dict(zip(fields, [s.strip() for s in line[4:].split("|")]))
            cur["text"] = []
        elif cur is not None:
            cur["text"].append(line)
    if cur:
        rows.append(cur)
    for r in rows:
        r["text"] = "\n".join(r["text"]).strip()
    return pd.DataFrame(rows)


def check_rules(df):
    for _, r in df.iterrows():
        o, s2 = r.first_two_sentences, r.first_two_sentences
        if r.category == "Yes":
            assert re.match(r"(Culturally, yes|Yes\b)", o), r.state
        elif r.category == "Law only":
            assert LAW_OPEN_RE.search(o.split(". ")[0]), r.state
        elif r.category == "No-ish":
            assert NOISH_RE.search(s2), r.state
            assert not o.startswith("No"), r.state
        elif r.category == "No":
            assert re.match(r"No\b", o), r.state


def table(df, by, order=None):
    t = pd.crosstab(df[by], df.category).reindex(columns=ORDER, fill_value=0)
    if order:
        t = t.reindex(order)
    t["states"] = t[ORDER].sum(axis=1)
    t["yes side"] = t["Yes"] + t["Yes-ish"]
    t["no side"] = t["No-ish"] + t["No"]
    t["yes side %"] = (100 * t["yes side"] / t["states"]).round(0).astype(int)
    return t


def main():
    st = pd.read_csv(DATA / "states.csv").merge(pd.read_csv(DATA / "states_context.csv").drop(columns="source"),
                                                on="state")
    raw = parse_blocks(DATA / "states_raw_results.txt", ["run_order", "state", "status", "overview_chars", "captured_at"])
    assert len(raw) == 50 and raw.state.is_unique and set(raw.state) == set(st.state)
    assert (raw.status == "ok").all()
    raw["first_two_sentences"] = raw.text.map(c.first_sentences)
    raw["opener"] = raw.text.map(c.opener)
    raw["category"] = raw.state.map(CODES).fillna("No-ish")
    raw["side"] = raw.category.map(SIDE)
    raw["flags"] = raw.state.map(FLAGS).fillna("")
    raw["leak"] = raw.text.str.contains(c.LEAK_RE)
    raw["mentions_southern_hospitality"] = raw.first_two_sentences.str.contains("Southern hospitality|Southern reputation", case=False)
    raw["mentions_midwest"] = raw.first_two_sentences.str.contains("Midwest", case=False)
    raw["talks_law"] = raw.text.str.contains(LAW_TALK_RE)
    raw["mentions_new_york"] = raw.text.str.contains(c.NY_RE) & (raw.state != "New York")
    check_rules(raw)
    df = st.merge(raw.drop(columns=["status"]), on="state")
    df["category"] = pd.Categorical(df.category, ORDER, ordered=True)
    df = df.sort_values(["category", "state"])
    keep = ["state", "postal", "census_region", "census_division", "winner_2024", "median_hh_income_2023",
            "population_2020", "query", "category", "side", "first_two_sentences", "opener", "flags", "leak",
            "mentions_southern_hospitality", "mentions_midwest", "talks_law", "mentions_new_york", "run_order",
            "overview_chars", "captured_at", "tile_row", "tile_col", "demonym"]
    df[keep].to_csv(DATA / "states_coded.csv", index=False)

    # robustness checks
    ch = parse_blocks(DATA / "states_checks_raw.txt", ["check_id", "state", "term", "status", "overview_chars", "captured_at"])
    assert len(ch) == 20 and set(ch.check_id) == set(CHECK_CODES)
    ch["kind"] = ch.check_id.str[0].map({"D": "demonym wording", "R": "same query again"})
    ch["check_category"] = ch.check_id.map(CHECK_CODES)
    ch["check_side"] = ch.check_category.map(SIDE)
    ch["check_first_two_sentences"] = ch.text.map(c.first_sentences)
    ch = ch.merge(df[["state", "category", "side"]].rename(columns={"category": "main_category", "side": "main_side"}),
                  on="state")
    ch["main_category"] = ch.main_category.astype(str)
    ch["same_category"] = ch.check_category == ch.main_category
    ch["same_side"] = ch.check_side == ch.main_side
    ch[["check_id", "kind", "state", "term", "main_category", "check_category", "same_category", "same_side",
        "check_first_two_sentences", "captured_at"]].to_csv(DATA / "states_checks_coded.csv", index=False)

    # stats
    n = len(df)
    counts = df.category.value_counts().reindex(ORDER)
    region = table(df, "census_region", ["South", "Midwest", "Northeast", "West"])
    vote = table(df.assign(vote=df.winner_2024.map({"R": "Trump won (31)", "D": "Harris won (19)"})), "vote")
    inc = df.groupby("side", observed=True).median_hh_income_2023.median()
    df["income_tercile"] = pd.qcut(df.median_hh_income_2023, 3, labels=["Lowest third", "Middle third", "Highest third"])
    terc = table(df, "income_tercile", ["Lowest third", "Middle third", "Highest third"])
    pop = (df.groupby("side", observed=True).population_2020.sum() / df.population_2020.sum() * 100).round(0)
    dem = ch[ch.kind == "demonym wording"]
    ret = ch[ch.kind == "same query again"]
    law_main = set(df[df.category == "Law only"].state)
    dem_law = dem[dem.state.isin(law_main)]

    lines = ["# U.S. states: Google AI Overview answers to “Is it very [State] to let someone stay at your home?”", "",
             "Generated by `scripts/11_states_code.py`. One search per state on Dec. 11, 2026 (evening, New York).", "",
             "## Answer categories", "", "| Category | States | Share |", "|---|---|---|"]
    lines += [f"| {k} | {v} | {v / n:.0%} |" for k, v in counts.items()]
    lines += ["", f"Yes side {int(counts['Yes'] + counts['Yes-ish'])}, law only {int(counts['Law only'])}, "
              f"no side {int(counts['No-ish'] + counts['No'])}.", ""]
    for cat in ORDER:
        lines.append(f"- **{cat}:** " + ", ".join(df[df.category == cat].state))
    lines += ["", "## By Census region", "", region.to_markdown(), "",
              "## By 2024 presidential winner", "", vote.to_markdown(), "",
              "## By median household income (ACS 2023), terciles of the 50 states", "", terc.to_markdown(), "",
              "Median of state median household incomes: " +
              ", ".join(f"{k} ${v:,.0f}" for k, v in inc.items()), "",
              "## Share of Americans (2020 census) living in each kind of state", "",
              ", ".join(f"{k} {v:.0f}%" for k, v in pop.items()), "",
              "## Phrases", "",
              f"- “Southern hospitality” (or “Southern reputation”) in the first two sentences: "
              f"{int(df.mentions_southern_hospitality.sum())} states: "
              + ", ".join(df[df.mentions_southern_hospitality].state),
              f"- “Midwest” in the first two sentences: {int(df.mentions_midwest.sum())} states: "
              + ", ".join(df[df.mentions_midwest].state),
              f"- Captured text brings up tenants, leases, landlords, eviction, zoning or occupancy: "
              f"{int(df.talks_law.sum())} of {n}",
              f"- Leaked internal notes (“pre-fetched”): {int(df.leak.sum())}: " + ", ".join(df[df.leak].state),
              f"- Mentions New York outside the New York answer: {int(df.mentions_new_york.sum())}: "
              + ", ".join(df[df.mentions_new_york].state), "",
              "## Robustness checks", "",
              f"**Demonym wording** (“Is it very Texan…”), 12 states: same category {int(dem.same_category.sum())}/12, "
              f"same side {int(dem.same_side.sum())}/12. All {len(dem_law)} law-only states got a cultural answer "
              f"with the demonym: " + ", ".join(f"{r.state} → {r.check_category}" for r in dem_law.itertuples()) + ".", "",
              f"**Same query again**, 8 states chosen to over-represent the No and law-only answers: same category "
              f"{int(ret.same_category.sum())}/8, same side {int(ret.same_side.sum())}/8.", "",
              ch[["check_id", "state", "term", "main_category", "check_category", "same_side"]].to_markdown(index=False),
              ""]
    (ANALYSIS / "states_stats.md").write_text("\n".join(lines))

    nums = {
        "states": n, **{f"n_{k}": int(v) for k, v in counts.items()},
        "yes_side": int(counts["Yes"] + counts["Yes-ish"]), "no_side": int(counts["No-ish"] + counts["No"]),
        "south_yes_side": int(region.loc["South", "yes side"]), "south_states": int(region.loc["South", "states"]),
        "west_no_side": int(region.loc["West", "no side"]), "west_states": int(region.loc["West", "states"]),
        "northeast_no_side": int(region.loc["Northeast", "no side"]), "northeast_states": int(region.loc["Northeast", "states"]),
        "southern_hospitality_mentions": int(df.mentions_southern_hospitality.sum()),
        "talks_law": int(df.talks_law.sum()),
        "demonym_same_side": int(dem.same_side.sum()), "retest_same_side": int(ret.same_side.sum()),
        "retest_same_category": int(ret.same_category.sum()),
        "pop_share_yes_side": float(pop.get("yes side", 0)), "pop_share_no_side": float(pop.get("no side", 0)),
    }
    pd.Series(nums).to_csv(ANALYSIS / "states_numbers.csv", header=["value"])
    print(counts.to_string(), "\n")
    print(region.to_string(), "\n")
    print(vote.to_string(), "\n")
    print(terc.to_string(), "\n")
    print(pd.Series(nums).to_string())


if __name__ == "__main__":
    main()
