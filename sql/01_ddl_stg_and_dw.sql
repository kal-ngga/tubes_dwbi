-- ============================================================================
-- Tugas Besar DW & BI (BBK3BAB3) - Kelas 24-01 Kelompok 12
-- DDL Schema Staging (stg) & Data Warehouse Star Schema (dw)
-- Database: dwbi_hotel (PostgreSQL 16)
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS stg;
CREATE SCHEMA IF NOT EXISTS dw;

-- ============================================================================
-- 1. STAGING TABLES (stg.*)
-- ============================================================================

DROP TABLE IF EXISTS stg.stg_hbd CASCADE;
CREATE TABLE stg.stg_hbd (
    stg_row_id                      BIGSERIAL PRIMARY KEY,
    hotel                           VARCHAR(50),
    is_canceled                     INTEGER,
    lead_time                       INTEGER,
    arrival_date_year               INTEGER,
    arrival_date_month              VARCHAR(20),
    arrival_date_week_number        INTEGER,
    arrival_date_day_of_month       INTEGER,
    stays_in_weekend_nights         INTEGER,
    stays_in_week_nights            INTEGER,
    adults                          INTEGER,
    children                        VARCHAR(20),
    babies                          INTEGER,
    meal                            VARCHAR(20),
    country                         VARCHAR(10),
    market_segment                  VARCHAR(50),
    distribution_channel            VARCHAR(50),
    is_repeated_guest               INTEGER,
    previous_cancellations          INTEGER,
    previous_bookings_not_canceled  INTEGER,
    reserved_room_type              VARCHAR(10),
    assigned_room_type              VARCHAR(10),
    booking_changes                 INTEGER,
    deposit_type                    VARCHAR(30),
    agent                           VARCHAR(20),
    company                         VARCHAR(20),
    days_in_waiting_list            INTEGER,
    customer_type                   VARCHAR(30),
    adr                             NUMERIC(12, 4),
    required_car_parking_spaces     INTEGER,
    total_of_special_requests       INTEGER,
    reservation_status              VARCHAR(30),
    reservation_status_date         DATE
);

DROP TABLE IF EXISTS stg.stg_weather CASCADE;
CREATE TABLE stg.stg_weather (
    weather_date        DATE,
    hotel_type          VARCHAR(50),
    city                VARCHAR(50),
    latitude            NUMERIC(9, 6),
    longitude           NUMERIC(9, 6),
    temp_max            NUMERIC(6, 2),
    temp_min            NUMERIC(6, 2),
    precipitation_sum   NUMERIC(8, 2),
    rain_sum            NUMERIC(8, 2),
    sunshine_duration   NUMERIC(10, 2),
    wind_speed_max      NUMERIC(6, 2),
    weather_code        INTEGER,
    is_rainy            BOOLEAN
);

DROP TABLE IF EXISTS stg.stg_fx CASCADE;
CREATE TABLE stg.stg_fx (
    fx_date             DATE,
    base_currency       VARCHAR(10),
    target_currency     VARCHAR(10),
    rate_to_eur         NUMERIC(16, 6),
    pct_change_30d      NUMERIC(12, 6),
    is_forward_filled   BOOLEAN
);

DROP TABLE IF EXISTS stg.stg_holiday CASCADE;
CREATE TABLE stg.stg_holiday (
    holiday_date        DATE,
    country_iso2        VARCHAR(10),
    local_name          VARCHAR(200),
    holiday_name        VARCHAR(200),
    is_global           BOOLEAN,
    types               VARCHAR(100)
);

DROP TABLE IF EXISTS stg.stg_country CASCADE;
CREATE TABLE stg.stg_country (
    iso3                VARCHAR(10),
    iso2                VARCHAR(10),
    country_name        VARCHAR(150),
    region              VARCHAR(80),
    subregion           VARCHAR(80),
    latitude            NUMERIC(10, 6),
    longitude           NUMERIC(10, 6),
    currency_code       VARCHAR(10),
    currency_name       VARCHAR(100),
    is_eurozone         BOOLEAN,
    is_domestic         BOOLEAN,
    distance_to_pt_km   NUMERIC(10, 2)
);

-- ============================================================================
-- 2. DATA WAREHOUSE STAR SCHEMA (dw.*)
-- ============================================================================

DROP TABLE IF EXISTS dw.fact_booking CASCADE;
DROP TABLE IF EXISTS dw.dim_date CASCADE;
DROP TABLE IF EXISTS dw.dim_hotel CASCADE;
DROP TABLE IF EXISTS dw.dim_country CASCADE;
DROP TABLE IF EXISTS dw.dim_channel CASCADE;
DROP TABLE IF EXISTS dw.dim_booking_terms CASCADE;
DROP TABLE IF EXISTS dw.dim_room CASCADE;
DROP TABLE IF EXISTS dw.dim_weather CASCADE;
DROP TABLE IF EXISTS dw.dim_origin_holiday CASCADE;
DROP TABLE IF EXISTS dw.dim_fx CASCADE;

-- P1: dim_date (role-playing: arrival_date, booking_date, status_date)
CREATE TABLE dw.dim_date (
    date_key        INTEGER PRIMARY KEY, -- YYYYMMDD, -1 = Unknown
    full_date       DATE UNIQUE,
    day_of_week     INTEGER,             -- 1=Mon .. 7=Sun
    day_name        VARCHAR(15),
    day_of_month    INTEGER,
    week_of_year    INTEGER,
    month_num       INTEGER,
    month_name      VARCHAR(15),
    quarter_num     INTEGER,
    year_num        INTEGER,
    season          VARCHAR(15),         -- Winter/Spring/Summer/Autumn
    is_weekend      BOOLEAN NOT NULL DEFAULT FALSE,
    is_pt_holiday   BOOLEAN NOT NULL DEFAULT FALSE,
    pt_holiday_name VARCHAR(200),
    is_long_weekend BOOLEAN NOT NULL DEFAULT FALSE
);

-- P1: dim_hotel
CREATE TABLE dw.dim_hotel (
    hotel_key   SERIAL PRIMARY KEY,
    hotel_type  VARCHAR(50) NOT NULL UNIQUE, -- 'City Hotel' / 'Resort Hotel' / 'Unknown'
    hotel_name  VARCHAR(100) NOT NULL,
    city        VARCHAR(50) NOT NULL,
    latitude    NUMERIC(9, 6),
    longitude   NUMERIC(9, 6)
);

-- P1: dim_country
CREATE TABLE dw.dim_country (
    country_key         SERIAL PRIMARY KEY,
    iso3                VARCHAR(10) NOT NULL UNIQUE,
    iso2                VARCHAR(10),
    country_name        VARCHAR(150) NOT NULL,
    region              VARCHAR(80),
    subregion           VARCHAR(80),
    currency_code       VARCHAR(10),
    distance_to_pt_km   NUMERIC(10, 2),
    is_domestic         BOOLEAN NOT NULL DEFAULT FALSE,
    is_eurozone         BOOLEAN NOT NULL DEFAULT FALSE,
    holiday_supported   BOOLEAN NOT NULL DEFAULT FALSE,
    fx_supported        BOOLEAN NOT NULL DEFAULT FALSE
);

-- P1: dim_channel
CREATE TABLE dw.dim_channel (
    channel_key             SERIAL PRIMARY KEY,
    market_segment          VARCHAR(50) NOT NULL,
    distribution_channel    VARCHAR(50) NOT NULL,
    has_agent               BOOLEAN NOT NULL,
    has_company             BOOLEAN NOT NULL,
    UNIQUE (market_segment, distribution_channel, has_agent, has_company)
);

-- P1: dim_booking_terms
CREATE TABLE dw.dim_booking_terms (
    booking_terms_key   SERIAL PRIMARY KEY,
    deposit_type        VARCHAR(30) NOT NULL,
    customer_type       VARCHAR(30) NOT NULL,
    meal                VARCHAR(20) NOT NULL,
    is_repeated_guest   BOOLEAN NOT NULL,
    UNIQUE (deposit_type, customer_type, meal, is_repeated_guest)
);

-- P1: dim_room
CREATE TABLE dw.dim_room (
    room_key            SERIAL PRIMARY KEY,
    reserved_room_type  VARCHAR(10) NOT NULL,
    assigned_room_type  VARCHAR(10) NOT NULL,
    room_changed        BOOLEAN NOT NULL,
    UNIQUE (reserved_room_type, assigned_room_type, room_changed)
);

-- P1: dim_weather (grain: hotel_type x weather_date)
CREATE TABLE dw.dim_weather (
    weather_key         SERIAL PRIMARY KEY,
    weather_date        DATE NOT NULL,
    hotel_type          VARCHAR(50) NOT NULL,
    city                VARCHAR(50),
    temp_max            NUMERIC(6, 2),
    temp_min            NUMERIC(6, 2),
    precipitation_sum   NUMERIC(8, 2),
    rain_sum            NUMERIC(8, 2),
    sunshine_duration   NUMERIC(10, 2),
    wind_speed_max      NUMERIC(6, 2),
    weather_code        INTEGER,
    is_rainy            BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (weather_date, hotel_type)
);

-- P2: dim_origin_holiday (grain: country_iso3 x holiday_date)
CREATE TABLE dw.dim_origin_holiday (
    origin_holiday_key  SERIAL PRIMARY KEY,
    holiday_date        DATE NOT NULL,
    country_iso3        VARCHAR(10) NOT NULL,
    is_holiday_origin   BOOLEAN NOT NULL DEFAULT FALSE,
    holiday_name        VARCHAR(200),
    holiday_supported   BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (holiday_date, country_iso3)
);

-- P3: dim_fx (grain: currency_code x fx_date)
CREATE TABLE dw.dim_fx (
    fx_key          SERIAL PRIMARY KEY,
    fx_date         DATE NOT NULL,
    currency_code   VARCHAR(10) NOT NULL,
    rate_to_eur     NUMERIC(16, 6),
    pct_change_30d  NUMERIC(12, 6),
    fx_supported    BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (fx_date, currency_code)
);

-- Fact Table: dw.fact_booking (grain: 1 row = 1 reservation)
CREATE TABLE dw.fact_booking (
    booking_key                     BIGSERIAL PRIMARY KEY,
    stg_row_id                      BIGINT,
    arrival_date_key                INTEGER NOT NULL REFERENCES dw.dim_date(date_key),
    booking_date_key                INTEGER NOT NULL REFERENCES dw.dim_date(date_key),
    status_date_key                 INTEGER NOT NULL REFERENCES dw.dim_date(date_key),
    hotel_key                       INTEGER NOT NULL REFERENCES dw.dim_hotel(hotel_key),
    country_key                     INTEGER NOT NULL REFERENCES dw.dim_country(country_key),
    channel_key                     INTEGER NOT NULL REFERENCES dw.dim_channel(channel_key),
    booking_terms_key               INTEGER NOT NULL REFERENCES dw.dim_booking_terms(booking_terms_key),
    room_key                        INTEGER NOT NULL REFERENCES dw.dim_room(room_key),
    weather_key                     INTEGER NOT NULL REFERENCES dw.dim_weather(weather_key),
    origin_holiday_key              INTEGER NOT NULL REFERENCES dw.dim_origin_holiday(origin_holiday_key),
    fx_key                          INTEGER NOT NULL REFERENCES dw.dim_fx(fx_key),

    -- Original measures
    is_canceled                     SMALLINT NOT NULL CHECK (is_canceled IN (0, 1)),
    lead_time                       INTEGER NOT NULL,
    stays_in_weekend_nights         INTEGER NOT NULL,
    stays_in_week_nights            INTEGER NOT NULL,
    adults                          INTEGER NOT NULL,
    children                        INTEGER NOT NULL,
    babies                          INTEGER NOT NULL,
    adr                             NUMERIC(12, 4) NOT NULL,
    booking_changes                 INTEGER NOT NULL,
    days_in_waiting_list            INTEGER NOT NULL,
    required_car_parking_spaces     INTEGER NOT NULL,
    total_of_special_requests       INTEGER NOT NULL,
    previous_cancellations          INTEGER NOT NULL,
    previous_bookings_not_canceled  INTEGER NOT NULL,

    -- Derived measures (proksi volume & pendapatan)
    total_nights                    INTEGER NOT NULL,
    total_guests                    INTEGER NOT NULL,
    estimated_revenue               NUMERIC(14, 4) NOT NULL,
    revenue_lost                    NUMERIC(14, 4) NOT NULL,
    room_nights_sold                INTEGER NOT NULL,

    -- Data Mining output columns (populated post-modeling)
    cancel_probability              NUMERIC(6, 4),
    cancel_risk_band                VARCHAR(10)
);

-- Indexes for BI & lookup performance
CREATE INDEX idx_fact_arrival_date ON dw.fact_booking(arrival_date_key);
CREATE INDEX idx_fact_booking_date ON dw.fact_booking(booking_date_key);
CREATE INDEX idx_fact_hotel        ON dw.fact_booking(hotel_key);
CREATE INDEX idx_fact_country      ON dw.fact_booking(country_key);
CREATE INDEX idx_fact_channel      ON dw.fact_booking(channel_key);
CREATE INDEX idx_fact_terms        ON dw.fact_booking(booking_terms_key);
CREATE INDEX idx_fact_weather      ON dw.fact_booking(weather_key);
CREATE INDEX idx_fact_canceled     ON dw.fact_booking(is_canceled);
