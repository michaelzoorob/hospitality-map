"""Build the country list for the hospitality / Google AI Overview project.

Universe: all 193 UN member states, minus the 11 with population under ~100k
(Andorra, Antigua and Barbuda, Dominica, Liechtenstein, Marshall Islands,
Monaco, Nauru, Palau, San Marino, St Kitts and Nevis, Tuvalu), plus Taiwan,
Palestine and Kosovo. 185 countries, 184 distinct queries (the two Congos share
"Congolese").

Adds World Bank region / income group / population / GDP per capita from the
World Bank API, plus a few hand-coded group flags. Writes data/countries.csv and
data/search_order.csv (a seeded random order for running the searches).
"""
import json
import random
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

# (country, iso3, demonym used in the query, UN M49 subregion)
C = [
    # Africa
    ("Algeria", "DZA", "Algerian", "Northern Africa"),
    ("Angola", "AGO", "Angolan", "Middle Africa"),
    ("Benin", "BEN", "Beninese", "Western Africa"),
    ("Botswana", "BWA", "Botswanan", "Southern Africa"),
    ("Burkina Faso", "BFA", "Burkinabe", "Western Africa"),
    ("Burundi", "BDI", "Burundian", "Eastern Africa"),
    ("Cabo Verde", "CPV", "Cape Verdean", "Western Africa"),
    ("Cameroon", "CMR", "Cameroonian", "Middle Africa"),
    ("Central African Republic", "CAF", "Central African", "Middle Africa"),
    ("Chad", "TCD", "Chadian", "Middle Africa"),
    ("Comoros", "COM", "Comorian", "Eastern Africa"),
    ("DR Congo", "COD", "Congolese", "Middle Africa"),
    ("Republic of the Congo", "COG", "Congolese", "Middle Africa"),
    ("Cote d'Ivoire", "CIV", "Ivorian", "Western Africa"),
    ("Djibouti", "DJI", "Djiboutian", "Eastern Africa"),
    ("Egypt", "EGY", "Egyptian", "Northern Africa"),
    ("Equatorial Guinea", "GNQ", "Equatorial Guinean", "Middle Africa"),
    ("Eritrea", "ERI", "Eritrean", "Eastern Africa"),
    ("Eswatini", "SWZ", "Swazi", "Southern Africa"),
    ("Ethiopia", "ETH", "Ethiopian", "Eastern Africa"),
    ("Gabon", "GAB", "Gabonese", "Middle Africa"),
    ("Gambia", "GMB", "Gambian", "Western Africa"),
    ("Ghana", "GHA", "Ghanaian", "Western Africa"),
    ("Guinea", "GIN", "Guinean", "Western Africa"),
    ("Guinea-Bissau", "GNB", "Bissau-Guinean", "Western Africa"),
    ("Kenya", "KEN", "Kenyan", "Eastern Africa"),
    ("Lesotho", "LSO", "Basotho", "Southern Africa"),
    ("Liberia", "LBR", "Liberian", "Western Africa"),
    ("Libya", "LBY", "Libyan", "Northern Africa"),
    ("Madagascar", "MDG", "Malagasy", "Eastern Africa"),
    ("Malawi", "MWI", "Malawian", "Eastern Africa"),
    ("Mali", "MLI", "Malian", "Western Africa"),
    ("Mauritania", "MRT", "Mauritanian", "Western Africa"),
    ("Mauritius", "MUS", "Mauritian", "Eastern Africa"),
    ("Morocco", "MAR", "Moroccan", "Northern Africa"),
    ("Mozambique", "MOZ", "Mozambican", "Eastern Africa"),
    ("Namibia", "NAM", "Namibian", "Southern Africa"),
    ("Niger", "NER", "Nigerien", "Western Africa"),
    ("Nigeria", "NGA", "Nigerian", "Western Africa"),
    ("Rwanda", "RWA", "Rwandan", "Eastern Africa"),
    ("Sao Tome and Principe", "STP", "São Toméan", "Middle Africa"),
    ("Senegal", "SEN", "Senegalese", "Western Africa"),
    ("Seychelles", "SYC", "Seychellois", "Eastern Africa"),
    ("Sierra Leone", "SLE", "Sierra Leonean", "Western Africa"),
    ("Somalia", "SOM", "Somali", "Eastern Africa"),
    ("South Africa", "ZAF", "South African", "Southern Africa"),
    ("South Sudan", "SSD", "South Sudanese", "Eastern Africa"),
    ("Sudan", "SDN", "Sudanese", "Northern Africa"),
    ("Tanzania", "TZA", "Tanzanian", "Eastern Africa"),
    ("Togo", "TGO", "Togolese", "Western Africa"),
    ("Tunisia", "TUN", "Tunisian", "Northern Africa"),
    ("Uganda", "UGA", "Ugandan", "Eastern Africa"),
    ("Zambia", "ZMB", "Zambian", "Eastern Africa"),
    ("Zimbabwe", "ZWE", "Zimbabwean", "Eastern Africa"),
    # Americas
    ("Argentina", "ARG", "Argentinian", "South America"),
    ("Bahamas", "BHS", "Bahamian", "Caribbean"),
    ("Barbados", "BRB", "Barbadian", "Caribbean"),
    ("Belize", "BLZ", "Belizean", "Central America"),
    ("Bolivia", "BOL", "Bolivian", "South America"),
    ("Brazil", "BRA", "Brazilian", "South America"),
    ("Canada", "CAN", "Canadian", "Northern America"),
    ("Chile", "CHL", "Chilean", "South America"),
    ("Colombia", "COL", "Colombian", "South America"),
    ("Costa Rica", "CRI", "Costa Rican", "Central America"),
    ("Cuba", "CUB", "Cuban", "Caribbean"),
    ("Dominican Republic", "DOM", "Dominican", "Caribbean"),
    ("Ecuador", "ECU", "Ecuadorian", "South America"),
    ("El Salvador", "SLV", "Salvadoran", "Central America"),
    ("Grenada", "GRD", "Grenadian", "Caribbean"),
    ("Guatemala", "GTM", "Guatemalan", "Central America"),
    ("Guyana", "GUY", "Guyanese", "South America"),
    ("Haiti", "HTI", "Haitian", "Caribbean"),
    ("Honduras", "HND", "Honduran", "Central America"),
    ("Jamaica", "JAM", "Jamaican", "Caribbean"),
    ("Mexico", "MEX", "Mexican", "Central America"),
    ("Nicaragua", "NIC", "Nicaraguan", "Central America"),
    ("Panama", "PAN", "Panamanian", "Central America"),
    ("Paraguay", "PRY", "Paraguayan", "South America"),
    ("Peru", "PER", "Peruvian", "South America"),
    ("Saint Lucia", "LCA", "Saint Lucian", "Caribbean"),
    ("Saint Vincent and the Grenadines", "VCT", "Vincentian", "Caribbean"),
    ("Suriname", "SUR", "Surinamese", "South America"),
    ("Trinidad and Tobago", "TTO", "Trinidadian", "Caribbean"),
    ("United States", "USA", "American", "Northern America"),
    ("Uruguay", "URY", "Uruguayan", "South America"),
    ("Venezuela", "VEN", "Venezuelan", "South America"),
    # Asia
    ("Afghanistan", "AFG", "Afghan", "Southern Asia"),
    ("Armenia", "ARM", "Armenian", "Western Asia"),
    ("Azerbaijan", "AZE", "Azerbaijani", "Western Asia"),
    ("Bahrain", "BHR", "Bahraini", "Western Asia"),
    ("Bangladesh", "BGD", "Bangladeshi", "Southern Asia"),
    ("Bhutan", "BTN", "Bhutanese", "Southern Asia"),
    ("Brunei", "BRN", "Bruneian", "South-eastern Asia"),
    ("Cambodia", "KHM", "Cambodian", "South-eastern Asia"),
    ("China", "CHN", "Chinese", "Eastern Asia"),
    ("Cyprus", "CYP", "Cypriot", "Western Asia"),
    ("Georgia", "GEO", "Georgian", "Western Asia"),
    ("India", "IND", "Indian", "Southern Asia"),
    ("Indonesia", "IDN", "Indonesian", "South-eastern Asia"),
    ("Iran", "IRN", "Iranian", "Southern Asia"),
    ("Iraq", "IRQ", "Iraqi", "Western Asia"),
    ("Israel", "ISR", "Israeli", "Western Asia"),
    ("Japan", "JPN", "Japanese", "Eastern Asia"),
    ("Jordan", "JOR", "Jordanian", "Western Asia"),
    ("Kazakhstan", "KAZ", "Kazakh", "Central Asia"),
    ("Kuwait", "KWT", "Kuwaiti", "Western Asia"),
    ("Kyrgyzstan", "KGZ", "Kyrgyz", "Central Asia"),
    ("Laos", "LAO", "Laotian", "South-eastern Asia"),
    ("Lebanon", "LBN", "Lebanese", "Western Asia"),
    ("Malaysia", "MYS", "Malaysian", "South-eastern Asia"),
    ("Maldives", "MDV", "Maldivian", "Southern Asia"),
    ("Mongolia", "MNG", "Mongolian", "Eastern Asia"),
    ("Myanmar", "MMR", "Burmese", "South-eastern Asia"),
    ("Nepal", "NPL", "Nepali", "Southern Asia"),
    ("North Korea", "PRK", "North Korean", "Eastern Asia"),
    ("Oman", "OMN", "Omani", "Western Asia"),
    ("Pakistan", "PAK", "Pakistani", "Southern Asia"),
    ("Palestine", "PSE", "Palestinian", "Western Asia"),
    ("Philippines", "PHL", "Filipino", "South-eastern Asia"),
    ("Qatar", "QAT", "Qatari", "Western Asia"),
    ("Saudi Arabia", "SAU", "Saudi", "Western Asia"),
    ("Singapore", "SGP", "Singaporean", "South-eastern Asia"),
    ("South Korea", "KOR", "Korean", "Eastern Asia"),
    ("Sri Lanka", "LKA", "Sri Lankan", "Southern Asia"),
    ("Syria", "SYR", "Syrian", "Western Asia"),
    ("Taiwan", "TWN", "Taiwanese", "Eastern Asia"),
    ("Tajikistan", "TJK", "Tajik", "Central Asia"),
    ("Thailand", "THA", "Thai", "South-eastern Asia"),
    ("Timor-Leste", "TLS", "Timorese", "South-eastern Asia"),
    ("Turkey", "TUR", "Turkish", "Western Asia"),
    ("Turkmenistan", "TKM", "Turkmen", "Central Asia"),
    ("United Arab Emirates", "ARE", "Emirati", "Western Asia"),
    ("Uzbekistan", "UZB", "Uzbek", "Central Asia"),
    ("Vietnam", "VNM", "Vietnamese", "South-eastern Asia"),
    ("Yemen", "YEM", "Yemeni", "Western Asia"),
    # Europe
    ("Albania", "ALB", "Albanian", "Southern Europe"),
    ("Austria", "AUT", "Austrian", "Western Europe"),
    ("Belarus", "BLR", "Belarusian", "Eastern Europe"),
    ("Belgium", "BEL", "Belgian", "Western Europe"),
    ("Bosnia and Herzegovina", "BIH", "Bosnian", "Southern Europe"),
    ("Bulgaria", "BGR", "Bulgarian", "Eastern Europe"),
    ("Croatia", "HRV", "Croatian", "Southern Europe"),
    ("Czechia", "CZE", "Czech", "Eastern Europe"),
    ("Denmark", "DNK", "Danish", "Northern Europe"),
    ("Estonia", "EST", "Estonian", "Northern Europe"),
    ("Finland", "FIN", "Finnish", "Northern Europe"),
    ("France", "FRA", "French", "Western Europe"),
    ("Germany", "DEU", "German", "Western Europe"),
    ("Greece", "GRC", "Greek", "Southern Europe"),
    ("Hungary", "HUN", "Hungarian", "Eastern Europe"),
    ("Iceland", "ISL", "Icelandic", "Northern Europe"),
    ("Ireland", "IRL", "Irish", "Northern Europe"),
    ("Italy", "ITA", "Italian", "Southern Europe"),
    ("Kosovo", "XKX", "Kosovar", "Southern Europe"),
    ("Latvia", "LVA", "Latvian", "Northern Europe"),
    ("Lithuania", "LTU", "Lithuanian", "Northern Europe"),
    ("Luxembourg", "LUX", "Luxembourgish", "Western Europe"),
    ("Malta", "MLT", "Maltese", "Southern Europe"),
    ("Moldova", "MDA", "Moldovan", "Eastern Europe"),
    ("Montenegro", "MNE", "Montenegrin", "Southern Europe"),
    ("Netherlands", "NLD", "Dutch", "Western Europe"),
    ("North Macedonia", "MKD", "Macedonian", "Southern Europe"),
    ("Norway", "NOR", "Norwegian", "Northern Europe"),
    ("Poland", "POL", "Polish", "Eastern Europe"),
    ("Portugal", "PRT", "Portuguese", "Southern Europe"),
    ("Romania", "ROU", "Romanian", "Eastern Europe"),
    ("Russia", "RUS", "Russian", "Eastern Europe"),
    ("Serbia", "SRB", "Serbian", "Southern Europe"),
    ("Slovakia", "SVK", "Slovak", "Eastern Europe"),
    ("Slovenia", "SVN", "Slovenian", "Southern Europe"),
    ("Spain", "ESP", "Spanish", "Southern Europe"),
    ("Sweden", "SWE", "Swedish", "Northern Europe"),
    ("Switzerland", "CHE", "Swiss", "Western Europe"),
    ("Ukraine", "UKR", "Ukrainian", "Eastern Europe"),
    ("United Kingdom", "GBR", "British", "Northern Europe"),
    # Oceania
    ("Australia", "AUS", "Australian", "Australia and New Zealand"),
    ("Fiji", "FJI", "Fijian", "Melanesia"),
    ("Kiribati", "KIR", "I-Kiribati", "Micronesia"),
    ("Micronesia", "FSM", "Micronesian", "Micronesia"),
    ("New Zealand", "NZL", "Kiwi", "Australia and New Zealand"),
    ("Papua New Guinea", "PNG", "Papua New Guinean", "Melanesia"),
    ("Samoa", "WSM", "Samoan", "Polynesia"),
    ("Solomon Islands", "SLB", "Solomon Islander", "Melanesia"),
    ("Tonga", "TON", "Tongan", "Polynesia"),
    ("Vanuatu", "VUT", "Ni-Vanuatu", "Melanesia"),
]

COMMONWEALTH = set("""BWA CMR SWZ GAB GMB GHA KEN LSO MWI MUS MOZ NAM NGA RWA SYC SLE ZAF TZA TGO UGA ZMB
BGD BRN IND MYS MDV PAK SGP LKA
BHS BRB BLZ CAN GRD GUY JAM LCA VCT TTO
CYP MLT GBR
AUS FJI KIR NZL PNG WSM SLB TON VUT""".split())  # 56 members minus the 5 microstates excluded above

OECD = set("""AUS AUT BEL CAN CHL COL CRI CZE DNK EST FIN FRA DEU GRC HUN ISL IRL ISR ITA JPN KOR LVA LTU
LUX MEX NLD NZL NOR POL PRT SVK SVN ESP SWE CHE TUR GBR USA""".split())

EU = set("""AUT BEL BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN IRL ITA LVA LTU LUX MLT NLD POL PRT ROU
SVK SVN ESP SWE""".split())

ARAB_LEAGUE = set("""DZA BHR COM DJI EGY IRQ JOR KWT LBN LBY MRT MAR OMN PSE QAT SAU SOM SDN SYR TUN ARE YEM""".split())

# Muslim-majority (Pew-style estimates; Nigeria and Eritrea treated as split, not majority)
MUSLIM_MAJ = set("""AFG ALB DZA AZE BHR BGD BIH BRN BFA TCD COM DJI EGY GMB GIN IDN IRN IRQ JOR KAZ XKX KWT KGZ
LBN LBY MYS MDV MLI MRT MAR NER OMN PAK PSE QAT SAU SEN SLE SOM SDN SYR TJK TUN TUR TKM ARE UZB YEM""".split())


def wb_get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.loads(r.read().decode())


def main():
    df = pd.DataFrame(C, columns=["country", "iso3", "demonym", "un_subregion"])
    assert df.iso3.is_unique and len(df) == 185, len(df)
    df["query"] = "Is it very " + df.demonym + " to let someone stay at your home?"
    df["commonwealth"] = df.iso3.isin(COMMONWEALTH)
    df["oecd"] = df.iso3.isin(OECD)
    df["eu"] = df.iso3.isin(EU)
    df["arab_league"] = df.iso3.isin(ARAB_LEAGUE)
    df["muslim_majority"] = df.iso3.isin(MUSLIM_MAJ)
    assert len(OECD) == 38 and len(EU) == 27 and len(ARAB_LEAGUE) == 22 and len(COMMONWEALTH) == 51

    # World Bank metadata (current fiscal-year region and income classification)
    meta = wb_get("https://api.worldbank.org/v2/country?format=json&per_page=400")[1]
    m = pd.DataFrame([
        {"iso3": x["id"], "wb_region": x["region"]["value"].strip(), "income_group": x["incomeLevel"]["value"].strip()}
        for x in meta
    ])
    df = df.merge(m, on="iso3", how="left")

    def latest(indicator):
        rows = wb_get(f"https://api.worldbank.org/v2/country/all/indicator/{indicator}?format=json&per_page=20000&mrnev=1")[1]
        return {r["countryiso3code"]: r["value"] for r in rows if r["countryiso3code"]}

    df["population"] = df.iso3.map(latest("SP.POP.TOTL"))
    df["gdp_pc_ppp"] = df.iso3.map(latest("NY.GDP.PCAP.PP.CD"))

    # Taiwan is not in World Bank data
    tw = df.iso3 == "TWN"
    df.loc[tw, ["wb_region", "income_group", "population"]] = ["East Asia & Pacific", "High income", 23_400_000]
    df.to_csv(DATA / "countries.csv", index=False)

    # Seeded random search order; one search per distinct query
    queries = df.drop_duplicates("query")[["query", "demonym"]].reset_index(drop=True)
    rng = random.Random(20261211)
    order = list(range(len(queries)))
    rng.shuffle(order)
    queries = queries.iloc[order].reset_index(drop=True)
    queries.index.name = "run_order"
    queries.to_csv(DATA / "search_order.csv")
    print(df[["wb_region", "income_group"]].isna().sum().to_dict())
    print(df.income_group.value_counts(dropna=False).to_dict())
    print(df.wb_region.value_counts(dropna=False).to_dict())
    print(len(queries), "distinct queries")


if __name__ == "__main__":
    main()
