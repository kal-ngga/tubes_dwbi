#!/usr/bin/env python3
"""Fetch static country metadata (mledoze/countries) into raw/ for dim_country."""

import csv
import json
import math
import urllib.request
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "raw"
COUNTRIES_URL = "https://raw.githubusercontent.com/mledoze/countries/master/countries.json"
LISBON_LAT = 38.7223
LISBON_LON = -9.1393


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two coordinates."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(COUNTRIES_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw_bytes = resp.read()

    raw_path = RAW_DIR / "countries_raw.json"
    raw_path.write_bytes(raw_bytes)
    countries = json.loads(raw_bytes.decode("utf-8"))

    csv_path = RAW_DIR / "countries_dim.csv"
    fieldnames = [
        "iso3",
        "iso2",
        "country_name",
        "region",
        "subregion",
        "latitude",
        "longitude",
        "currency_code",
        "currency_name",
        "is_eurozone",
        "is_domestic",
        "distance_to_pt_km",
    ]

    rows = []
    for c in countries:
        iso3 = (c.get("cca3") or "").strip().upper()
        iso2 = (c.get("cca2") or "").strip().upper()
        name = (c.get("name", {}).get("common") or "").strip()
        region = (c.get("region") or "").strip()
        subregion = (c.get("subregion") or "").strip()
        latlng = c.get("latlng") or []
        lat = float(latlng[0]) if len(latlng) >= 2 else None
        lon = float(latlng[1]) if len(latlng) >= 2 else None

        currencies = c.get("currencies") or {}
        if currencies:
            curr_code = next(iter(currencies.keys()))
            curr_name = (currencies[curr_code].get("name") or "").strip()
        else:
            curr_code = ""
            curr_name = ""

        is_eurozone = curr_code == "EUR"
        is_domestic = iso3 == "PRT"
        dist_km = haversine_km(lat, lon, LISBON_LAT, LISBON_LON) if (lat is not None and lon is not None) else ""

        rows.append(
            {
                "iso3": iso3,
                "iso2": iso2,
                "country_name": name,
                "region": region,
                "subregion": subregion,
                "latitude": "" if lat is None else lat,
                "longitude": "" if lon is None else lon,
                "currency_code": curr_code,
                "currency_name": curr_name,
                "is_eurozone": str(is_eurozone).lower(),
                "is_domestic": str(is_domestic).lower(),
                "distance_to_pt_km": dist_km,
            }
        )

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {len(rows)} countries to {raw_path} and {csv_path}")


if __name__ == "__main__":
    main()
