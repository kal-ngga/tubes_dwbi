#!/usr/bin/env python3
"""Comprehensive EDA for Hotel Booking Demand (HBD) and supporting raw datasets."""

import csv
import datetime as dt
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
DOCS = ROOT / "docs"

MONTH_MAP = {
    "January": 1, "February": 2, "March": 3, "April": 4,
    "May": 5, "June": 6, "July": 7, "August": 8,
    "September": 9, "October": 10, "November": 11, "December": 12,
}


def percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    if f == c:
        return sorted_vals[f]
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


def main() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    hbd_path = RAW / "hotel_bookings.csv"

    with hbd_path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        rows = list(reader)

    total_rows = len(rows)

    # 1. Exact duplicate analysis (all 32 columns)
    seen_tuples = Counter()
    dup_flags = []
    for r in rows:
        t = tuple(r[c] for c in columns)
        seen_tuples[t] += 1
        dup_flags.append(seen_tuples[t] > 1)

    extra_dup_rows = sum(1 for x in dup_flags if x)
    unique_row_patterns = len(seen_tuples)
    patterns_with_dups = sum(1 for cnt in seen_tuples.values() if cnt > 1)
    max_dup_multiplicity = max(seen_tuples.values())

    # Compare unique vs duplicate rows
    dup_stats = {"unique_first_occ": Counter(), "extra_dups": Counter()}
    dup_by_hotel = {"unique_first_occ": Counter(), "extra_dups": Counter()}
    dup_by_segment = {"unique_first_occ": Counter(), "extra_dups": Counter()}
    dup_by_cust = {"unique_first_occ": Counter(), "extra_dups": Counter()}
    dup_by_deposit = {"unique_first_occ": Counter(), "extra_dups": Counter()}

    # 2. General & quality counters
    hotel_counts = Counter()
    cancel_counts = Counter()
    null_counts = Counter()
    zero_guests = 0
    zero_guests_canceled = 0
    zero_nights = 0
    zero_nights_canceled = 0
    neg_adr = 0
    zero_adr = 0
    extreme_adr_1000 = 0
    adr_values = []
    lead_times = []
    arrival_dates = []
    booking_dates = []
    country_counts = Counter()
    deposit_cancel = defaultdict(lambda: [0, 0])  # [total, canceled]
    segment_cancel = defaultdict(lambda: [0, 0])
    hotel_cancel = defaultdict(lambda: [0, 0])
    year_counts = Counter()

    for r, is_extra_dup in zip(rows, dup_flags):
        bucket = "extra_dups" if is_extra_dup else "unique_first_occ"
        hotel = r["hotel"]
        is_c = int(r["is_canceled"])
        seg = r["market_segment"]
        cust = r["customer_type"]
        dep = r["deposit_type"]

        dup_stats[bucket][is_c] += 1
        dup_by_hotel[bucket][hotel] += 1
        dup_by_segment[bucket][seg] += 1
        dup_by_cust[bucket][cust] += 1
        dup_by_deposit[bucket][dep] += 1

        hotel_counts[hotel] += 1
        cancel_counts[is_c] += 1
        hotel_cancel[hotel][0] += 1
        hotel_cancel[hotel][1] += is_c
        deposit_cancel[dep][0] += 1
        deposit_cancel[dep][1] += is_c
        segment_cancel[seg][0] += 1
        segment_cancel[seg][1] += is_c

        # Missing / "NULL" checks
        for col in ["children", "country", "agent", "company"]:
            val = (r[col] or "").strip()
            if val in ("", "NA", "NaN", "nan", "NULL", "null"):
                null_counts[col] += 1

        # Guests & nights
        adults = int(float(r["adults"]))
        children = 0 if (r["children"] or "").strip() in ("", "NA", "NaN", "nan", "NULL") else int(float(r["children"]))
        babies = int(float(r["babies"]))
        total_guests = adults + children + babies
        total_nights = int(r["stays_in_weekend_nights"]) + int(r["stays_in_week_nights"])

        if total_guests == 0:
            zero_guests += 1
            zero_guests_canceled += is_c
        if total_nights == 0:
            zero_nights += 1
            zero_nights_canceled += is_c

        adr = float(r["adr"])
        adr_values.append(adr)
        if adr < 0:
            neg_adr += 1
        if adr == 0:
            zero_adr += 1
        if adr > 1000:
            extreme_adr_1000 += 1

        lt = int(r["lead_time"])
        lead_times.append(lt)

        arr_d = dt.date(
            int(r["arrival_date_year"]),
            MONTH_MAP[r["arrival_date_month"]],
            int(r["arrival_date_day_of_month"]),
        )
        book_d = arr_d - dt.timedelta(days=lt)
        arrival_dates.append(arr_d)
        booking_dates.append(book_d)
        year_counts[arr_d.year] += 1

        c_code = (r["country"] or "").strip()
        country_counts[c_code] += 1

    adr_sorted = sorted(adr_values)
    lt_sorted = sorted(lead_times)

    # 3. Cross-check supporting datasets
    with (RAW / "countries_dim.csv").open("r", encoding="utf-8") as f:
        countries_dim = {row["iso3"]: row for row in csv.DictReader(f)}

    with (RAW / "holidays_2015_2017.csv").open("r", encoding="utf-8") as f:
        holiday_iso2s = {row["country_iso2"] for row in csv.DictReader(f)}

    with (RAW / "fx_eur_daily.csv").open("r", encoding="utf-8") as f:
        fx_rows = list(csv.DictReader(f))
        fx_currencies = {row["target_currency"] for row in fx_rows}
        fx_dates = {row["fx_date"] for row in fx_rows}

    with (RAW / "weather_daily.csv").open("r", encoding="utf-8") as f:
        weather_keys = {(row["weather_date"], row["hotel_type"]) for row in csv.DictReader(f)}

    # Check HBD country codes against countries_dim
    unmapped_countries = {}
    mapped_countries = 0
    holiday_supported_bookings = 0
    fx_euro_bookings = 0
    fx_ecb_supported_bookings = 0
    fx_unsupported_bookings = 0

    for c_code, cnt in country_counts.items():
        if c_code in countries_dim:
            mapped_countries += cnt
            info = countries_dim[c_code]
            if info["iso2"] in holiday_iso2s:
                holiday_supported_bookings += cnt
            cur = info["currency_code"]
            if cur == "EUR":
                fx_euro_bookings += cnt
            elif cur in fx_currencies:
                fx_ecb_supported_bookings += cnt
            else:
                fx_unsupported_bookings += cnt
        else:
            unmapped_countries[c_code] = cnt

    # Weather coverage check
    weather_missing = 0
    for arr_d, r in zip(arrival_dates, rows):
        if (arr_d.isoformat(), r["hotel"]) not in weather_keys:
            weather_missing += 1

    # Booking date vs FX date coverage check
    min_fx_date = min(fx_dates)
    max_fx_date = max(fx_dates)
    booking_before_fx = sum(1 for d in booking_dates if d.isoformat() < min_fx_date)

    summary = {
        "total_rows": total_rows,
        "total_columns": len(columns),
        "columns": columns,
        "arrival_date_min": min(arrival_dates).isoformat(),
        "arrival_date_max": max(arrival_dates).isoformat(),
        "booking_date_min": min(booking_dates).isoformat(),
        "booking_date_max": max(booking_dates).isoformat(),
        "year_counts": dict(sorted(year_counts.items())),
        "hotel_counts": dict(hotel_counts),
        "hotel_cancel": {k: {"total": v[0], "canceled": v[1], "rate": round(v[1] / v[0] * 100, 2)} for k, v in hotel_cancel.items()},
        "overall_canceled": cancel_counts[1],
        "overall_not_canceled": cancel_counts[0],
        "overall_cancel_rate_pct": round(cancel_counts[1] / total_rows * 100, 2),
        "duplicates": {
            "exact_extra_dup_rows": extra_dup_rows,
            "exact_extra_dup_pct": round(extra_dup_rows / total_rows * 100, 2),
            "unique_row_patterns": unique_row_patterns,
            "patterns_with_dups": patterns_with_dups,
            "max_multiplicity": max_dup_multiplicity,
            "unique_cancel_rate_pct": round(dup_stats["unique_first_occ"][1] / sum(dup_stats["unique_first_occ"].values()) * 100, 2),
            "extra_dup_cancel_rate_pct": round(dup_stats["extra_dups"][1] / sum(dup_stats["extra_dups"].values()) * 100, 2),
            "extra_dup_by_hotel": dict(dup_by_hotel["extra_dups"]),
            "extra_dup_by_segment": dict(dup_by_segment["extra_dups"].most_common()),
            "extra_dup_by_customer_type": dict(dup_by_cust["extra_dups"].most_common()),
            "extra_dup_by_deposit": dict(dup_by_deposit["extra_dups"].most_common()),
        },
        "data_quality": {
            "null_or_literal_NULL_counts": dict(null_counts),
            "zero_guests_rows": zero_guests,
            "zero_guests_canceled": zero_guests_canceled,
            "zero_nights_rows": zero_nights,
            "zero_nights_canceled": zero_nights_canceled,
            "negative_adr_rows": neg_adr,
            "zero_adr_rows": zero_adr,
            "extreme_adr_gt_1000_rows": extreme_adr_1000,
            "adr_stats": {
                "min": adr_sorted[0],
                "p01": round(percentile(adr_sorted, 1), 2),
                "p25": round(percentile(adr_sorted, 25), 2),
                "median": round(percentile(adr_sorted, 50), 2),
                "p75": round(percentile(adr_sorted, 75), 2),
                "p95": round(percentile(adr_sorted, 95), 2),
                "p99": round(percentile(adr_sorted, 99), 2),
                "max": adr_sorted[-1],
            },
            "lead_time_stats": {
                "min": lt_sorted[0],
                "median": round(percentile(lt_sorted, 50), 2),
                "p95": round(percentile(lt_sorted, 95), 2),
                "max": lt_sorted[-1],
            },
        },
        "deposit_cancel": {k: {"total": v[0], "canceled": v[1], "rate": round(v[1] / v[0] * 100, 2)} for k, v in deposit_cancel.items()},
        "segment_cancel": {k: {"total": v[0], "canceled": v[1], "rate": round(v[1] / v[0] * 100, 2)} for k, v in segment_cancel.items()},
        "top_15_countries": country_counts.most_common(15),
        "unique_country_codes_in_hbd": len(country_counts),
        "cross_dataset_coverage": {
            "mapped_to_countries_dim_rows": mapped_countries,
            "unmapped_country_codes": unmapped_countries,
            "holiday_supported_rows": holiday_supported_bookings,
            "holiday_supported_pct": round(holiday_supported_bookings / total_rows * 100, 2),
            "fx_eurozone_rows": fx_euro_bookings,
            "fx_ecb_supported_rows": fx_ecb_supported_bookings,
            "fx_unsupported_rows": fx_unsupported_bookings,
            "weather_missing_rows": weather_missing,
            "fx_date_range": [min_fx_date, max_fx_date],
            "booking_dates_before_fx_min": booking_before_fx,
        },
    }

    (DOCS / "eda_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
