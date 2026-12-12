"""Full run of the sharper wording (wording B of the pilot) for every country:
"In {country}, would most families let a friend of a friend stay with them for a week?"

Uses country names, so the two Congos get separate searches (185 in all). Names take "the" where English
does ("In the Netherlands") and a few common English forms (Ivory Coast, Cape Verde, East Timor).
Writes data/sharper_search_order.csv in a seeded random order.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
NAME = {
    "Bahamas": "the Bahamas", "Gambia": "the Gambia", "Central African Republic": "the Central African Republic",
    "DR Congo": "the Democratic Republic of the Congo", "Republic of the Congo": "the Republic of the Congo",
    "Cote d'Ivoire": "Ivory Coast", "Cabo Verde": "Cape Verde", "Comoros": "the Comoros", "Seychelles": "the Seychelles",
    "Dominican Republic": "the Dominican Republic", "United States": "the United States", "Maldives": "the Maldives",
    "Philippines": "the Philippines", "United Arab Emirates": "the United Arab Emirates", "Timor-Leste": "East Timor",
    "Netherlands": "the Netherlands", "United Kingdom": "the United Kingdom", "Solomon Islands": "the Solomon Islands",
}
TEMPLATE = "In {}, would most families let a friend of a friend stay with them for a week?"


def main():
    c = pd.read_csv(DATA / "countries.csv")[["country", "iso3"]]
    assert len(c) == 185 and c.iso3.is_unique
    c["query_name"] = c.country.map(lambda n: NAME.get(n, n))
    c["query"] = c.query_name.map(TEMPLATE.format)
    assert c["query"].is_unique and not c["query"].str.contains("'").any()
    order = c.sample(frac=1, random_state=20261212).reset_index(drop=True)
    order.insert(0, "run_order", range(len(order)))
    order.to_csv(DATA / "sharper_search_order.csv", index=False)
    print(f"wrote sharper_search_order.csv ({len(order)} queries)")


if __name__ == "__main__":
    main()
