# Data

```
data/
├── raw/     original downloads, unchanged     (not in the repo)
├── clean/   cleaned tables from the notebooks (in the repo)
└── gis/     carfree_food_access.gpkg          (not in the repo)
```

Raw files are never edited: every change happens in a notebook that writes to `clean/` or `gis/`. Raw files and the GeoPackage are excluded by `.gitignore`; download the raw files as below and rerun the notebooks to rebuild everything.

## Sources

| Dataset | Provider | Vintage | Downloaded | Used for |
| --- | --- | --- | --- | --- |
| Household Size by Vehicles Available (B08201) | U.S. Census Bureau, ACS 5-year estimates | 2020–2024 | Nov 21, 2026 | Outcome; Figure 1 |
| Poverty Status by Sex by Age (B17001) | U.S. Census Bureau, ACS 5-year estimates | 2020–2024 | Nov 22, 2026 | Figure 2; cluster profile |
| Census tract boundaries, 1:500,000 | U.S. Census Bureau, Cartographic Boundary Files | 2025 (2020 tract definitions) | Nov 21, 2026 | All tract layers and maps |
| 2020 Census blocks with population and housing units | U.S. Census Bureau, TIGER/Line | 2020 | Nov 30, 2026 | Placing housing units |
| Existing land use | SANDAG, Land Use 2025 | 2025 | Dec 1, 2026 | Placing housing units |
| SNAP-authorized retailers | USDA Food and Nutrition Service, Historical SNAP Retailer Locator data | Current as of Dec 31, 2025 | Nov 26, 2026 | Grocers |
| Transit schedules (GTFS) | MTS; NCTD | MTS feed generated Nov 10, 2026 (service Sep 6, 2026–Jan 30, 2027); NCTD version 20260926 (service Sep 26, 2026–Jan 31, 2027) | Dec 1, 2026 | Frequent stops |
| Streets, sidewalks, paths, freeways | OpenStreetMap contributors, via Geofabrik Southern California extract (`socal-261130-free.gpkg.zip`); Open Database License 1.0 | OSM data as of 2026-11-30T21:26:17Z | Dec 1, 2026 | Walking network; freeways |

Service days analyzed: Wednesday Sep 16, 2026 (MTS) and Wednesday Oct 7, 2026 (NCTD), the first ordinary Wednesday in each feed. A December Wednesday gives identical results.

## Downloading the raw data

Place each download as shown; the notebooks look for these paths.

| Folder in `data/raw/` | How to get it |
| --- | --- |
| `ACSDT5Y2024.B08201_<timestamp>/` | [data.census.gov](https://data.census.gov): search **B08201**; Geography → Census Tract → California → San Diego County → All Census Tracts within San Diego County; download only the **2024** ACS 5-Year Detailed Tables vintage; unzip as is |
| `ACSDT5Y2024.B17001_<timestamp>/` | Same steps with **B17001** |
| `cb_2025_06_tract_500k/` | [Census cartographic boundary files](https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html): Census Tracts → 1:500,000 (state) shapefile → California; unzip the whole archive |
| `tl_2020_06_tabblock20/` | [`tl_2020_06_tabblock20.zip`](https://www2.census.gov/geo/tiger/TIGER2020/TABBLOCK20/) (large); unzip the whole archive |
| `snap/` | [USDA FNS retailer data](https://www.fns.usda.gov/snap/retailer-locator/data): Historical SNAP Retailer Locator data; the zip or the extracted CSV |
| `gtfs/mts.zip` | [MTS static GTFS](https://www.sdmts.com/google_transit_files/google_transit.zip), renamed `mts.zip` (or unzipped into `gtfs/mts/`) |
| `gtfs/nctd.zip` | [NCTD static GTFS](https://lfportal.nctd.org/staticGTFS/google_transit.zip), renamed `nctd.zip` (or unzipped into `gtfs/nctd/`) |
| `osm/` | [Geofabrik Southern California](https://download.geofabrik.de/north-america/us/california/socal.html) GeoPackage extract (`socal-*-free.gpkg.zip`); unzip so the `.gpkg` sits in `osm/`. Geofabrik publishes a new extract daily, so a fresh download will differ slightly from the Nov. 30, 2026 snapshot used here; layer contents are documented in Geofabrik's [free GIS data guide](https://download.geofabrik.de/osm-data-in-gis-formats-free.pdf) |
| none | SANDAG Land Use 2025 is downloaded by `prep_landuse.ipynb` from `https://geo.sandag.org/server/rest/services/Hosted/Land_Use_2025/FeatureServer/0` |

Newer releases of these sources will give slightly different results. To reproduce the numbers in the paper exactly, use the vintages listed above.

## Cleaned tables (`clean/`)

| File | Rows | From |
| --- | --- | --- |
| `b08201_clean.csv` | 737 tracts | `clean_b08201.ipynb` |
| `b17001_clean.csv` | 737 tracts | `clean_b17001.ipynb` |
| `snap_grocers_sd.csv` | 443 stores (422 public, 15 warehouse clubs, 6 commissaries) | `clean_snap.ipynb` |
| `snap_grocers_sd_with_medium.csv` | 549 stores (528 public) | `clean_snap.ipynb` |
| `transit_stops_am_peak.csv` | 5,717 stops (1,829 frequent) | `frequent_stops.ipynb` |

Each CSV has a matching `.csvt` giving QGIS the field types.

## GeoPackage layers (`gis/carfree_food_access.gpkg`)

All layers are in NAD83 / California Zone 6 (US feet), EPSG:2230.

| Layer | Geometry | Features | Key fields | Made by |
| --- | --- | --- | --- | --- |
| `tracts` | Polygon | 736 | `GEOID`, `hh_total`, `hh_noveh`, `pct_noveh`, `cv_noveh`, `pov_universe`, `pct_poverty`, `cv_poverty` | `join_acs_to_tracts` |
| `blocks` | Polygon | 28,633 | `GEOID20`, `POP20`, `HOUSING20`, `tract_geoid` | `prep_blocks` |
| `residential` | Polygon | about 80,000 | `lu`, `description` | `prep_landuse` |
| `grocers` | Point | 443 | `store_type`, `access`, `medium` | `load_points` |
| `grocers_with_medium` | Point | 549 | same | `load_points` |
| `transit_stops` | Point | 5,717 | `departures`, `headway_min`, `frequent`, `is_rail`, `is_rapid`, `walk_ft` | `load_points` |
| `county` | Polygon | 1 | none | `prep_osm` |
| `walk_network` | Line | 441,899 | `fclass`, `name`, `length_ft` | `prep_osm` |
| `freeways` | Line | 7,634 | `fclass`, `ref` | `prep_osm` |

Tract 9901 (water only) is in the ACS tables but has no polygon in the cartographic boundary file, so `tracts` has 736 features. Four tracts (62, 63, 99.02, 100.16) have no households.

## Notes on the data

- **ACS reliability.** 515 of 737 tracts have a coefficient of variation above 0.40 for car-free households. One tract (38) reports 100% car-free with 15 households and a margin of error of ±26.
- **Census block noise.** 2020 block counts include noise added by the Census Bureau for privacy. Sums over many blocks, such as tract totals, are reliable.
- **SNAP names.** USDA store names can lag behind real changes; the Othello Ave Costco Business Center is listed as "Costco Wholesale 0578."
- **Coastline.** The 1:500,000 boundaries are generalized, so a few beachfront stops (Carlsbad Blvd) fall just outside the county outline. All are non-frequent and do not affect the analysis.
