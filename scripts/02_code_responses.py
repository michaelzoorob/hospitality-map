"""Parse the raw AI Overview captures, apply the hand coding, and build country-level data.

Coding scheme (based on how the overview opens; the question is whether letting someone
stay over is characteristic of the culture, i.e. "very X"):

  1 Yes            opens with a literal "Yes" (incl. "Yes—", "Yes, in spirit", "Yes, in many ways")
  2 Yes-ish        no literal yes, but the lead clause affirms a cultural fit
                   ("fits right into Chilean hospitality", "a strong cultural touchstone")
  3 No-ish         no literal no, but the lead clause denies distinctiveness or calls it merely
                   ordinary ("isn't uniquely Belgian—it's common everywhere", "Not uniquely—",
                   "common in Iceland ... rather than a defining cultural trait")
  4 No             opens with a flat negative about the practice: "No", "Not really",
                   "Not especially", "Not automatically"

Judgment calls are flagged in `flags`. "Not uniquely" openers are coded 3, not 4, because they
deny uniqueness rather than the practice (they read like "isn't uniquely X", and in the retest
"Not uniquely" and "isn't uniquely" swapped places for the same country).
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

LABELS = {1: "Yes", 2: "Yes-ish", 3: "No-ish", 4: "No"}

# Hand codes for every captured demonym. Anything not listed here is an explicit "Yes" (1);
# the script asserts that every implicit "Yes" opener really starts with "Yes".
CODES = {
    # 4 = No
    "Czech": 4, "French": 4, "North Korean": 4, "Swiss": 4, "Singaporean": 4, "Norwegian": 4,
    "Finnish": 4, "Japanese": 4, "Estonian": 4, "Austrian": 4, "Korean": 4,
    # 3 = No-ish
    "Latvian": 3, "Danish": 3, "Belgian": 3, "Central African Republic": 3, "Icelandic": 3, "Slovenian": 3,
    "Luxembourgish": 3, "Australian": 3, "Uruguayan": 3, "American": 3, "British": 3, "German": 3,
    "Canadian": 3, "Dutch": 3, "Spanish": 3, "Argentinian": 3, "Chinese": 3, "Taiwanese": 3,
    "Swedish": 3, "South African": 3,
    # 2 = Yes-ish
    "Israeli": 2, "Equatorial Guinean": 2, "Saint Lucian": 2, "Costa Rican": 2, "Malaysian": 2,
    "Russian": 2, "Slovak": 2, "Cape Verdean": 2, "Trinidadian": 2, "Hungarian": 2, "Bolivian": 2,
    "Polish": 2, "Chilean": 2, "Burmese": 2, "Seychellois": 2, "Portuguese": 2, "Salvadoran": 2,
    "Vietnamese": 2, "Namibian": 2, "Italian": 2, "Bulgarian": 2, "Zimbabwean": 2, "Lithuanian": 2,
    "Mauritian": 2,
}

FLAGS = {
    "Danish": "mixed ('It's a mixed bag'); forced to No-ish",
    "Dutch": "borderline ('normal in the Netherlands, though it isn't uniquely Dutch')",
    "Slovenian": "borderline ('warmly welcomed ... depends more on relationship than national identity')",
    "Icelandic": "borderline ('common ... rather than a single defining cultural trait')",
    "South African": "borderline ('common worldwide, though in South Africa ... strong expectations')",
    "Namibian": "borderline ('broadly respected ... whether it feels very Namibian depends')",
    "Equatorial Guinean": "borderline ('widely valued ... whether it feels very Equatorial Guinean depends')",
    "Russian": "unstable: a second draw opened 'isn't uniquely Russian' (No-ish)",
    "Central African Republic": "replacement search using the country name ('Central African' was read as the region)",
    "Congolese": "one search shared by DR Congo and Republic of the Congo; text references Kinshasa",
    "Vincy": "replacement search for Saint Vincent and the Grenadines ('Vincentian' was read as St. Vincent de Paul)",
    "Macedonian": "demonym 'Macedonian' used for North Macedonia",
    "Kiwi": "demonym 'Kiwi' used for New Zealand",
}

LEAK_RE = re.compile(r"Let's (?:do|run) a quick search|pre-fetched", re.I)
NOT_UNIQUE_RE = re.compile(
    r"not (uniquely|unique|exclusive|exclusively)|isn't (uniquely|unique|exclusive|an exclusive|exclusively)"
    r"|isn't .{0,30}unique to|not .{0,20}unique to|common (everywhere|worldwide|across many cultures|in many cultures)"
    r"|it's a broad(er)? |broader .{0,40}norm rather than",
    re.I,
)
NY_RE = re.compile(r"New York|Queens", re.I)


def parse_raw(path):
    rows, cur = [], None
    for line in Path(path).read_text().splitlines():
        if line.startswith("#"):
            continue
        if line.startswith("=== "):
            if cur:
                rows.append(cur)
            run, dem, status, n, ts = [s.strip() for s in line[4:].split("|")]
            cur = {"run_order": run, "demonym": dem, "status": status, "overview_chars": int(n),
                   "captured_at": ts, "text": [], "capture_note": ""}
        elif line.startswith("[note:"):
            cur["capture_note"] = line.strip("[]").removeprefix("note: ")
        elif cur is not None:
            cur["text"].append(line)
    if cur:
        rows.append(cur)
    for r in rows:
        r["text"] = "\n".join(r["text"]).strip()
    return pd.DataFrame(rows)


SENT_SPLIT = re.compile(r"(?:(?<=[.!?])|(?<=[.!?][\"”’)]))\s+(?=[A-Z\"“(¿])")


def first_sentences(text, k=2):
    """First k sentences of body text. Short heading-like lines without end punctuation are skipped."""
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if not re.search(r"[.!?:]\s*$", line) and len(line) < 70 and out:
            continue  # section heading
        # glued sentences like '...norms.Yes, welcoming' or '..."Bissau-Guinean."In' get a space
        # (lowercase before the stop, so abbreviations like "U.S." are left alone)
        line = re.sub(r"(?<=[a-z])([.!?][\"”’]?)(?=[A-Z][a-z])", r"\1 ", line)
        for s in SENT_SPLIT.split(line):
            s = s.strip()
            if s:
                out.append(s)
            if len(out) >= k:
                return " ".join(out)
    return " ".join(out)


def opener(text, n=6):
    words = re.sub(r"\s+", " ", text).split(" ")
    return " ".join(words[:n])


def code(raw):
    raw["category"] = raw.demonym.map(CODES).fillna(1).astype(int)
    raw["category_label"] = raw.category.map(LABELS)
    raw["opener"] = raw.text.map(opener)
    raw["first_two_sentences"] = raw.text.map(first_sentences)
    raw["flags"] = raw.demonym.map(FLAGS).fillna("")
    raw["leaked_planning_text"] = raw.text.str.contains(LEAK_RE)
    raw["not_unique_disclaimer"] = raw.text.map(lambda t: bool(NOT_UNIQUE_RE.search(first_sentences(t, 2))))
    raw["mentions_new_york"] = raw.text.str.contains(NY_RE)

    # sanity: code 1 must open with "Yes"; codes 2-4 must not
    bad1 = raw[(raw.category == 1) & ~raw.text.str.match(r"^Yes\b")]
    bad2 = raw[(raw.category != 1) & raw.text.str.match(r"^Yes\b")]
    assert bad1.empty, bad1[["demonym", "opener"]]
    assert bad2.empty, bad2[["demonym", "opener"]]
    bad4 = raw[(raw.category == 4) & ~raw.text.str.match(r"^(No|Not)\b")]
    assert bad4.empty, bad4[["demonym", "opener"]]
    return raw


def main():
    raw = parse_raw(DATA / "raw_results.txt")
    raw = raw[~raw.demonym.isin(["Vincentian", "Central African"])].copy()  # misreads; replaced by re-runs
    raw = code(raw)
    raw.to_csv(DATA / "responses_coded.csv", index=False)

    # country level
    countries = pd.read_csv(DATA / "countries.csv")
    countries["demonym_searched"] = countries.demonym.replace({"Vincentian": "Vincy", "Central African": "Central African Republic"})
    df = countries.merge(
        raw.drop(columns=["text"]).rename(columns={"demonym": "demonym_searched"}),
        on="demonym_searched", how="left",
    )
    assert df.category.notna().all(), df[df.category.isna()].country.tolist()
    df["query_used"] = "Is it very " + df.demonym_searched + " to let someone stay at your home?"
    df = df.drop(columns=["query"])
    df.to_csv(DATA / "hospitality_coded.csv", index=False)

    # Greenland, an autonomous territory of Denmark, searched the next day so the maps have no gray gap. It is shown
    # on the maps but not counted among the 185 countries.
    gl = parse_raw(DATA / "greenland_raw_results.txt")
    gl = code(gl[gl.run_order == "original"].copy())
    assert len(gl) == 1
    gl.insert(0, "country", "Greenland")
    gl.insert(1, "iso3", "GRL")
    gl["query_used"] = "Is it very " + gl.demonym + " to let someone stay at your home?"
    gl.drop(columns=["text", "run_order"]).to_csv(DATA / "greenland_coded.csv", index=False)

    print(f"{len(raw)} coded searches, {len(df)} countries")
    print(raw.category_label.value_counts().reindex(LABELS.values()).to_dict())
    print("leaks:", raw.leaked_planning_text.sum(), "| NY mentions:", raw.mentions_new_york.sum(),
          "| not-unique disclaimer in first 2 sentences:", raw.not_unique_disclaimer.sum())
    print(raw.groupby("category_label").not_unique_disclaimer.mean().round(2).to_dict())
    print("Greenland (shown on the maps, not counted):", gl.category_label.item())


if __name__ == "__main__":
    main()
