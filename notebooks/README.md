# Notebooks

Each notebook does one step, reads from `data/raw/` or `data/clean/`, and writes to `data/clean/` or the project GeoPackage, `data/gis/carfree_food_access.gpkg`. Shared code lives in [`../modules/`](../modules/README.md).

Run them in the order below, from this folder, top to bottom. Every notebook can be rerun safely: tables are rewritten, and GeoPackage layers are only replaced when its `OVERWRITE` setting is `True` (or, for `join_acs_to_tracts`, always rebuilt from the raw boundary file).

**Close QGIS before running a notebook that writes to the GeoPackage** (steps 5–9). QGIS locks open GeoPackages on Windows.

## Run order

### Clean the tables (pandas only)

| # | Notebook | Reads | Writes | What it decides |
| --- | --- | --- | --- | --- |
| 1 | `clean_b08201.ipynb` | ACS B08201 download | `clean/b08201_clean.csv` | Share of households with no vehicle, and its coefficient of variation from the margin of error |
| 2 | `clean_b17001.ipynb` | ACS B17001 download | `clean/b17001_clean.csv` | Poverty rate among people whose poverty status is determined |
| 3 | `clean_snap.ipynb` | USDA SNAP retailer file | `clean/snap_grocers_sd.csv`, `clean/snap_grocers_sd_with_medium.csv` | Which store types count as grocers; medium grocers as a sensitivity check; warehouse clubs and commissaries flagged in an `access` column |
| 4 | `frequent_stops.ipynb` | MTS and NCTD GTFS | `clean/transit_stops_am_peak.csv` | Service day; departures 7–9 a.m. per stop, counted per direction route by route; frequent = 8 or more; rail and Rapid flags; walking distance per stop |

### Build the GeoPackage (geopandas)

| # | Notebook | Reads | Writes layer(s) | What it decides |
| --- | --- | --- | --- | --- |
| 5 | `join_acs_to_tracts.ipynb` | Census tract boundaries; steps 1–2 | `tracts` | San Diego County tracts in EPSG:2230 with ACS fields stored |
| 6 | `prep_blocks.ipynb` | 2020 TIGER/Line blocks | `blocks` | County blocks with `POP20` and `HOUSING20`; checks the county total (3,298,634) |
| 7 | `load_points.ipynb` | steps 3–4; `tracts` | `grocers`, `grocers_with_medium`, `transit_stops` | All rows kept with their flags; filtering happens at analysis time |
| 8 | `prep_landuse.ipynb` | SANDAG Land Use 2025 (downloaded live) | `residential` | Which land use codes hold housing units (keeps mixed use and SROs; drops group quarters, hotels and "without units" parcels) |
| 9 | `prep_osm.ipynb` | Geofabrik OpenStreetMap extract; `tracts` | `county`, `walk_network`, `freeways` | Walking network excludes freeways, ramps and bus-only roads; lines crossing the county line are kept whole |

Steps 1–4 can run in any order. Step 5 must run before 7 and 9, which use the county outline made from `tracts`.

## Decisions recorded in the notebooks

The reasoning for each choice sits in a markdown cell beside the code that makes it:

- **Grocers** (`clean_snap`): supermarkets, super stores and large grocery stores match the USDA Food Access Research Atlas; medium grocers (often independent and neighborhood markets) form a sensitivity check; warehouse clubs need a membership and commissaries need base access, so both are flagged and left out of service areas.
- **Frequent transit** (`frequent_stops`): 8 departures in two hours is a 15-minute average headway. Each route contributes its busier direction, and routes add together, so a shared two-way platform with a train every 30 minutes each way is not counted as 15-minute service. Rail stations can be held to the same rule (main analysis) or counted regardless of frequency, matching California's "major transit stop" definition (sensitivity check). MTS Rapid routes are listed by number because most lack "Rapid" in their names.
- **Housing, not population** (`prep_blocks`, `prep_landuse`): the outcome counts households, so homes are weighted by housing units and placed on housing land only. Group quarters are left out of both.

## Conventions

- Paths are relative to this folder (`ROOT = Path("..")`), so notebooks run from any clone.
- `sys.path.append("..")` makes `modules/` importable.
- Cleaned CSVs are written with a matching `.csvt` file so QGIS reads `GEOID` as text and keeps its leading zero.
