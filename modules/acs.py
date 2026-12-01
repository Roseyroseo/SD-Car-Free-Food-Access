"""Helpers for cleaning American Community Survey tables from data.census.gov.

Typical use in a notebook:

    from modules.acs import (find_acs_file, read_acs, select_columns,
                             add_percent, add_cv, quick_checks, export_for_qgis)

    src = find_acs_file(RAW, "B17001")
    raw = read_acs(src)
    df = select_columns(raw, {"B17001_001E": "pov_universe", ...})
    add_percent(df, "pov_below", "pov_universe", "pct_poverty")
    add_cv(df, "pov_below", "pov_below_moe", "cv_poverty")
    export_for_qgis(df, ["GEOID", "pct_poverty", ...], CLEAN / "b17001_clean.csv")
"""
from pathlib import Path

import pandas as pd

# Prefix data.census.gov puts in front of tract GEOIDs ("1400000US06073000100")
TRACT_PREFIX = "1400000US"

# 90% margins of error -> standard error
Z_90 = 1.645


def find_acs_file(raw_dir, table, year=2024, product="ACSDT5Y"):
    """Return the data CSV for one ACS table inside raw_dir.

    data.census.gov downloads unzip to a folder like
    ``ACSDT5Y2024.B17001_2026-12-01T101500/ACSDT5Y2024.B17001-Data.csv``.
    The download timestamp changes every time, so this searches for it.
    """
    pattern = f"**/{product}{year}.{table}-Data.csv"
    matches = sorted(Path(raw_dir).glob(pattern))
    if not matches:
        raise FileNotFoundError(f"No {pattern} under {raw_dir}")
    if len(matches) > 1:
        print(f"Found {len(matches)} downloads of {table}; using the newest:")
        for m in matches:
            print("  ", m)
    return matches[-1]


def read_acs(path):
    """Read a data.census.gov CSV as text.

    Skips the second row (long text labels) and keeps every column as a
    string so GEOIDs keep their leading zero.
    """
    return pd.read_csv(path, skiprows=[1], dtype=str)


def select_columns(raw, keep, geo_col="GEO_ID", name_col="NAME"):
    """Keep and rename the columns you need, and build a GEOID join key.

    keep: dict of {census column: new name}, e.g. {"B17001_001E": "pov_universe"}.
    Census placeholders ("-", "*****", "(X)") become missing values.
    Count columns use pandas' nullable integer type so missing stays missing.
    """
    df = raw[[geo_col, name_col, *keep]].rename(columns=keep).copy()
    for col in keep.values():
        values = pd.to_numeric(df[col], errors="coerce")
        df[col] = values.round().astype("Int64")
    df["GEOID"] = df[geo_col].str.replace(TRACT_PREFIX, "", regex=False)
    return df.drop(columns=geo_col)


def add_percent(df, numerator, denominator, name, decimals=2):
    """Add numerator / denominator * 100. Missing where the denominator is 0."""
    denom = df[denominator].astype("float").where(df[denominator] > 0)
    df[name] = (df[numerator].astype("float") / denom * 100).round(decimals)
    return df


def add_cv(df, estimate, moe, name, decimals=3):
    """Add the coefficient of variation of an estimate from its 90% MOE.

    Missing where the estimate is 0, since the CV is undefined there.
    """
    est = df[estimate].astype("float").where(df[estimate] > 0)
    df[name] = ((df[moe].astype("float") / Z_90) / est).round(decimals)
    return df


def quick_checks(df, pct_col, cv_col=None, county_fips="06073", cv_cutoff=0.40):
    """Print the sanity checks used before joining to tracts."""
    print("Tracts:", len(df))
    print("GEOIDs all 11 characters:", df["GEOID"].str.len().eq(11).all())
    print(f"All in county {county_fips}:", df["GEOID"].str.startswith(county_fips).all())
    print(f"Tracts with no value for {pct_col}:", df[pct_col].isna().sum())
    if cv_col is not None:
        print(f"Tracts with {cv_col} > {cv_cutoff}:", (df[cv_col] > cv_cutoff).sum())


def _qgis_type(series):
    """Map a pandas column to a QGIS .csvt field type."""
    if pd.api.types.is_integer_dtype(series):
        return "Integer"
    if pd.api.types.is_float_dtype(series):
        return "Real"
    return "String"


def export_for_qgis(df, cols, out_path):
    """Write a CSV plus a matching .csvt so QGIS reads each field's type.

    The .csvt keeps GEOID as text; without it QGIS may read it as a number
    and drop the leading zero, which breaks the join to tracts.
    """
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df[cols].to_csv(out_path, index=False)
    types = [_qgis_type(df[c]) for c in cols]
    out_path.with_suffix(".csvt").write_text(",".join(f'"{t}"' for t in types))
    print(f"Wrote {out_path} ({len(df)} rows)")
    print("Field types:", dict(zip(cols, types)))
    return out_path
