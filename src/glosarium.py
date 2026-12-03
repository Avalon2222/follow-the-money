"""Glosarium istilah keuangan daerah.

APA: daftar istilah yang sering muncul di aplikasi beserta penjelasan singkatnya, plus pencarian yang
tidak peka huruf besar dan aksen. MENGAPA: banyak singkatan teknis di grafik dan tabel; pembaca baru
bisa langsung mencari artinya tanpa meninggalkan aplikasi.
"""
from __future__ import annotations

import unicodedata
from collections.abc import Mapping

GLOSARIUM: dict[str, str] = {
    'APBD': (
        'Anggaran Pendapatan dan Belanja Daerah: rencana keuangan tahunan pemerintah provinsi, kabupaten, atau kota.'
    ),
    'Anggaran': (
        'Angka yang direncanakan di awal tahun.'
    ),
    'Realisasi': (
        'Angka yang benar-benar terkumpul atau dibelanjakan sampai akhir tahun.'
    ),
    'PAD': (
        'Pendapatan Asli Daerah, misalnya pajak daerah, retribusi, dan laba BUMD.'
    ),
    'TKDD': (
        'Transfer ke Daerah dan Dana Desa, uang dari pemerintah pusat (misalnya DAU, DAK, DBH).'
    ),
    'DAU': (
        'Dana Alokasi Umum, transfer pusat untuk pemerataan kemampuan keuangan antardaerah.'
    ),
    'DAK': (
        'Dana Alokasi Khusus, transfer pusat untuk kegiatan tertentu seperti sekolah atau jalan.'
    ),
    'Belanja Pegawai': (
        'Gaji, tunjangan, dan honor aparatur daerah.'
    ),
    'Belanja Modal': (
        'Belanja untuk aset yang dipakai lebih dari setahun, misalnya jalan, gedung, dan peralatan.'
    ),
    'Belanja Barang & Jasa': (
        'Belanja operasional seperti alat tulis, perjalanan dinas, dan pemeliharaan.'
    ),
    'Kemandirian fiskal': (
        'Porsi PAD terhadap total pendapatan. Semakin tinggi, semakin sedikit ketergantungan pada pusat.'
    ),
    'DJPK': (
        'Direktorat Jenderal Perimbangan Keuangan, Kementerian Keuangan; sumber data APBD di aplikasi ini.'
    ),
}


def normalkan(teks: str) -> str:
    """Huruf kecil, tanpa aksen, spasi dirapikan: "  Café " -> "cafe"."""
    teks = unicodedata.normalize("NFKD", str(teks or ""))
    teks = "".join(c for c in teks if not unicodedata.combining(c))
    return " ".join(teks.casefold().split())


def cari_istilah(kueri: str, glosarium: Mapping[str, str] | None = None) -> list[tuple[str, str]]:
    """Istilah yang cocok dengan kueri, sebagai daftar (istilah, penjelasan).

    Cocok di nama istilah didahulukan, lalu cocok di penjelasan; masing-masing urut abjad.
    Kueri kosong mengembalikan seluruh glosarium dalam urutan abjad.
    """
    glosarium = GLOSARIUM if glosarium is None else glosarium
    urut = sorted(glosarium.items(), key=lambda kv: normalkan(kv[0]))
    k = normalkan(kueri)
    if not k:
        return urut
    di_nama = [kv for kv in urut if k in normalkan(kv[0])]
    di_arti = [kv for kv in urut if k not in normalkan(kv[0]) and k in normalkan(kv[1])]
    return di_nama + di_arti
