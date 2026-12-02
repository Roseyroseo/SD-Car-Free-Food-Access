"""Small helpers for reading and writing layers in the project GeoPackage.

Close QGIS (or at least remove the GeoPackage's layers from the project)
before writing: QGIS holds a lock on open GeoPackages on Windows.
"""
import json
import urllib.parse
import urllib.request
from pathlib import Path

import geopandas as gpd
import pandas as pd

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


def points_from_csv(path, x, y, crs="EPSG:4326", dtype=None):
    """Read a CSV with coordinate columns into a point GeoDataFrame."""
    df = pd.read_csv(path, dtype=dtype)
    return gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df[x], df[y]), crs=crs)


def county_outline(gpkg, tract_layer="tracts"):
    """Dissolve the tract layer into one county polygon."""
    tracts = gpd.read_file(gpkg, layer=tract_layer)
    return tracts[["geometry"]].dissolve().reset_index(drop=True)


# --- ArcGIS REST feature services (e.g. SANDAG) ------------------------------

def _arcgis_query(layer_url, **params):
    """One request to an ArcGIS FeatureServer layer's /query endpoint."""
    params.setdefault("f", "json")
    url = layer_url.rstrip("/") + "/query?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=120) as resp:
        data = json.load(resp)
    if "error" in data:
        raise RuntimeError(f"ArcGIS error: {data['error']}")
    return data


def arcgis_distinct(layer_url, fields, where="1=1"):
    """Distinct combinations of some fields, e.g. every land use code and its name."""
    data = _arcgis_query(layer_url, where=where, outFields=",".join(fields),
                         returnDistinctValues="true", returnGeometry="false",
                         orderByFields=fields[0])
    return pd.DataFrame([f["attributes"] for f in data["features"]])


def fetch_arcgis(layer_url, where="1=1", out_fields="*", page_size=2000):
    """Download every matching feature from an ArcGIS layer, page by page.

    Services cap each response (often 2,000 features), so this requests
    pages until all are in. Returns a GeoDataFrame in WGS 84 (EPSG:4326),
    the coordinate system GeoJSON uses; reproject afterwards.
    """
    total = _arcgis_query(layer_url, where=where, returnCountOnly="true")["count"]
    print(f"{total:,} features to download")
    frames, offset = [], 0
    while offset < total:
        data = _arcgis_query(layer_url, f="geojson", where=where, outFields=out_fields,
                             outSR=4326, orderByFields="objectid",
                             resultOffset=offset, resultRecordCount=page_size)
        feats = data.get("features", [])
        if not feats:
            break
        frames.append(gpd.GeoDataFrame.from_features(feats, crs="EPSG:4326"))
        offset += len(feats)
        print(f"  {offset:,} / {total:,}")
    gdf = pd.concat(frames, ignore_index=True)
    if len(gdf) != total:
        print(f"WARNING: expected {total:,} features, got {len(gdf):,}")
    return gpd.GeoDataFrame(gdf, geometry="geometry", crs="EPSG:4326")
