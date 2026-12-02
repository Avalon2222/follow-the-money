"""Tes src/laporan.py: cek kualitas, laporan Markdown, teks bagikan, kamus kolom."""
from __future__ import annotations

import pandas as pd

from src import analisis, laporan


def _idx(hasil: pd.DataFrame) -> pd.DataFrame:
    return hasil.set_index("pemeriksaan")


def test_cek_kualitas_menandai_penduduk_nol(apbd_mini, penduduk_mini):
    th = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    hasil = _idx(laporan.cek_kualitas(th))
    assert hasil.loc["Jumlah provinsi", "nilai"] == "2"
    assert hasil.loc["Kode provinsi ganda", "status"] == "ok"
    assert hasil.loc["Penduduk kosong atau nol", "nilai"] == "1"  # provinsi B berpenduduk 0
    assert hasil.loc["PAD + TKD melebihi pendapatan", "status"] == "ok"
    assert hasil.loc["Rincian belanja tidak sama dengan total", "status"] == "ok"


def test_cek_kualitas_menangkap_masalah(apbd_mini, penduduk_mini):
    th = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    th.loc[th.index[1], "kode_bps"] = th.loc[th.index[0], "kode_bps"]
    th.loc[th.index[0], "pad"] = th.loc[th.index[0], "pendapatan"]  # PAD + TKD > pendapatan
    th.loc[th.index[0], "belanja_modal"] += 100
    th.loc[th.index[1], "belanja"] = 0
    hasil = _idx(laporan.cek_kualitas(th))
    assert hasil.loc["Kode provinsi ganda", "nilai"] == "1"
    assert hasil.loc["PAD + TKD melebihi pendapatan", "nilai"] == "1"
    assert hasil.loc["Rincian belanja tidak sama dengan total", "status"] == "perhatian"
    assert hasil.loc["Pendapatan atau belanja kosong/≤ 0", "nilai"] == "1"


def test_cek_kualitas_kosong(apbd_mini, penduduk_mini):
    th = analisis.tabel_lebar(apbd_mini, penduduk_mini).iloc[0:0]
    hasil = laporan.cek_kualitas(th)
    assert len(hasil) == 1 and hasil.iloc[0]["status"] == "perhatian"


def test_laporan_markdown_lengkap(apbd_mini, penduduk_mini):
    th = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    teks = laporan.laporan_markdown(th, 2024, "realisasi")
    assert teks.startswith("# Follow the Money: APBD provinsi 2024 (realisasi)")
    assert "Pendapatan daerah: **" in teks and "## Belanja terbesar" in teks
    assert "| 1 | A |" in teks  # provinsi A belanja 80 > B
    assert "## Kemandirian fiskal tertinggi" in teks


def test_laporan_markdown_kosong(apbd_mini, penduduk_mini):
    th = analisis.tabel_lebar(apbd_mini, penduduk_mini).iloc[0:0]
    assert "Tidak ada data" in laporan.laporan_markdown(th, 2020, "anggaran")


def test_teks_bagikan_lengkap_dan_dipotong(apbd_mini, penduduk_mini):
    th = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    teks = laporan.teks_bagikan(th, 2024, "realisasi")
    assert teks.startswith("Follow the Money 2024: pemda se-Indonesia membelanjakan Rp ")
    assert "pendapatannya dari transfer pusat" in teks and teks.endswith("#APBD #OpenData")
    assert "merencanakan belanja" in laporan.teks_bagikan(th, 2024, "anggaran")
    pendek = laporan.teks_bagikan(th, 2024, "realisasi", batas=30)
    assert len(pendek) <= 30 and pendek.endswith("…")


def test_teks_bagikan_kosong(apbd_mini, penduduk_mini):
    th = analisis.tabel_lebar(apbd_mini, penduduk_mini).iloc[0:0]
    assert "belum ada data APBD provinsi untuk 2019" in laporan.teks_bagikan(th, 2019, "realisasi")


def test_kamus_kolom_terisi_contoh_keterangan(apbd_mini, penduduk_mini):
    th = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    kamus = laporan.kamus_kolom(th).set_index("kolom")
    assert kamus.loc["provinsi", "contoh"] == "A"
    assert kamus.loc["belanja_per_kapita", "terisi_persen"] == 50.0  # provinsi B penduduk 0 -> kosong
    assert kamus.loc["kemandirian", "keterangan"] == "PAD / pendapatan (%)"


def test_kamus_kolom_kosong_dan_kustom():
    kamus = laporan.kamus_kolom(pd.DataFrame(columns=["x"]), {"x": "uji"})
    assert kamus.iloc[0].to_dict() == {"kolom": "x", "tipe": "object", "terisi_persen": 0.0, "contoh": "", "keterangan": "uji"}
