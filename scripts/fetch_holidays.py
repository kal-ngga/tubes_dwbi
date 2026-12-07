#!/usr/bin/env python3
"""Fetch public holidays (2015-2017) from Nager.Date API into raw/."""

import concurrent.futures
import csv
import json
import urllib.error
import urllib.request
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "raw"
YEARS = [2015, 2016, 2017]
BASE_URL = "https://nagerholidays.com/api/v3"


def fetch_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = resp.read().decode("utf-8").strip()
        return json.loads(body) if body else []


def fetch_country_year(task: tuple[str, int]) -> tuple[str, int, list, str | None]:
    iso2, year = task
    url = f"{BASE_URL}/publicholidays/{year}/{iso2}"
    try:
        data = fetch_json(url)
        return iso2, year, data if isinstance(data, list) else [], None
    except urllib.error.HTTPError as e:
        if e.code in (204, 404):
            return iso2, year, [], None
        return iso2, year, [], f"HTTP {e.code}"
    except Exception as e:
        return iso2, year, [], str(e)


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    available = fetch_json(f"{BASE_URL}/AvailableCountries")
    (RAW_DIR / "holidays_available_countries.json").write_text(
        json.dumps(available, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    country_codes = sorted({c["countryCode"] for c in available if c.get("countryCode")})
    tasks = [(code, y) for code in country_codes for y in YEARS]

    all_records = []
    pt_records = []
    errors = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        for iso2, year, data, err in pool.map(fetch_country_year, tasks):
            if err:
                errors.append((iso2, year, err))
                continue
            for item in data:
                all_records.append(item)
                if iso2 == "PT":
                    pt_records.append(item)

    (RAW_DIR / "holidays_pt_2015_2017.json").write_text(
        json.dumps(pt_records, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (RAW_DIR / "holidays_all_2015_2017.json").write_text(
        json.dumps(all_records, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    csv_path = RAW_DIR / "holidays_2015_2017.csv"
    fieldnames = [
        "holiday_date",
        "country_iso2",
        "local_name",
        "holiday_name",
        "is_global",
        "types",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for rec in sorted(all_records, key=lambda x: (x.get("countryCode", ""), x.get("date", ""))):
            writer.writerow(
                {
                    "holiday_date": rec.get("date", ""),
                    "country_iso2": rec.get("countryCode", ""),
                    "local_name": rec.get("localName", ""),
                    "holiday_name": rec.get("name", ""),
                    "is_global": str(bool(rec.get("global", False))).lower(),
                    "types": ",".join(rec.get("types") or []),
                }
            )

    print(
        f"Saved {len(all_records)} holiday rows across {len(country_codes)} countries "
        f"(PT: {len(pt_records)} rows, errors: {len(errors)}) to {csv_path}"
    )
    if errors:
        print("Errors:", errors[:10])


if __name__ == "__main__":
    main()
