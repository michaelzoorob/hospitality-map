"""State context for the light stats: 2023 median household income (Census ACS 1-year) and 2020 census population.

The Census API now requires a key, so both come from the tables on Wikipedia's "List of U.S. states and
territories by income" page, which reproduce the Census figures (its U.S. 2023 median, $77,719, matches the
ACS 1-year release). Writes data/states_context.csv.
"""
import io
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
URL = "https://en.wikipedia.org/api/rest_v1/page/html/List_of_U.S._states_and_territories_by_income"


def number(s):
    return pd.to_numeric(s.astype(str).str.replace(r"\[.*?\]", "", regex=True).str.replace(r"[^0-9.]", "", regex=True),
                         errors="coerce")


def clean_name(s):
    return s.astype(str).str.replace(r"\[.*?\]", "", regex=True).str.strip()


def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "hospitality-research-script/1.0"})
    html = urllib.request.urlopen(req, timeout=30).read().decode()
    tabs = pd.read_html(io.StringIO(html))
    cols = lambda t: [str(c) for c in t.columns]  # noqa: E731
    inc = next(t for t in tabs if "States and D.C." in cols(t) and "2023" in cols(t))
    pop = next(t for t in tabs if any("Population (April 1, 2020)" in c for c in cols(t)))
    inc = pd.DataFrame({"state": clean_name(inc["States and D.C."]), "median_hh_income_2023": number(inc["2023"])})
    pcol = next(c for c in pop.columns if "Population (April 1, 2020)" in str(c))
    pop = pd.DataFrame({"state": clean_name(pop["State or territory"]), "population_2020": number(pop[pcol])})

    st = pd.read_csv(DATA / "states.csv")[["state"]]
    out = st.merge(inc, on="state", how="left").merge(pop, on="state", how="left")
    missing = out[out.isna().any(axis=1)].state.tolist()
    assert not missing, f"no context for {missing}"
    assert out.median_hh_income_2023.between(40_000, 130_000).all()
    assert abs(out.population_2020.sum() - 331_449_281 + 689_545) < 50_000, out.population_2020.sum()  # 50 states, no D.C.
    out["source"] = "Census ACS 2023 1-year median household income; 2020 census population; via Wikipedia tables"
    out.to_csv(DATA / "states_context.csv", index=False)
    print(f"wrote states_context.csv: {len(out)} states, income ${out.median_hh_income_2023.min():,.0f}"
          f"–${out.median_hh_income_2023.max():,.0f}, population {out.population_2020.sum():,.0f}")


if __name__ == "__main__":
    main()
