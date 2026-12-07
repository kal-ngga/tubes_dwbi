#!/usr/bin/env python3
"""Fetch daily EUR exchange rates from Frankfurter (ECB) into raw/ for dim_fx."""

import csv
import datetime as dt
import json
import urllib.request
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "raw"
# Cover 2013-01-01..2017-08-31 so booking_date (arrival_date - lead_time) is also covered.
START_DATE = "2013-01-01"
END_DATE = "2017-08-31"
CURRENCIES_URL = "https://api.frankfurter.dev/v1/currencies"
RATES_URL = f"https://api.frankfurter.dev/v1/{START_DATE}..{END_DATE}?base=EUR"


def fetch_json(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    curr_bytes = fetch_json(CURRENCIES_URL)
    (RAW_DIR / "fx_currencies.json").write_bytes(curr_bytes)

    rates_bytes = fetch_json(RATES_URL)
    raw_path = RAW_DIR / "fx_eur_raw.json"
    raw_path.write_bytes(rates_bytes)

    payload = json.loads(rates_bytes.decode("utf-8"))
    raw_rates = payload.get("rates", {})
    sorted_dates = sorted(raw_rates.keys())
    all_currencies = sorted({cur for d in sorted_dates for cur in raw_rates[d].keys()})

    # Build continuous daily series with forward-fill for weekends/bank holidays.
    start = dt.date.fromisoformat(START_DATE)
    end = dt.date.fromisoformat(END_DATE)

    last_known: dict[str, float] = {}
    daily_series: dict[str, dict[str, float]] = {}
    rows = []

    cur_date = start
    while cur_date <= end:
        d_str = cur_date.isoformat()
        day_rates = raw_rates.get(d_str)
        is_ffill = day_rates is None

        if day_rates:
            for cur, val in day_rates.items():
                last_known[cur] = float(val)

        # Record EUR=1.0 as baseline reference too
        daily_series[d_str] = dict(last_known)
        d_30_ago = (cur_date - dt.timedelta(days=30)).isoformat()
        prev_30 = daily_series.get(d_30_ago, {})

        for cur in all_currencies:
            rate = last_known.get(cur)
            if rate is None:
                continue
            rate_30 = prev_30.get(cur)
            pct_change_30d = round(((rate - rate_30) / rate_30) * 100.0, 6) if rate_30 else ""
            rows.append(
                {
                    "fx_date": d_str,
                    "base_currency": "EUR",
                    "target_currency": cur,
                    "rate_to_eur": rate,
                    "pct_change_30d": pct_change_30d,
                    "is_forward_filled": str(is_ffill).lower(),
                }
            )
        cur_date += dt.timedelta(days=1)

    csv_path = RAW_DIR / "fx_eur_daily.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "fx_date",
                "base_currency",
                "target_currency",
                "rate_to_eur",
                "pct_change_30d",
                "is_forward_filled",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(
        f"Saved {len(sorted_dates)} trading days ({len(all_currencies)} currencies) -> "
        f"{len(rows)} daily rows in {csv_path}"
    )


if __name__ == "__main__":
    main()
