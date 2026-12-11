# 📒 Kamus data · Follow the Money

Dibuat otomatis dari isi folder `data/` pada 11 Des 2026 20:04 WIB dengan `python -m src.kamus_data`. 3 berkas data, 15 kolom, 3.694 baris. Jenis kolom: 7 angka bulat, 1 angka desimal, 2 kategori, 5 teks.

| Berkas | Baris | Kolom | Jenis kolom |
|---|---:|---:|---|
| `apbd_provinsi.csv` | 3.618 | 8 | 5 angka bulat, 1 kategori, 2 teks |
| `penduduk_provinsi.csv` | 38 | 4 | 2 angka bulat, 1 angka desimal, 1 teks |
| `provinsi.geojson` | 38 | 3 | 1 kategori, 2 teks |

## `apbd_provinsi.csv`

3.618 baris · 8 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `kode_bps` | angka bulat | 3.618 | 38 | 11 | 96 | 11 · 12 · 13 |
| `provinsi` | teks | 3.618 | 38 |  |  | Aceh · Sumatera Utara · Sumatera Barat |
| `tahun` | angka bulat | 3.618 | 3 | 2022 | 2024 | 2022 · 2023 · 2024 |
| `akun` | teks | 3.618 | 39 |  |  | Pendapatan Daerah · PAD · Pajak Daerah |
| `induk` | kategori | 3.288 (90.9%) | 9 |  |  | Belanja Lainnya · Belanja Daerah · PAD |
| `tingkat` | angka bulat | 3.618 | 3 | 1 | 3 | 1 · 2 · 3 |
| `anggaran` | angka bulat | 3.618 | 3.280 | -1691476984000 | 151888705683220 | 41167021930593 · 5558028865718 · 2071543781727 |
| `realisasi` | angka bulat | 3.618 | 3.349 | -4000000000 | 144138367901020 | 41608539018174 · 5474778922628 · 2236799396767 |

## `penduduk_provinsi.csv`

38 baris · 4 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `kode_bps` | angka bulat | 38 | 38 | 11 | 96 | 11 · 12 · 13 |
| `provinsi` | teks | 38 | 38 |  |  | Aceh · Sumatera Utara · Sumatera Barat |
| `luas_km2` | angka desimal | 38 | 38 | 661.53 | 153430.36 | 56835.02 · 72437.76 · 42107.67 |
| `penduduk_2025` | angka bulat | 38 | 38 | 549700 | 50759000 | 5626000 · 15785800 · 5914300 |

## `provinsi.geojson`

38 baris · 3 kolom

| Kolom | Jenis | Terisi | Unik | Min | Maks | Contoh |
|---|---|---:|---:|---|---|---|
| `kode_bps` | teks | 38 | 38 |  |  | 11 · 12 · 13 |
| `provinsi` | teks | 38 | 38 |  |  | Aceh · Sumatera Utara · Sumatera Barat |
| `geometri` | kategori | 38 | 2 |  |  | MultiPolygon · Polygon |
