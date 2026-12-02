"""Small helpers for reading and writing layers in the project GeoPackage.

Close QGIS (or at least remove the GeoPackage's layers from the project)
before writing: QGIS holds a lock on open GeoPackages on Windows.
"""
from pathlib import Path

import geopandas as gpd

# NAD83 / California Zone 6 (US feet): the project's working CRS
PROJECT_CRS = "EPSG:2230"


def list_layers(gpkg):
    """Names of the layers already in a GeoPackage (empty if it doesn't exist)."""
    gpkg = Path(gpkg)
    if not gpkg.exists():
        return []
    try:
        return list(gpd.list_layers(gpkg)["name"])  # geopandas 1.0+
    except AttributeError:
        import pyogrio
        return [row[0] for row in pyogrio.list_layers(gpkg)]


def write_layer(gdf, gpkg, layer, overwrite=False):
    """Write gdf into the GeoPackage as `layer`, leaving its other layers alone.

    Refuses to replace an existing layer unless overwrite=True, so a rerun
    can't silently wipe a layer you edited in QGIS.
    """
    gpkg = Path(gpkg)
    gpkg.parent.mkdir(parents=True, exist_ok=True)
    existing = list_layers(gpkg)
    if layer in existing and not overwrite:
        raise FileExistsError(
            f"Layer '{layer}' already exists in {gpkg.name}. "
            "Pass overwrite=True to replace it.")
    kwargs = {}
    if layer in existing:
        kwargs["layer_options"] = {"OVERWRITE": "YES"}
    gdf.to_file(gpkg, layer=layer, driver="GPKG", engine="pyogrio", **kwargs)
    print(f"Wrote {len(gdf):,} features to {gpkg.name} as '{layer}' ({gdf.crs})")
    print("Layers now in the GeoPackage:", list_layers(gpkg))
