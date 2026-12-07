# Decision Log Tim — Tugas Besar DW & BI (BBK3BAB3)

Mengacu pada §2 di `project_context_dwbi_v3.md`.

| No | Topik Keputusan | Opsi yang Tersedia | Rekomendasi | Status | Keputusan Final |
| :---: | :--- | :--- | :--- | :---: | :--- |
| 1 | **Duplikat HBD** (~31 rb baris) | Hapus (*deduplicate*) / Pertahankan | Cek dulu di EDA, lalu dokumentasikan alasannya | `PENDING_EDA` | **Tunggu hasil EDA** (cek pola & jenis duplikat di EDA dulu) |
| 2 | **REST Countries** | API Key v5 / CSV Statis (`mledoze/countries`) | **CSV Statis** (lebih aman & stabil untuk ETL) | `LOCKED` | **CSV Statis (`mledoze/countries`)** — disimpan di `raw/countries_dim.csv` |
| 3 | **Tool Dashboard Online** | Looker Studio / Tableau Public / Metabase / Power BI | **Looker Studio** (paling mudah untuk link publik) | `LOCKED` | **Looker Studio** |
| 4 | **Perspektif BSC Utama** | Keuangan / Pelanggan / Proses Internal | **Keuangan** (utama) + Pelanggan (pendamping) | `LOCKED` | **Keuangan (utama) + Pelanggan (pendamping)** |
| 5 | **Cakupan Model Mining** | Model *at-booking* saja / Tambah model *H-1* | **At-booking** (wajib), *H-1* (opsional) | `LOCKED` | **At-booking (utama) + H-1 (pembanding)** |
| 6 | **Target KPI Final** | Menunggu hasil *baseline* dari DW | Ditetapkan setelah ETL & EDA selesai (12 Des) | `PENDING_DW` | *(Menunggu baseline DW)* |
| 7 | **Identitas File PDF** | `TugasBesar-KelasXX-KelompokXX.pdf` | Isi sesuai kode kelas & nomor kelompok | `LOCKED` | **`TugasBesar-Kelas24-01-Kelompok12.pdf`** |
