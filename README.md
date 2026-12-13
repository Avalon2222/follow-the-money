# 💸 Follow the Money

[![Tes](https://github.com/Avalon2222/follow-the-money/actions/workflows/tes.yml/badge.svg)](https://github.com/Avalon2222/follow-the-money/actions/workflows/tes.yml) [![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://follow-the-money.streamlit.app)

> **Setiap rupiah punya tujuan.** Dashboard interaktif untuk menelusuri **APBD 38 provinsi** Indonesia:
> dari mana uang daerah datang (pajak sendiri atau kiriman pusat), ke mana ia pergi (gaji, barang, atau
> pembangunan), dan bagaimana petanya berubah ketika angka dibaca per penduduk.
> Dibangun dengan Python, pandas, Folium (Leaflet), Plotly, dan Streamlit dari data publik DJPK Kementerian Keuangan.

## 🇬🇧 In English

**Every rupiah has a destination.** An interactive dashboard of regional government budgets (APBD) for all 38 Indonesian provinces, 2022–2024: where the money comes from (local taxes or transfers from Jakarta), where it goes (salaries, goods, or development), and how the map flips once you divide by population.

- **Map** 12 indicators across 38 provinces, from total spending to fiscal independence.
- **Follow** one province's money with a Sankey diagram: revenue, treasury, spending.
- **Compare** fiscal independence against per-capita spending, province by province.

**Built with:** Python, pandas, Folium, Plotly, Streamlit  
**Data:** SIKD portal of the Ministry of Finance (DJPK) and population figures from BPS  
**Engineering:** pytest suite with CI on GitHub Actions, plus a learning mode on how APBD and per-capita math work

*The rest of this README is in Indonesian.*

**🚀 Coba langsung di browser:** [follow-the-money.streamlit.app](https://follow-the-money.streamlit.app)

![Peta belanja per penduduk](docs/screenshots/01_peta.png)

> ℹ️ **Penafian.** Seluruh angka berasal dari **sumber publik**: Portal Data SIKD DJPK Kementerian Keuangan
> (APBD) dan BPS (penduduk). Angka ditampilkan apa adanya sesuai laporan pemda ke SIKD dan dapat berbeda dari
> laporan keuangan yang telah diaudit. Proyek ini bersifat edukatif dan merupakan portofolio pribadi, bukan
> dokumen resmi, serta tidak berafiliasi dengan instansi mana pun.

## Latar belakang

Setiap tahun lebih dari **Rp 1.300 triliun** uang publik dikelola oleh 500-an pemerintah daerah. Berita tentang
APBD biasanya berupa satu angka besar untuk satu daerah. Proyek ini mencoba menjawab pertanyaan yang lebih
menarik: jika semua provinsi diletakkan pada satu peta, **siapa yang paling bergantung pada pusat? Siapa yang
belanjanya paling banyak per orang? Berapa bagian uang yang benar-benar menjadi jalan dan gedung, bukan gaji?**
Sekaligus, proyek ini menjadi latihan membangun alur data lengkap: mengunduh dari portal pemerintah,
merapikan struktur akun, menghitung indikator, dan menyajikannya dalam choropleth dan diagram aliran.

## 🚀 Mulai dari sini

**Ke mana uang APBD provinsi di Indonesia mengalir?** Buka aplikasinya, lalu coba tiga langkah ini:

1. **🗺️ Map**: Lihat sebaran nilai APBD 38 provinsi, lalu ganti Figures di sidebar antara realisasi dan anggaran.
2. **🔍 Province profile**: Pilih satu provinsi untuk melihat aliran uangnya dari pendapatan sampai belanja.
3. **⚖️ Comparison**: Adu dua provinsi secara langsung lewat Head-to-head dua provinsi.

Langkah yang sama juga tampil di aplikasi, di expander **🚀 Mulai dari sini** di atas deretan tab.

## Fitur

| Tab | Isi |
|---|---|
| 🗺️ Map | Choropleth Folium 38 provinsi untuk 12 indikator (total belanja, transfer pusat, belanja per penduduk, kemandirian fiskal, porsi belanja modal, serapan anggaran, dan lain-lain), tooltip ringkas per provinsi, serta peringkat 38 provinsi di sampingnya |
| 🔍 Province profile | Diagram **Sankey** aliran uang satu provinsi: rincian pendapatan → kas daerah → jenis belanja; anggaran vs realisasi; komposisi belanja dibanding nasional; perjalanan 2022–2024 |
| ⚖️ Comparison | Scatter kemandirian fiskal vs belanja per penduduk (ukuran = penduduk, warna = pulau), batang bertumpuk komposisi belanja seluruh provinsi, tabel agregat per pulau |
| 📈 Trends | Garis indikator pilihan 2022–2024, pertumbuhan tahunan per provinsi, potret nasional per jenis belanja |
| 📋 Data & Sources | Tabel indikator, rincian akun per provinsi, download CSV, sumber dan keterbatasan data |
| 🧭 How it works | Alur data, rumus indikator, dan hal-hal yang perlu diwaspadai |
| 🎓 Learning mode | Toggle di sidebar: setiap tab menampilkan penjelasan konsep (choropleth, struktur APBD, per kapita, skala log) |

![Profil provinsi dengan diagram Sankey](docs/screenshots/02_profil.png)
![Perbandingan antar provinsi](docs/screenshots/03_perbandingan.png)

## Cara menjalankan

```bash
git clone https://github.com/Avalon2222/follow-the-money.git
cd follow-the-money
pip install -r requirements.txt
streamlit run app.py
```

Menjalankan tes (otomatis jalan juga di GitHub Actions setiap push dan pull request):

```bash
pytest
```

Memperbarui data dari portal DJPK (opsional, butuh koneksi internet, sekitar 2 menit):

```bash
python scripts/unduh_djpk.py --tahun 2022 2023 2024
```

## Struktur proyek

```
follow-the-money/
├── app.py                   # aplikasi Streamlit
├── data/
│   ├── apbd_provinsi.csv    # APBD per akun, 38 provinsi × 2022–2024 (DJPK)
│   ├── penduduk_provinsi.csv
│   ├── provinsi.geojson     # batas 38 provinsi
│   └── SUMBER_DATA.md       # sumber, cara pengolahan, keterbatasan
├── scripts/unduh_djpk.py    # pengunduh + perapi data dari portal DJPK
├── src/
│   ├── skema.py             # kode provinsi, struktur akun APBD
│   ├── muat_data.py         # memuat CSV/GeoJSON
│   ├── analisis.py          # tabel indikator, peringkat, Sankey, agregat pulau
│   ├── peta.py              # choropleth Folium
│   └── format.py            # Rp 1.367,8 T, 37,4 %
├── tests/                   # 34 tes pytest
└── docs/
    ├── BELAJAR.md           # bahan belajar: APBD, choropleth, per kapita
    ├── LATIHAN.md           # soal latihan bertingkat
    └── screenshots/
```

## Data

Tiga berkas, semuanya publik. Rincian lengkap beserta catatan pengolahan ada di [`data/SUMBER_DATA.md`](data/SUMBER_DATA.md).

| Berkas | Sumber | Catatan |
|---|---|---|
| `apbd_provinsi.csv` | [Portal Data SIKD, DJPK Kemenkeu](https://djpk.kemenkeu.go.id/portal/data/apbd) | Agregat seluruh pemda (pemprov + kab/kota) per provinsi; anggaran dan realisasi per akun |
| `penduduk_provinsi.csv` | BPS, proyeksi pertengahan 2025 | Dipakai sebagai pembagi untuk ketiga tahun |
| `provinsi.geojson` | [Deny Herianto, CC BY 4.0](https://github.com/denyherianto/indonesia-geojson-topojson-maps-with-38-provinces) | Properti diganti ke kode BPS, koordinat disederhanakan |

## Belajar dari proyek ini

- [`docs/BELAJAR.md`](docs/BELAJAR.md): APBD dalam bahasa sehari-hari, cara membaca choropleth tanpa tertipu luas wilayah, kenapa per kapita mengubah cerita, dan bagaimana diagram Sankey dibangun dari tabel.
- [`docs/LATIHAN.md`](docs/LATIHAN.md): latihan dari membaca data sampai menambah indikator baru dan tesnya.

## Teknologi

Python 3.11+, pandas, Streamlit, streamlit-folium, Folium, Plotly, pytest.

## 📒 Kamus data

Setiap kolom di berkas CSV dan JSON folder `data/` dirangkum otomatis: jenis (angka bulat, angka desimal, tanggal,
boolean, kategori, atau teks), jumlah baris terisi, nilai unik, nilai terkecil dan terbesar, serta beberapa contoh.
Bagian **📒 Kamus data** di tab penjelasan menampilkannya per berkas dan bisa diunduh sebagai Markdown; salinan
yang sudah dibuat tersimpan di [`docs/KAMUS_DATA.md`](docs/KAMUS_DATA.md). Jenisnya ditebak dari isinya, jadi
kolom berisi `ya/tidak` tercatat sebagai boolean dan kolom tanggal berformat ISO 8601 tercatat sebagai tanggal.

Setelah data berubah, perbarui kamusnya:

```bash
python -m src.kamus_data          # tulis ulang docs/KAMUS_DATA.md
python -m src.kamus_data --cek    # pastikan berkas dan kolomnya masih sama (keluar 1 kalau beda)
```

## 🏆 Klasemen

Di tab penjelasan ada ekspander **🏆 Klasemen**. Pilih satu berkas data, kolom kategorinya (misalnya negara atau
provinsi), dan ukurannya: total, rata-rata, atau maksimum satu kolom angka, atau sekadar jumlah baris. Kategori lalu
diurutkan dari yang terbesar (atau terkecil) dalam grafik batang dan tabel, lengkap dengan pangsanya terhadap total;
kategori di luar daftar dilipat menjadi satu baris supaya totalnya tetap utuh.
Bawaannya `provinsi` menurut total `anggaran` pada `apbd_provinsi.csv`, sepuluh teratas.

Dari terminal:

```bash
python -m src.klasemen                       # berkas contoh, kategori dan ukuran bawaan, 10 teratas
python -m src.klasemen data/apbd_provinsi.csv provinsi "jumlah baris" - 5 terbawah
```

Semua logikanya murni di `src/klasemen.py` dan diuji di `tests/test_klasemen.py`. Kolom kategori dikenali dari isinya
(teks dengan 2–500 nilai berbeda; tautan, pengenal, dan keterangan panjang dilewati), peringkat memakai aturan
kompetisi (nilai sama berbagi posisi dan posisi berikutnya dilompati), dan baris tanpa kategori dihitung lalu
dilaporkan, bukan dibuang diam-diam.

## 📆 Bandingkan dua periode

Di tab penjelasan ada ekspander **📆 Bandingkan dua periode**. Pilih satu berkas data, kolom waktunya, dan satuan
periode (tahun, bulan, minggu, hari, atau jam), lalu dua periode ditampilkan berdampingan: jumlah baris serta total
dan rata-rata tiap kolom angka, dengan selisih dan persentase perubahannya. Bawaannya dua periode terakhir yang ada
datanya, misalnya `2023` dan `2024` pada `apbd_provinsi.csv`.

Dari terminal:

```bash
python -m src.dua_periode                      # berkas contoh, dua periode terakhir
python -m src.dua_periode data/apbd_provinsi.csv tahun tahun 2023 2024
```

Semua logikanya murni di `src/dua_periode.py` dan diuji di `tests/test_dua_periode.py`. Kolom waktu dikenali dari
isinya (tanggal ISO, tahun, atau stempel waktu Unix), kolom pengenal seperti id, kode, IMO, dan MMSI serta koordinat
sengaja tidak dijumlahkan, dan periode yang kosong tidak ditawarkan supaya perbandingannya selalu punya isi.

## 🔍 Cari di semua data

Pertanyaan yang paling sering muncul saat membuka folder `data/` adalah "kata ini ada di berkas mana?". Bagian
**🔍 Cari di semua data** di tab penjelasan menjawabnya dengan satu kotak: ketik kata atau angka (minimal 2
karakter), lalu semua berkas CSV dan JSON di `data/` diperiksa sekaligus tanpa peka huruf besar maupun aksen.
Hasilnya berupa tabel berkas yang cocok (jumlah baris cocok, total baris, kolom tempat kata itu muncul) dan
beberapa contoh baris dengan kata kuncinya ditebalkan.

Logikanya ada di `src/pencarian.py` dan bisa dipakai langsung dari Python:

```python
from src import pencarian

for cocokan in pencarian.cari_di_data("Jakarta"):
    print(cocokan.berkas, cocokan.baris_cocok, cocokan.nama_kolom)
```

## 🔄 Apa yang berubah sejak cuplikan terakhir

Berkas di `data/` bisa berubah tanpa terasa, apalagi yang diperbarui otomatis. `data/cuplikan_data.json`
menyimpan cuplikan setiap berkas data pada satu titik waktu: jumlah baris, daftar kolom, ukuran, dan sidik
SHA-256 isinya. Bagian **🔄 Apa yang berubah sejak cuplikan terakhir** di tab penjelasan membandingkan data
yang sedang dipakai aplikasi dengan cuplikan itu, lalu menandai berkas yang baru, hilang, bertambah atau
berkurang baris, dan kolom yang berubah.

Setelah data baru diperiksa, perbarui cuplikannya:

```bash
python -m src.cuplikan          # tulis cuplikan baru
python -m src.cuplikan --cek    # hanya tampilkan perbedaan (keluar 1 kalau ada yang berubah)
```

## 📚 Cara mengutip

Kalau angka, grafik, atau kode dari proyek ini kamu pakai di tulisan, presentasi, atau laporan, kutip seperti ini (gaya APA):

> Avalon2222. (2026). Follow the Money [Perangkat lunak]. GitHub. https://github.com/Avalon2222/follow-the-money. Aplikasi web: https://follow-the-money.streamlit.app.

Versi BibTeX, kutipan untuk setiap sumber data, dan tombol unduh `.bib` ada di aplikasi, bagian **📚 Cara mengutip** (satu tempat dengan glosarium). GitHub juga membaca [`CITATION.cff`](CITATION.cff), jadi tombol **Cite this repository** di sidebar repo langsung memberi format APA dan BibTeX.

Yang paling penting tetap sumber aslinya. Sebutkan juga:

- [Portal Data APBD (SIKD)](https://djpk.kemenkeu.go.id/portal/data/apbd), Direktorat Jenderal Perimbangan Keuangan, Kementerian Keuangan RI
- [Proyeksi penduduk provinsi pertengahan 2025](https://www.bps.go.id/), Badan Pusat Statistik
- [Indonesia GeoJSON & TopoJSON Maps (38 Provinces)](https://github.com/denyherianto/indonesia-geojson-topojson-maps-with-38-provinces), Deny Herianto. Lisensi: CC BY 4.0

## Lisensi

MIT. Data APBD dan penduduk bersifat publik (DJPK Kemenkeu, BPS); GeoJSON provinsi oleh Deny Herianto, CC BY 4.0.
