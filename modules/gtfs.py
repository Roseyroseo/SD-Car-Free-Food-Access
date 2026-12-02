"""Find frequent transit stops from a GTFS feed.

A stop is "frequent" when it has enough scheduled departures in a peak
window on an ordinary weekday. With the defaults (7:00-9:00 a.m., 8 or more
departures) that is an average headway of 15 minutes or less.

Typical use in a notebook:

    from modules.gtfs import load_feed, pick_service_date, stop_frequency

    feed = load_feed(RAW / "gtfs" / "mts")
    day = pick_service_date(feed)
    stops = stop_frequency(feed, day, agency="MTS")
"""
from datetime import date, timedelta
from pathlib import Path
import zipfile

import pandas as pd

# GTFS route_type codes for rail
RAIL_ROUTE_TYPES = {0, 1, 2, 12}  # tram/light rail, subway, rail, monorail


def load_feed(path):
    """Read the GTFS text files needed here into a dict of DataFrames.

    path can be an unzipped folder or the .zip itself. calendar.txt and
    calendar_dates.txt are both optional in GTFS; missing ones come back empty.
    """
    path = Path(path)
    names = ["stops", "routes", "trips", "stop_times", "calendar", "calendar_dates"]
    feed = {}

    def _read(handle):
        return pd.read_csv(handle, dtype=str, keep_default_na=False)

    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as z:
            members = {Path(m).name: m for m in z.namelist()}
            for n in names:
                fname = f"{n}.txt"
                feed[n] = _read(z.open(members[fname])) if fname in members else pd.DataFrame()
    else:
        for n in names:
            f = path / f"{n}.txt"
            feed[n] = _read(f) if f.exists() else pd.DataFrame()

    for required in ["stops", "routes", "trips", "stop_times"]:
        if feed[required].empty:
            raise FileNotFoundError(f"{required}.txt missing or empty in {path}")
    # Strip stray whitespace some feeds put in headers and values
    for n, df in feed.items():
        if df.empty:
            continue
        df.columns = df.columns.str.strip()
        feed[n] = df.apply(lambda s: s.str.strip())
    return feed


def _to_date(s):
    return date(int(s[:4]), int(s[4:6]), int(s[6:8]))


def feed_date_range(feed):
    """First and last service dates the feed covers."""
    dates = []
    cal = feed["calendar"]
    if not cal.empty:
        dates += [_to_date(d) for d in cal["start_date"]] + [_to_date(d) for d in cal["end_date"]]
    cd = feed["calendar_dates"]
    if not cd.empty:
        dates += [_to_date(d) for d in cd["date"]]
    if not dates:
        raise ValueError("Feed has no calendar.txt or calendar_dates.txt dates")
    return min(dates), max(dates)


def active_service_ids(feed, day):
    """service_ids running on a given date, applying calendar_dates exceptions."""
    weekday = ["monday", "tuesday", "wednesday", "thursday", "friday",
               "saturday", "sunday"][day.weekday()]
    ids = set()
    cal = feed["calendar"]
    if not cal.empty:
        start = cal["start_date"].map(_to_date)
        end = cal["end_date"].map(_to_date)
        running = (start <= day) & (end >= day) & (cal[weekday] == "1")
        ids |= set(cal.loc[running, "service_id"])
    cd = feed["calendar_dates"]
    if not cd.empty:
        today = cd[cd["date"] == day.strftime("%Y%m%d")]
        ids |= set(today.loc[today["exception_type"] == "1", "service_id"])
        ids -= set(today.loc[today["exception_type"] == "2", "service_id"])
    return ids


def pick_service_date(feed, weekday=2, skip_days=7):
    """Pick an ordinary weekday the feed covers (default: a Wednesday).

    Skips the first week of the feed and any date with calendar_dates
    removals (usually holidays), then returns the first match.
    """
    first, last = feed_date_range(feed)
    cd = feed["calendar_dates"]
    removed = set()
    if not cd.empty:
        removed = set(cd.loc[cd["exception_type"] == "2", "date"])
    day = first + timedelta(days=skip_days)
    while day <= last:
        if day.weekday() == weekday and day.strftime("%Y%m%d") not in removed:
            if active_service_ids(feed, day):
                return day
        day += timedelta(days=1)
    raise ValueError(f"No suitable weekday between {first} and {last}")


def _seconds(t):
    """'HH:MM:SS' to seconds after midnight; GTFS allows hours past 24."""
    h, m, s = (int(x) for x in t.split(":"))
    return h * 3600 + m * 60 + s


def stop_frequency(feed, day, agency, start="07:00:00", end="09:00:00",
                   min_departures=8, rapid_pattern="rapid", rapid_routes=(),
                   exclude_agency_ids=()):
    """Count departures per stop in a peak window and flag frequent stops.

    Counts a departure only where passengers can board (pickup_type is not 1)
    and the stop is not the trip's last stop.

    Frequency is measured per direction, route by route: for each route at a
    stop, take its busier direction, then add those up across routes. So a
    shared platform with a train every 30 minutes each way counts as 4
    departures in two hours, not 8, while two routes running the same way
    still add together. direction_id only has meaning within one route, so
    directions are never compared across routes. Uses the trips'
    direction_id, or their headsign if direction_id is missing.

    A stop is Rapid if any route serving it has rapid_pattern in its name or
    a route_short_name listed in rapid_routes.

    Routes run by an agency in exclude_agency_ids (routes.txt agency_id) are
    left out, e.g. an airport's own terminal shuttle inside a transit feed.

    Returns one row per stop with at least one departure in the window, with:
      departures (summed per-route busiest direction), departures_all (every
      departure), headway_min, route_types, routes, is_rail, is_rapid, frequent
    """
    services = active_service_ids(feed, day)
    trips = feed["trips"][feed["trips"]["service_id"].isin(services)].copy()
    routes_tbl = feed["routes"]
    if exclude_agency_ids and "agency_id" in routes_tbl:
        keep = routes_tbl.loc[~routes_tbl["agency_id"].isin(set(exclude_agency_ids)), "route_id"]
        trips = trips[trips["route_id"].isin(keep)]
    if "direction_id" in trips and (trips["direction_id"] != "").any():
        trips["direction"] = trips["direction_id"]
    elif "trip_headsign" in trips:
        trips["direction"] = trips["trip_headsign"]
    else:
        print(f"{agency}: no direction_id or trip_headsign; counting both directions together")
        trips["direction"] = ""
    st = feed["stop_times"].merge(trips[["trip_id", "route_id", "direction"]], on="trip_id")

    # Drop each trip's last stop (arrivals only) and no-pickup stops
    st["seq"] = st["stop_sequence"].astype(int)
    last_seq = st.groupby("trip_id")["seq"].transform("max")
    st = st[st["seq"] < last_seq]
    if "pickup_type" in st.columns:
        st = st[st["pickup_type"] != "1"]

    # Stops with blank times (timepoints only) can't be placed in the window
    st = st[st["departure_time"] != ""]
    secs = st["departure_time"].map(_seconds)
    st = st[(secs >= _seconds(start)) & (secs < _seconds(end))]

    routes = feed["routes"].copy()
    routes["route_type"] = routes["route_type"].astype(int)
    name_cols = [c for c in ["route_short_name", "route_long_name"] if c in routes]
    routes["label"] = routes[name_cols].agg(" ".join, axis=1).str.strip()
    short = routes["route_short_name"] if "route_short_name" in routes else ""
    routes["is_rapid"] = (routes["label"].str.contains(rapid_pattern, case=False)
                          | pd.Series(short, index=routes.index).isin(set(rapid_routes)))
    st = st.merge(routes[["route_id", "route_type", "label", "is_rapid"]], on="route_id")

    by_direction = st.groupby(["stop_id", "route_id", "direction"]).size()
    busiest = (by_direction.groupby(level=["stop_id", "route_id"]).max()
               .groupby(level="stop_id").sum().rename("departures"))

    per_stop = st.groupby("stop_id").agg(
        departures_all=("trip_id", "size"),
        route_types=("route_type", lambda s: sorted(set(s))),
        routes=("label", lambda s: "; ".join(sorted(set(s)))),
        is_rapid=("is_rapid", "any"),
    ).join(busiest).reset_index()
    per_stop["is_rail"] = per_stop["route_types"].map(
        lambda types: any(t in RAIL_ROUTE_TYPES for t in types))
    window_min = (_seconds(end) - _seconds(start)) / 60
    per_stop["headway_min"] = (window_min / per_stop["departures"]).round(1)
    per_stop["frequent"] = per_stop["departures"] >= min_departures

    stops = feed["stops"][["stop_id", "stop_name", "stop_lat", "stop_lon"]].copy()
    out = stops.merge(per_stop, on="stop_id", how="inner")
    out["stop_lat"] = out["stop_lat"].astype(float)
    out["stop_lon"] = out["stop_lon"].astype(float)
    out["route_types"] = out["route_types"].map(lambda t: ",".join(map(str, t)))
    out.insert(0, "agency", agency)
    out.insert(1, "stop_uid", agency + "_" + out["stop_id"])
    return out
