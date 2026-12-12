# Is it very [X] to let someone stay at your home?

Code and data for a map of how Google's AI Overview answers "Is it very [demonym] to let someone stay at your home?" for 185 countries. I ran every search on December 11, 2026, along with a more concrete question for the same countries ("In {country}, would most families let a friend of a friend stay with them for a week?") and the original question for the 50 U.S. states.

The interactive map is at **https://michaelzoorob.github.io/hospitality-map/** (hover over a country to read Google's answer).

I wrote up the results in a Substack post, [Is Hosting Very Lebanese? Yes. Very Finnish? Not Really.](https://michaelzoorob.substack.com/p/is-hosting-very-lebanese-yes-very)

![World map of Google AI Overview answers](figures/map_world.png)

## Rebuilding the figures

The figures rebuild in under a minute from the coded data in `data/`.

```bash
pip install -r requirements.txt
python scripts/04_map.py              # world map, Europe close-up, and region bars
python scripts/15_sharper_map.py      # week-long question map
python scripts/12_states_map.py       # U.S. states tile map
python scripts/16_interactive_map.py  # interactive map (docs/index.html)
python scripts/17_world_giving.py     # World Giving Index figure
```

The static figures land in `figures/`. The country outlines are Natural Earth's 1:110m countries (public domain), included in `data/naturalearth_lowres/`. I ran everything with Python 3.14.

## The whole pipeline

The scripts run in numeric order. `01_countries.py` and `10_states_context.py` download World Bank and Wikipedia data, so rerunning them may shift population, income, and GDP figures a little. Everything else reads files in this repository.

| Script | What it does |
|---|---|
| `01_countries.py` | Country list, demonyms, and group memberships, with World Bank region, income group, population, and GDP per capita → `data/countries.csv`, `data/search_order.csv` |
| `02_code_responses.py` | Parses the captures and applies the coding → `data/responses_coded.csv`, `data/hospitality_coded.csv`, `data/greenland_coded.csv` |
| `03_stats.py` | Breakdowns by region, income, Commonwealth, OECD, EU, Arab League, and Muslim-majority status → `analysis/stats_tables.md`, `analysis/group_stats_*.csv` |
| `04_map.py` | World map, Europe close-up, and region bars → `figures/` |
| `05_web_data.py` | Retest and wording-pilot tables → `data/retest_coded.csv`, `data/pilot_coded.csv` |
| `06_post_numbers.py` | Every number quoted in the post except the World Giving Index figure → `analysis/post_numbers.csv` |
| `09_states_list.py` | States, census regions, 2024 winner, tile positions, and search order → `data/states.csv`, `data/state_search_order.csv` |
| `10_states_context.py` | 2023 median household income and 2020 population by state → `data/states_context.csv` |
| `11_states_code.py` | Coding and checks for the states → `data/states_coded.csv`, `analysis/states_stats.md`, `analysis/states_numbers.csv` |
| `12_states_map.py` | Tile-grid map of the states → `figures/map_states_tiles.png` / `.svg` |
| `13_sharper_queries.py` | Week-long question list and search order → `data/sharper_search_order.csv` |
| `14_sharper_code.py` | Coding of the week-long question and comparison with the original → `data/sharper_coded.csv`, `analysis/sharper_stats.md`, `analysis/sharper_numbers.csv`, `data/greenland_sharper_coded.csv` |
| `15_sharper_map.py` | World map for the week-long question → `figures/map_world_week.png` / `.svg` |
| `16_interactive_map.py` | Interactive map with both questions and every answer → `docs/index.html` |
| `17_world_giving.py` | Compares the shares of adults who helped a stranger, donated money, or volunteered in yes-side and no-side countries, and in flat-yes and flat-no countries, raw and controlling for log GDP per capita (Taiwan has no World Bank GDP figure, so the adjusted gaps leave it out). It also checks how much the flat comparison depends on any one flat-no country, and it parses CAF's report again if the PDF is in `data/caf_wgi2024/` → `data/world_giving_index_2024.csv`, `analysis/world_giving.csv`, `figures/giving_gaps.png` |

## Data (`data/`)

| File | What it is |
|---|---|
| `raw_results.txt` | The original question's AI Overview captures, one block per search (first ~650 characters, with citation chips stripped) |
| `countries.csv` | Countries, demonyms, World Bank region, income group, population, GDP per capita, and group memberships |
| `search_order.csv` | The seeded random order of the searches |
| `responses_coded.csv` | One row per search, with category, opening, first two sentences, and flags |
| `hospitality_coded.csv` | One row per country (185), the main file for the original question |
| `retest_results.txt`, `retest_coded.csv` | A second search for 20 countries the same evening |
| `pilot_results.txt`, `pilot_coded.csv` | Two alternative wordings tried on 12 countries |
| `sharper_search_order.csv`, `sharper_raw_results.txt`, `sharper_coded.csv` | The week-long question for all 185 countries (captures of about 260 to 350 characters) |
| `states.csv`, `state_search_order.csv`, `states_context.csv` | The 50 states, their search order, income, and population |
| `states_raw_results.txt`, `states_coded.csv` | The original question for the states |
| `states_checks_raw.txt`, `states_checks_coded.csv` | State searches repeated with demonyms ("Texan") and with the same wording |
| `world_giving_index_2024.csv` | Country table from the Charities Aid Foundation's [World Giving Index 2024](https://www.cafonline.org/docs/default-source/inside-giving/wgi/wgi_2024_report.pdf), with the share of adults in 142 countries who told the Gallup World Poll (interviews in 2023) that they had helped a stranger, donated money to charity, or volunteered in the past month. The report itself isn't included here. |
| `greenland_raw_results.txt`, `greenland_coded.csv`, `greenland_sharper_coded.csv` | Both questions for Greenland, searched on December 12, 2026 so the maps have no gray gap. Greenland is drawn on the maps but not counted among the 185 countries. |
| `naturalearth_lowres/` | Natural Earth 1:110m country outlines |

## Coding

I coded each answer by how it opens.

**Original question**

- **Yes** opens with the word "Yes."
- **Yes-ish** affirms a cultural fit without saying yes ("fits right into Chilean hospitality").
- **No-ish** denies that hosting is distinctive without saying no ("isn't uniquely 'Belgian'", "Not uniquely").
- **No** opens with "No," "Not really," "Not especially," or "Not automatically."

Judgment calls are listed in `CODES` and `FLAGS` in `scripts/02_code_responses.py`.

**Week-long question**

- **Yes** opens with a literal yes ("Yes, most families...", "Culturally, yes").
- **Yes-ish** opens with neither a yes nor a no and leans yes or leaves it open ("It depends heavily on how close the mutual friend is").
- **No-ish** opens with "Probably not most families."
- **No** opens with a literal no ("No, most families in Austria probably wouldn't", "Generally, no").

Judgment calls are in `CODES` and `FLAGS` in `scripts/14_sharper_code.py`.

**U.S. states**

The states use the state's name as the adjective ("Is it very Texas to let someone stay at your home?"), because about a dozen state demonyms are nouns only (New Yorker, Vermonter, Michigander). Washington was searched as "Washington State." The states get one extra category, **Law only**, for answers that only say whether hosting a guest is legal or allowed ("Yes, hosting a guest is generally allowed in Tennessee"). It sits at the gray midpoint of the states map. Judgment calls are in `CODES` and `FLAGS` in `scripts/11_states_code.py`.

## How I ran the searches

I ran one search per country (and per state), in random order, typing each question into Google in a signed-in Chrome browser in New York on December 11, 2026, and saved the opening of each AI Overview as text. The countries are every UN member except the 11 with fewer than about 100,000 people, plus Taiwan, Palestine, and Kosovo. Greenland, a territory of Denmark, was searched with both questions on December 12 so the maps have no gray gap, and it's drawn on the maps but not counted.

A few searches needed different wording. In the original question, "Congolese" was searched once and counts for both Congos. Saint Vincent and the Grenadines was searched as "Vincy" because "Vincentian" came back about the St. Vincent de Paul charity, and the Central African Republic was searched by name because "Central African" came back about the whole region. The week-long question uses country names, and because "In Georgia" came back about the U.S. state, I searched "In the country of Georgia" instead (the first capture stays in `data/sharper_raw_results.txt` with status `misread`).

Some answers include advice about hosting in New York, presumably because the searches came from there, and a few include a stray line of Google's own search planning ("Let's do a quick search..."). `mentions_new_york` flags every answer that mentions New York or Queens (including the ones that just name it as a diaspora hub), `leaked_planning_text` flags the planning lines, and `capture_note` describes other capture issues.
