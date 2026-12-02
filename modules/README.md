# Modules

Helper functions shared by the notebooks, so each notebook holds only its own choices and checks. Notebooks import them with:

```python
import sys
sys.path.append("..")
from modules.acs import read_acs, select_columns
```

`__init__.py` (empty) makes this folder a Python package.

## `acs.py`: American Community Survey tables

Cleans CSVs downloaded from data.census.gov.

| Function | Does |
| --- | --- |
| `find_acs_file(raw_dir, table)` | Finds a table's data CSV inside its timestamped download folder |
| `read_acs(path)` | Reads the CSV as text, skipping the second header row of long labels, so GEOIDs keep their leading zero |
| `select_columns(raw, keep)` | Keeps and renames columns, turns Census placeholders (`-`, `*****`, `(X)`) into missing values, and builds the 11-digit `GEOID` |
| `add_percent(df, num, denom, name)` | Adds a percentage, missing where the denominator is zero |
| `add_cv(df, estimate, moe, name)` | Adds the coefficient of variation from a 90% margin of error |
| `quick_checks(df, pct_col, cv_col)` | Prints the standard checks: tract count, GEOID format, county, missing values, unreliable estimates |
| `export_for_qgis(df, cols, path)` | Writes the CSV and a matching `.csvt` with each column's type, so QGIS reads GEOID as text |

## `snap.py`: USDA SNAP retailer file

| Function | Does |
| --- | --- |
| `read_snap(path)` | Reads the zipped or extracted national file as text; normalizes column names to `lower_snake_case` |
| `find_column(df, *candidates)` | Returns the first matching column name, so small naming changes between releases don't break the notebook |
| `filter_county(df, state, county)` | Keeps one county's retailers |
| `currently_authorized(df)` | Keeps stores with no authorization end date |

## `gtfs.py`: transit schedules

Counts departures per stop from a GTFS feed.

| Function | Does |
| --- | --- |
| `load_feed(path)` | Reads the needed GTFS files from a folder or a zip |
| `feed_date_range(feed)` | First and last service dates in the feed |
| `active_service_ids(feed, day)` | Services running on a date, applying holiday additions and removals from `calendar_dates.txt` |
| `pick_service_date(feed)` | First ordinary Wednesday at least a week into the feed, skipping holidays |
| `stop_frequency(feed, day, agency, ...)` | Departures per stop in a time window, with headway, rail and Rapid flags, and a `frequent` flag |

How `stop_frequency` counts:

- Only departures where passengers can board, never a trip's final stop.
- Per direction, route by route: each route contributes its busier direction, then routes add together. GTFS direction numbers only have meaning within one route, so directions are never compared across routes.
- Routes from agencies listed in `exclude_agency_ids` are dropped (the airport's own shuttle inside the MTS feed).
- Rail comes from the GTFS route type; Rapid from route names or an explicit list of route numbers.

## `gis.py`: GeoPackage and spatial helpers

| Function | Does |
| --- | --- |
| `PROJECT_CRS` | `EPSG:2230`, NAD83 / California Zone 6 (US feet) |
| `list_layers(gpkg)` | Layers in a GeoPackage |
| `write_layer(gdf, gpkg, layer, overwrite=False)` | Writes one layer without touching the others; refuses to replace an existing layer unless `overwrite=True` |
| `points_from_csv(path, x, y)` | Point layer from a CSV with coordinate columns |
| `county_outline(gpkg)` | County polygon dissolved from `tracts` |
| `arcgis_distinct(url, fields)` | Distinct values from an ArcGIS feature service (e.g. every SANDAG land use code) |
| `fetch_arcgis(url, where)` | Downloads every matching feature from an ArcGIS service, 2,000 at a time |

## Testing note

The table modules (`acs`, `snap`, `gtfs`) were checked against small synthetic files built to cover edge cases (holiday removals, feeds without `calendar.txt`, times past midnight, shared two-way platforms, out-of-county stores) and against the real downloads.
