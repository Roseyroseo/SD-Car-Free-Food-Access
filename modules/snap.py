"""Clean the USDA FNS Historical SNAP Retailer Locator file.

The download is a zipped CSV of every retailer authorized at any point in
the past 20 years, nationwide. These helpers normalize the column names,
keep stores in one county that are still authorized, and filter store types.
"""
import zipfile
from pathlib import Path

import pandas as pd


def _norm(name):
    """'Store Type' -> 'store_type'."""
    return "_".join(str(name).strip().lower().replace("/", " ").split())


def read_snap(path):
    """Read the retailer file from the .zip or an extracted .csv, as text.

    Column names are normalized to lower_snake_case so the rest of the code
    doesn't depend on the file's exact capitalization or spacing.
    """
    path = Path(path)
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as z:
            csvs = [m for m in z.namelist() if m.lower().endswith(".csv")]
            if len(csvs) != 1:
                raise ValueError(f"Expected one CSV in {path.name}, found {csvs}")
            df = pd.read_csv(z.open(csvs[0]), dtype=str, keep_default_na=False,
                             encoding_errors="replace")
    else:
        df = pd.read_csv(path, dtype=str, keep_default_na=False,
                         encoding_errors="replace")
    df.columns = [_norm(c) for c in df.columns]
    return df.apply(lambda s: s.str.strip())


def find_column(df, *candidates):
    """Return the first column name that exists, so small naming changes don't break things."""
    for c in candidates:
        if c in df.columns:
            return c
    raise KeyError(f"None of {candidates} in columns: {list(df.columns)}")


def filter_county(df, state="CA", county="SAN DIEGO"):
    """Keep one county's retailers."""
    st = find_column(df, "state")
    co = find_column(df, "county")
    return df[(df[st].str.upper() == state.upper())
              & (df[co].str.upper().str.contains(county.upper(), regex=False))].copy()


def currently_authorized(df):
    """Keep stores with no end date, i.e. still authorized when the file was made."""
    end = find_column(df, "end_date", "authorization_end_date")
    return df[df[end] == ""].copy()
