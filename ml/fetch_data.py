"""
Build the disaster dataset for the DEMS prediction model.

Sources (both free, no account needed):
  - NASA EONET v3  https://eonet.gsfc.nasa.gov/docs/v3
      wildfires, severe storms, volcanoes, floods, sea & lake ice
  - USGS Earthquake Catalog  https://earthquake.usgs.gov/fdsnws/event/1/
      earthquakes of magnitude >= 6

Run:   python fetch_data.py
Output:
  data/raw/        one file per download chunk (cached; re-running skips them)
  data/processed/disasters.csv   cleaned, merged dataset

The date window is fixed so anyone re-running this gets the same data.
Built for slow connections: small chunks, long timeouts, retries, resume.
"""
import json
import time
from pathlib import Path

import pandas as pd
import requests

START_YEAR, END_YEAR = 2002, 2025
CHUNK_YEARS = 4
MIN_QUAKE_MAGNITUDE = 6

EONET_CATEGORIES = {
    "wildfires": "Wildfires",
    "severeStorms": "Severe Storms",
    "volcanoes": "Volcanoes",
    "floods": "Floods",
    "seaLakeIce": "Sea and Lake Ice",
}

HERE = Path(__file__).parent
RAW = HERE / "data" / "raw"
PROCESSED = HERE / "data" / "processed"


def download(url, params, dest):
    """Download url to dest unless dest already exists. Retries on failure."""
    if dest.exists():
        print(f"  cached   {dest.name}")
        return
    for attempt in range(1, 11):
        try:
            # (connect, read): give up fast on a dead connection, allow slow downloads
            r = requests.get(url, params=params, timeout=(30, 300))
            r.raise_for_status()
            tmp = dest.with_suffix(".part")
            tmp.write_bytes(r.content)
            tmp.replace(dest)  # only a complete file gets the real name
            print(f"  saved    {dest.name} ({len(r.content) // 1024} KB)")
            time.sleep(2)  # be polite to the API
            return
        except requests.RequestException as e:
            wait = min(10 * attempt, 60)
            print(f"  attempt {attempt} failed for {dest.name}: {e}. Retrying in {wait}s")
            time.sleep(wait)
    raise SystemExit(f"Giving up on {dest.name}. Re-run the script later to resume.")


def year_chunks():
    for start in range(START_YEAR, END_YEAR + 1, CHUNK_YEARS):
        yield start, min(start + CHUNK_YEARS - 1, END_YEAR)


def fetch_all():
    RAW.mkdir(parents=True, exist_ok=True)
    print("NASA EONET:")
    for cat in EONET_CATEGORIES:
        for y0, y1 in year_chunks():
            download(
                "https://eonet.gsfc.nasa.gov/api/v3/events",
                {"status": "all", "category": cat, "start": f"{y0}-01-01", "end": f"{y1}-12-31"},
                RAW / f"eonet_{cat}_{y0}_{y1}.json",
            )
    print("USGS earthquakes:")
    for y0, y1 in year_chunks():
        download(
            "https://earthquake.usgs.gov/fdsnws/event/1/query",
            {"format": "csv", "starttime": f"{y0}-01-01", "endtime": f"{y1}-12-31T23:59:59",
             "minmagnitude": MIN_QUAKE_MAGNITUDE, "eventtype": "earthquake"},
            RAW / f"usgs_earthquakes_{y0}_{y1}.csv",
        )


def first_point(geometry):
    """EONET geometry is a Point [lon, lat] or a Polygon [[[lon, lat], ...]]; return one (lon, lat)."""
    coords = geometry["coordinates"]
    if geometry["type"] == "Point":
        return coords[0], coords[1]
    ring = coords[0]
    return sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)


def parse_eonet():
    rows = []
    for path in sorted(RAW.glob("eonet_*.json")):
        cat = path.stem.split("_")[1]
        for ev in json.loads(path.read_text(encoding="utf-8"))["events"]:
            if not ev.get("geometry"):
                continue
            g = ev["geometry"][0]  # first observation = where/when the event started
            lon, lat = first_point(g)
            rows.append({
                "id": ev["id"],
                "source": "NASA EONET",
                "category": EONET_CATEGORIES[cat],
                "title": ev["title"],
                "date": g["date"][:10],
                "latitude": lat,
                "longitude": lon,
                "magnitude": g.get("magnitudeValue"),
                "magnitude_unit": g.get("magnitudeUnit"),
            })
    return pd.DataFrame(rows)


def parse_usgs():
    df = pd.concat(pd.read_csv(p) for p in sorted(RAW.glob("usgs_earthquakes_*.csv")))
    return pd.DataFrame({
        "id": "USGS_" + df["id"],
        "source": "USGS",
        "category": "Earthquakes",
        "title": df["place"],
        "date": df["time"].str[:10],
        "latitude": df["latitude"],
        "longitude": df["longitude"],
        "magnitude": df["mag"],
        "magnitude_unit": df["magType"],
    })


def build_dataset():
    df = pd.concat([parse_eonet(), parse_usgs()], ignore_index=True)
    before = len(df)
    df = df.drop_duplicates("id")  # an event can span two year-chunks
    df = df.dropna(subset=["latitude", "longitude", "date"])
    df = df[df["latitude"].between(-90, 90) & df["longitude"].between(-180, 180)]
    df = df[df["date"].str[:4].astype(int).between(START_YEAR, END_YEAR)]
    df = df.sort_values(["date", "id"]).reset_index(drop=True)
    print(f"\nRows: {before} downloaded -> {len(df)} after cleaning")
    print(df["category"].value_counts().to_string())

    PROCESSED.mkdir(parents=True, exist_ok=True)
    out = PROCESSED / "disasters.csv"
    df.to_csv(out, index=False)
    print(f"\nWrote {out}")


if __name__ == "__main__":
    fetch_all()
    build_dataset()
