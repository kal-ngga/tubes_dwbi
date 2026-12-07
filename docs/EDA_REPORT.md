# Laporan Exploratory Data Analysis (EDA) — Hotel Booking Demand & Data Pendukung

> **Proyek:** Tugas Besar DW & BI (BBK3BAB3) — `TugasBesar-Kelas24-01-Kelompok12.pdf`  
> **Tanggal Eksekusi:** 7 Desember 2026  
> **Sumber Skrip:** `scripts/run_eda.py` (hasil terstruktur tersimpan di `docs/eda_summary.json`)  
> **Catatan:** Seluruh angka pada dokumen ini berasal dari eksekusi langsung terhadap file mentah di folder `raw/`.

---

## 1. Ringkasan Dataset Utama (`raw/hotel_bookings.csv`)

| Metrik | Nilai Aktual |
| :--- | :--- |
| **Total Baris** | **119.390** reservasi |
| **Total Kolom** | **32** kolom |
| **Cakupan Hotel** | `City Hotel` (Lisbon): **79.330** (66,45%) · `Resort Hotel` (Algarve): **40.060** (33,55%) |
| **Rentang `arrival_date`** | `2015-07-01` s.d. `2017-08-31` (2015: 21.996 · 2016: 56.707 · 2017: 40.687) |
| **Rentang `booking_date`** (`arrival - lead_time`) | `2013-06-24` s.d. `2017-08-31` |
| **Baseline Pembatalan Global** | **44.224** batal (**37,04%**) vs **75.166** tidak batal (**62,96%**) |
| **Pembatalan per Hotel** | `City Hotel`: **41,73%** (33.102/79.330) · `Resort Hotel`: **27,76%** (11.122/40.060) |
| **Lead Time** | Min: `0` hari · Median: `69` hari · P95: `320` hari · Max: `737` hari |
| **ADR (Average Daily Rate)** | Min: `-6,38` · P25: `69,29` · Median: `94,58` · P75: `126,00` · P95: `193,50` · P99: `252,00` · Max: `5.400,00` |

---

## 2. Analisis Baris Duplikat (Dasar Keputusan Tim #1)

Pada dataset HBD tidak terdapat `booking_id` maupun `guest_id`. Pemeriksaan duplikat persis (*exact match* di seluruh 32 kolom) menghasilkan temuan penting:

| Metrik Duplikat | Nilai |
| :--- | :--- |
| **Pola Baris Unik (kemunculan pertama)** | **87.396** baris |
| **Baris Duplikat Tambahan** | **31.994** baris (**26,80%** dari total dataset) |
| **Jumlah Pola yang Memiliki Duplikat** | **8.171** pola (multiplisitas maksimum: **180** baris identik) |
| **Cancellation Rate — Baris Unik** | **27,49%** |
| **Cancellation Rate — Baris Duplikat Tambahan** | **63,13%** |

### Distribusi 31.994 Baris Duplikat Tambahan
- **Menurut Hotel:** `City Hotel` = **25.902** (80,96%) · `Resort Hotel` = **6.092** (19,04%).
- **Menurut Segmen Pasar:** `Groups` = **14.869** · `Offline TA/TO` = **10.330** · `Online TA` = **4.859** · `Corporate` = **1.083** · `Direct` = **802** · `Complementary` = **41** · `Aviation` = **10**.
  - **78,76% (25.199 dari 31.994)** duplikat berasal dari segmen **`Groups` dan `Offline TA/TO`**.
- **Menurut Tipe Deposit:** `No Deposit` = **18.390** · `Non Refund` = **13.549** · `Refundable` = **55**.
- **Menurut Tipe Pelanggan:** `Transient` = **17.627** · `Transient-Party` = **13.397** · `Contract` = **937** · `Group` = **33**.

### Rekomendasi Keputusan #1: **PERTAHANKAN (Jangan Dihapus)**
1. Dalam PMS hotel sumber data (Antonio et al., 2019), pemesanan rombongan/biro perjalanan untuk beberapa kamar sekaligus dengan tanggal, segmen, dan tarif yang sama dicatat sebagai **beberapa baris reservasi terpisah** (1 baris = 1 kamar/unit reservasi).
2. Jika 31.994 baris duplikat dihapus, **78,8% volume segmen grup & biro perjalanan akan hilang**, tingkat pembatalan turun secara artifisial dari **37,04% → 27,49%**, dan metrik `room_nights_sold` serta `estimated_revenue` akan menyimpang jauh dari realita bisnis.
3. **Catatan untuk Data Mining:** Pada tahap modeling, kita tetap mempertahankan baris-baris ini di `dw.fact_booking` (dan dapat menambahkan flag/uji sensitivitas bila diperlukan), sambil mendokumentasikan alasan domain ini di Bab 3 & Bab 4 laporan.

---

## 3. Audit Kualitas Data (`Data Quality`) & Aturan Cleansing

| Isu Kualitas Data | Jumlah Baris | Temuan & Rencana Penanganan di ETL (`stg` → `dw`) |
| :--- | :---: | :--- |
| `children` kosong / `NA` | **4** | Ubah menjadi `0` saat load ke `dw.fact_booking`. |
| `country` bernilai `"NULL"` | **488** | Petakan ke *unknown member* `"UNK"` di `dw.dim_country`. |
| `agent` bernilai `"NULL"` | **16.340** (13,69%) | Bukan *missing value*; artinya booking tanpa agen (`has_agent = FALSE`). |
| `company` bernilai `"NULL"` | **112.593** (94,31%) | Bukan *missing value*; artinya booking non-korporat (`has_company = FALSE`). |
| `total_guests = 0` (`adults+children+babies = 0`) | **180** (25 batal) | **Buang** pada proses cleansing karena reservasi tanpa tamu tidak valid. |
| `total_nights = 0` (`weekend+week_nights = 0`) | **715** (35 batal) | **Buang** (atau pisahkan sebagai *day-use*/anomali nol malam) agar `estimated_revenue` dan `ALOS` tidak bias. *(Catatan: sebagian baris overlap dengan `total_guests = 0`).* |
| `adr < 0` (ADR negatif) | **1** (`-6,38`) | **Buang** karena tarif harian negatif tidak valid secara bisnis. |
| `adr > 1.000` (outlier ekstrem) | **1** (`5.400,00`) | **Buang** (atau beri flag outlier) karena jauh di atas P99 (`252,00`) dan akan mendistorsi rata-rata ADR. |
| `adr = 0` | **1.959** | **Pertahankan** (umumnya segmen `Complementary` atau promo/kesepakatan khusus), namun catat di keterbatasan/analisis. |

### Anomali Domain Penting (Wajib Dicatat di Laporan)
- **Anomali `deposit_type = "Non Refund"`:** Dari **14.587** booking bertipe `Non Refund`, sebanyak **14.494** di antaranya **dibatalkan (99,36%)**, dibandingkan `No Deposit` (**28,38%**) dan `Refundable` (**22,22%**). Pola ini merupakan karakteristik historis PMS pada dataset HBD (banyak terkait pembatalan grup/no-show dengan deposit non-refundable) dan menjadi fitur dominan dalam model klasifikasi.
- **Pembatalan per Segmen Pasar:** `Groups` (**61,06%**) > `Online TA` (**36,72%**) > `Offline TA/TO` (**34,32%**) > `Aviation` (**21,94%**) > `Corporate` (**18,73%**) > `Direct` (**15,34%**) > `Complementary` (**13,06%**).
- **Kolom Data Leakage (WAJIB DIBUANG dari Model Mining):** `reservation_status` dan `reservation_status_date`.

---

## 4. Verifikasi Integrasi 4 Data Pendukung (`[VERIFIKASI]` Terjawab)

| Sumber Pendukung | Hasil Verifikasi Terhadap HBD | Tindakan di ETL |
| :--- | :--- | :--- |
| **Open-Meteo (`weather_daily.csv`)** | **0 baris hilang** (**100% cocok** untuk seluruh `arrival_date` dan kedua hotel). | Join langsung berdasarkan `(arrival_date, hotel_type)`. |
| **REST Countries (`countries_dim.csv`)** | **117.620** baris cocok langsung via `iso3`. Hanya 3 kode tidak cocok: `"CN"` (**1.279** baris), `"TMP"` (**3** baris), `"NULL"` (**488** baris). | Tambahkan mapping di ETL: `"CN" → "CHN"` (China), `"TMP" → "TLS"` (Timor-Leste), `"NULL" → "UNK"`. Cakupan menjadi **99,59%** valid + 0,41% `"UNK"`. |
| **Nager.Date (`holidays_2015_2017.csv`)** | **116.280 / 119.390 (97,40%)** booking berasal dari negara yang didukung Nager.Date (menjadi **98,47%** setelah `"CN" → "CHN"`). Portugal (`PT`) lengkap 51 hari libur (2015–2017). | Beri flag `holiday_supported` (`TRUE`/`FALSE`) pada `dim_origin_holiday` agar negara yang belum didukung tidak dianggap `"tidak pernah libur"`. |
| **Frankfurter (`fx_eur_daily.csv`)** | Rentang tanggal `2013-01-02` s.d. `2017-08-31` mencakup **100%** `booking_date` (paling awal `2013-06-24`, **0 baris** di luar rentang). **89.179** baris Eurozone, **26.685** non-Euro didukung ECB (+1.279 setelah `CN → CHN`), **1.756** non-ECB. | Beri flag `is_eurozone` dan `fx_supported`; set `pct_change_30d = 0` untuk Eurozone dan `NULL` untuk non-ECB. |

---

## 5. Top 15 Negara Asal Tamu (Berdasarkan Jumlah Booking)

1. `PRT` (Portugal): **48.590** (40,70%)
2. `GBR` (Inggris): **12.129** (10,16%)
3. `FRA` (Prancis): **10.415** (8,72%)
4. `ESP` (Spanyol): **8.568** (7,18%)
5. `DEU` (Jerman): **7.287** (6,10%)
6. `ITA` (Italia): **3.766** (3,15%)
7. `IRL` (Irlandia): **3.375** (2,83%)
8. `BEL` (Belgia): **2.342** (1,96%)
9. `BRA` (Brasil): **2.224** (1,86%)
10. `NLD` (Belanda): **2.104** (1,76%)
11. `USA` (Amerika Serikat): **2.097** (1,76%)
12. `CHE` (Swiss): **1.730** (1,45%)
13. `CN` → `CHN` (Tiongkok): **1.279** (1,07%)
14. `AUT` (Austria): **1.263** (1,06%)
15. `SWE` (Swedia): **1.024** (0,86%)
*(Total terdapat 178 nilai unik pada kolom `country` di HBD).*
