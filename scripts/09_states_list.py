"""U.S. state version of the question: state list, search order, regions, 2024 winner, tile positions.

Wording: "Is it very {State} to let someone stay at your home?" with the state's name as the adjective
("Is it very Texas ..."), the way Americans say "that's so Texas". Demonyms are not used for the main run
because about a dozen are nouns only (New Yorker, Vermonter, Michigander), which makes the question
ungrammatical, and they include eight of the nine Northeastern states, so mixing forms would confound
region with wording. Washington is searched as "Washington State" so it is not read as D.C. Demonyms are kept in
the file for a wording check on a subset of states. D.C. and the territories are excluded.
"""
import random
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

# postal, name, census region, census division, 2024 presidential winner, demonym, demonym works as adjective,
# tile-grid row, tile-grid column (NPR-style square grid)
STATES = [
    ("AL", "Alabama", "South", "East South Central", "R", "Alabamian", True, 6, 6),
    ("AK", "Alaska", "West", "Pacific", "R", "Alaskan", True, 0, 0),
    ("AZ", "Arizona", "West", "Mountain", "R", "Arizonan", True, 5, 1),
    ("AR", "Arkansas", "South", "West South Central", "R", "Arkansan", True, 5, 4),
    ("CA", "California", "West", "Pacific", "D", "Californian", True, 4, 0),
    ("CO", "Colorado", "West", "Mountain", "D", "Coloradan", True, 4, 2),
    ("CT", "Connecticut", "Northeast", "New England", "D", "Connecticuter", False, 3, 9),
    ("DE", "Delaware", "South", "South Atlantic", "D", "Delawarean", True, 4, 9),
    ("FL", "Florida", "South", "South Atlantic", "R", "Floridian", True, 7, 8),
    ("GA", "Georgia", "South", "South Atlantic", "R", "Georgian", True, 6, 7),
    ("HI", "Hawaii", "West", "Pacific", "D", "Hawaiian", True, 7, 0),
    ("ID", "Idaho", "West", "Mountain", "R", "Idahoan", True, 2, 1),
    ("IL", "Illinois", "Midwest", "East North Central", "D", "Illinoisan", True, 2, 5),
    ("IN", "Indiana", "Midwest", "East North Central", "R", "Hoosier", True, 3, 5),
    ("IA", "Iowa", "Midwest", "West North Central", "R", "Iowan", True, 3, 4),
    ("KS", "Kansas", "Midwest", "West North Central", "R", "Kansan", True, 5, 3),
    ("KY", "Kentucky", "South", "East South Central", "R", "Kentuckian", True, 4, 5),
    ("LA", "Louisiana", "South", "West South Central", "R", "Louisianan", True, 6, 4),
    ("ME", "Maine", "Northeast", "New England", "D", "Mainer", False, 0, 10),
    ("MD", "Maryland", "South", "South Atlantic", "D", "Marylander", False, 4, 8),
    ("MA", "Massachusetts", "Northeast", "New England", "D", "Bay Stater", False, 2, 9),
    ("MI", "Michigan", "Midwest", "East North Central", "R", "Michigander", False, 2, 6),
    ("MN", "Minnesota", "Midwest", "West North Central", "D", "Minnesotan", True, 2, 4),
    ("MS", "Mississippi", "South", "East South Central", "R", "Mississippian", True, 6, 5),
    ("MO", "Missouri", "Midwest", "West North Central", "R", "Missourian", True, 4, 4),
    ("MT", "Montana", "West", "Mountain", "R", "Montanan", True, 2, 2),
    ("NE", "Nebraska", "Midwest", "West North Central", "R", "Nebraskan", True, 4, 3),
    ("NV", "Nevada", "West", "Mountain", "R", "Nevadan", True, 3, 1),
    ("NH", "New Hampshire", "Northeast", "New England", "D", "New Hampshirite", False, 1, 10),
    ("NJ", "New Jersey", "Northeast", "Middle Atlantic", "D", "New Jerseyan", False, 3, 8),
    ("NM", "New Mexico", "West", "Mountain", "D", "New Mexican", True, 5, 2),
    ("NY", "New York", "Northeast", "Middle Atlantic", "D", "New Yorker", False, 2, 8),
    ("NC", "North Carolina", "South", "South Atlantic", "R", "North Carolinian", True, 5, 6),
    ("ND", "North Dakota", "Midwest", "West North Central", "R", "North Dakotan", True, 2, 3),
    ("OH", "Ohio", "Midwest", "East North Central", "R", "Ohioan", True, 3, 6),
    ("OK", "Oklahoma", "South", "West South Central", "R", "Oklahoman", True, 6, 3),
    ("OR", "Oregon", "West", "Pacific", "D", "Oregonian", True, 3, 0),
    ("PA", "Pennsylvania", "Northeast", "Middle Atlantic", "R", "Pennsylvanian", True, 3, 7),
    ("RI", "Rhode Island", "Northeast", "New England", "D", "Rhode Islander", False, 3, 10),
    ("SC", "South Carolina", "South", "South Atlantic", "R", "South Carolinian", True, 5, 7),
    ("SD", "South Dakota", "Midwest", "West North Central", "R", "South Dakotan", True, 3, 3),
    ("TN", "Tennessee", "South", "East South Central", "R", "Tennessean", True, 5, 5),
    ("TX", "Texas", "South", "West South Central", "R", "Texan", True, 7, 3),
    ("UT", "Utah", "West", "Mountain", "R", "Utahn", False, 4, 1),
    ("VT", "Vermont", "Northeast", "New England", "D", "Vermonter", False, 1, 9),
    ("VA", "Virginia", "South", "South Atlantic", "D", "Virginian", True, 4, 7),
    ("WA", "Washington", "West", "Pacific", "D", "Washingtonian", True, 2, 0),
    ("WV", "West Virginia", "South", "South Atlantic", "R", "West Virginian", True, 4, 6),
    ("WI", "Wisconsin", "Midwest", "East North Central", "R", "Wisconsinite", False, 1, 5),
    ("WY", "Wyoming", "West", "Mountain", "R", "Wyomingite", False, 3, 2),
]
TERM = {"Washington": "Washington State"}  # everything else uses the plain state name


def main():
    cols = ["postal", "state", "census_region", "census_division", "winner_2024", "demonym",
            "demonym_is_adjective", "tile_row", "tile_col"]
    st = pd.DataFrame(STATES, columns=cols)
    assert len(st) == 50 and st.postal.is_unique
    assert not st.duplicated(["tile_row", "tile_col"]).any(), "two states share a tile"
    st["query_term"] = st.state.map(lambda s: TERM.get(s, s))
    st["query"] = "Is it very " + st.query_term + " to let someone stay at your home?"
    st.to_csv(DATA / "states.csv", index=False)

    order = st[["state", "query"]].sample(frac=1, random_state=random.Random(20261211).randint(0, 2**31))
    order.insert(0, "run_order", range(len(order)))
    order.to_csv(DATA / "state_search_order.csv", index=False)
    print(f"wrote states.csv ({len(st)} states) and state_search_order.csv")
    print(order.to_string(index=False))


if __name__ == "__main__":
    main()
