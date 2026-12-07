#!/usr/bin/env python3
"""Fetch daily historical weather (ERA5) for Lisbon & Algarve from Open-Meteo into raw/."""

import csv
import json
import urllib.parse
import urllib.request
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "raw"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
START_DATE = "2015-07-01"
END_DATE = "2017-08-31"
DAILY_VARS = [
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "rain_sum",
    "sunshine_duration",
    "wind_speed_10m_max",
    "weather_code",
]

LOCATIONS = [
    {"hotel_type": "City Hotel", "city": "Lisbon", "latitude": 38.7223, "longitude": -9.1393},
    {"hotel_type": "Resort Hotel", "city": "Algarve", "latitude": 37.0194, "longitude": -7.9304},
]


def fetch_location(loc: dict) -> dict:
    params = urllib.parse.urlencode(
        {
            "latitude": loc["latitude"],
            "longitude": loc["longitude"],
            "start_date": START_DATE,
            "end_date": END_DATE,
            "timezone": "Europe/Lisbon",
            "daily": ",".join(DAILY_VARS),
        }
    )
    url = f"{ARCHIVE_URL}?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    raw_bundle = {}
    rows = []

    for loc in LOCATIONS:
        data = fetch_location(loc)
        raw_bundle[loc["city"]] = data
        daily = data.get("daily", {})
        dates = daily.get("time", [])

        for i, d_str in enumerate(dates):
            precip = daily["precipitation_sum"][i]
            rows.append(
                {
                    "weather_date": d_str,
                    "hotel_type": loc["hotel_type"],
                    "city": loc["city"],
                    "latitude": loc["latitude"],
                    "longitude": loc["longitude"],
                    "temp_max": daily["temperature_2m_max"][i],
                    "temp_min": daily["temperature_2m_min"][i],
                    "precipitation_sum": precip,
                    "rain_sum": daily["rain_sum"][i],
                    "sunshine_duration": daily["sunshine_duration"][i],
                    "wind_speed_max": daily["wind_speed_10m_max"][i],
                    "weather_code": daily["weather_code"][i],
                    "is_rainy": str(precip is not None and float(precip) > 1.0).lower(),
                }
            )

    raw_path = RAW_DIR / "weather_raw.json"
    raw_path.write_text(json.dumps(raw_bundle, indent=2), encoding="utf-8")

    csv_path = RAW_DIR / "weather_daily.csv"
    fieldnames = [
        "weather_date",
        "hotel_type",
        "city",
        "latitude",
        "longitude",
        "temp_max",
        "temp_min",
        "precipitation_sum",
        "rain_sum",
        "sunshine_duration",
        "wind_speed_max",
        "weather_code",
        "is_rainy",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {len(rows)} weather rows to {raw_path} and {csv_path}")


if __name__ == "__main__":
    main()
