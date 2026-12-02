# Car-Free Food Access in San Diego County

Which San Diego County census tracts have many households without a vehicle that can reach neither a full-service grocery store nor a frequent transit stop on foot, and where do those gaps cluster?

Standard food access measures assume a car, or count distance in a straight line. This project measures access the way a household without a car experiences it: walking along the actual street and footpath network, either to a grocer or to a transit stop with service every 15 minutes or better. Tracts are then scored by how many car-free households live beyond both, and local spatial statistics show where those gaps concentrate.

**Status:** data assembly complete; network analysis, spatial statistics and maps in progress.

## Method in brief

1. **Where car-free households live.** ACS 2020–2024 counts of households with no vehicle, by census tract.
2. **Where food is.** SNAP-authorized supermarkets, super stores and large grocery stores (USDA), with medium grocers as a sensitivity check. Warehouse clubs and military commissaries are kept but flagged, since not everyone can shop there.
3. **Where frequent transit is.** MTS and NCTD schedules (GTFS): stops with 8 or more departures between 7 and 9 a.m. on an ordinary weekday, counted per direction.
4. **How far people can walk.** OpenStreetMap streets, sidewalks, paths and stairs, excluding freeways: 0.5 mile to a grocer, rail station or Rapid stop, 0.25 mile to a frequent bus stop.
5. **Where homes are.** 2020 Census housing units by block, placed on SANDAG's residential land use so homes are not spread over parks, freeways or commercial land.
6. **The outcome.** For each tract, the share of housing units beyond walking reach of both food and frequent transit, multiplied by its households without a vehicle: the car-free access gap.
7. **Where gaps cluster.** Global and Local Moran's I, with Getis-Ord Gi\* as a check.

Key decisions and their reasons are written out in the notebooks where they are made; see [`notebooks/README.md`](notebooks/README.md).

## Repository structure

```
SD-Car-Free-Food-Access/
├── README.md                  this file
├── environment.yml            Python environment for the notebooks
├── SD-Car-Free-Food-Access.qgz   QGIS project (maps, layouts, network analysis)
├── data/
│   ├── README.md              sources, vintages, download steps, GeoPackage contents
│   ├── raw/                   original downloads, unchanged (not in the repo)
│   ├── clean/                 cleaned tables written by the notebooks
│   └── gis/                   carfree_food_access.gpkg (not in the repo; rebuilt by the notebooks)
├── modules/
│   ├── README.md              what each helper module does
│   ├── acs.py                 ACS table cleaning
│   ├── snap.py                SNAP retailer cleaning
│   ├── gtfs.py                frequent-stop counts from transit schedules
│   └── gis.py                 GeoPackage reading and writing, SANDAG downloads
├── notebooks/
│   ├── README.md              what each notebook does, in run order
│   └── *.ipynb
├── figures/                   exported maps
├── results/                   statistics and tables behind the paper
└── paper/                     drafts (not in the repo)
```

Raw downloads and the GeoPackage are excluded by `.gitignore`: they are large, every source is public, and the notebooks rebuild everything from them.

## How the work is split between Python and QGIS

QGIS is the primary GIS environment: the project file holds the map styling, print layouts and spatial analysis. The data preparation that would otherwise be a long series of manual QGIS steps (filtering, reprojecting, joining, exporting) is done in Jupyter notebooks with pandas and geopandas instead, so it can be rerun exactly and every decision is written down next to the code that makes it.

| Task | QGIS (manual equivalent) | Done here by |
| --- | --- | --- |
| Filter tracts to San Diego County, reproject, save | Query Builder `"COUNTYFP" = '073'`; Export → Save Features As, EPSG:2230 | `join_acs_to_tracts.ipynb` |
| Attach ACS tables to tracts | Layer Properties → Joins, then Field Calculator to store fields | `join_acs_to_tracts.ipynb` |
| Load grocers and transit stops as points | Data Source Manager → Delimited Text, X/Y, EPSG:4326; export in EPSG:2230 | `load_points.ipynb` |
| Filter and reproject Census blocks | Query Builder `"COUNTYFP20" = '073'`; export | `prep_blocks.ipynb` |
| Residential land use | Add ArcGIS REST Server layer, filter `lu`, export | `prep_landuse.ipynb` |
| Walking network, freeways, county outline | Clip roads to the county, filter `fclass`, dissolve tracts | `prep_osm.ipynb` |
| Walking service areas | Network Analysis → Service Area (from layer) | QGIS (planned) |
| Moran's I, LISA, Gi\* | GeoDa or PySAL | planned |
| Maps and layouts | Symbology, Print Layout | QGIS |

Every processed layer lives in one GeoPackage, `data/gis/carfree_food_access.gpkg`, in NAD83 / California Zone 6 (US feet), EPSG:2230. The QGIS project reads its layers from that file with relative paths, so it opens anywhere the repository is cloned once the GeoPackage has been rebuilt.

## Reproducing the project

### 1. Set up

- [QGIS](https://qgis.org) 3.x (version used: Long Term Release 3.44.15 “Solothurn.”).
- Python through conda:

```bash
conda env create -f environment.yml
conda activate sd-carfree-food
```

### 2. Download the raw data

Follow [`data/README.md`](data/README.md): it lists each source, the exact file to download, and the folder it goes in under `data/raw/`. Most are direct downloads; SANDAG land use is downloaded by its notebook.

### 3. Run the notebooks in order

Open Jupyter from the `notebooks/` folder and run each notebook top to bottom, in the order listed in [`notebooks/README.md`](notebooks/README.md). Tables are cleaned first, then the GeoPackage is built.

**Close QGIS while a notebook writes to the GeoPackage.** QGIS locks open GeoPackages on Windows.

### 4. Open the QGIS project

Open `SD-Car-Free-Food-Access.qgz`. Its layers point to `data/gis/carfree_food_access.gpkg` through relative paths.

## Main limitations

- ACS tract estimates of car-free households are noisy (most tracts have a coefficient of variation above 0.40); spatial clustering draws on groups of neighboring tracts rather than any single estimate.
- Access is measured as walking distance, not price. Independent markets usually charge more than chains.
- Frequency is measured for 7–9 a.m. on a weekday; grocery trips happen at other times, and transit access changes through the day.
- People in group quarters (barracks, dorms) are not households and are outside the measure.
- 2020 housing units and 2025 land use differ in date; OpenStreetMap sidewalk coverage varies by neighborhood; Census block counts carry privacy noise.

## Data attribution and licenses

Data © their providers; see [`data/README.md`](data/README.md) for each source's terms. Street data © OpenStreetMap contributors, available under the Open Database License (ODbL). Census and USDA data are public domain. MTS and NCTD schedules are used under each agency's developer terms. SANDAG land use is used under SANDAG's data terms.

Code license: Pending
