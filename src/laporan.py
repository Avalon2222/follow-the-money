"""Laporan dan pemeriksaan kualitas tabel indikator APBD.

Fungsi murni (tanpa Streamlit) supaya mudah diuji: memeriksa kesehatan tabel indikator per provinsi, menyusun
laporan Markdown, dan membuat teks ringkas yang siap dibagikan.
"""
from __future__ import annotations

import pandas as pd

from src import analisis
from src.format import persen, rupiah


def cek_kualitas(th: pd.DataFrame) -> pd.DataFrame:
    """Pemeriksaan kualitas tabel indikator satu tahun: kolom pemeriksaan, nilai, status ("ok" / "perhatian")."""
    baris: list[tuple[str, str, str]] = []

    def catat(nama: str, nilai: int | float | str, bermasalah: bool) -> None:
        baris.append((nama, str(nilai), "perhatian" if bermasalah else "ok"))

    catat("Jumlah provinsi", len(th), len(th) == 0)
    if th.empty:
        return pd.DataFrame(baris, columns=["pemeriksaan", "nilai", "status"])

    dobel = int(th["kode_bps"].duplicated().sum())
    catat("Kode provinsi ganda", dobel, dobel > 0)

    penduduk = pd.to_numeric(th["penduduk"], errors="coerce")
    tanpa_penduduk = int((penduduk.isna() | (penduduk <= 0)).sum())
    catat("Penduduk kosong atau nol", tanpa_penduduk, tanpa_penduduk > 0)

    pendapatan = pd.to_numeric(th["pendapatan"], errors="coerce")
    belanja = pd.to_numeric(th["belanja"], errors="coerce")
    tak_wajar = int((pendapatan.isna() | (pendapatan <= 0) | belanja.isna() | (belanja <= 0)).sum())
    catat("Pendapatan atau belanja kosong/≤ 0", tak_wajar, tak_wajar > 0)

    pad = pd.to_numeric(th["pad"], errors="coerce")
    tkdd = pd.to_numeric(th["tkdd"], errors="coerce")
    komponen_lebih = int(((pad.fillna(0) + tkdd.fillna(0)) > pendapatan * 1.001).sum())
    catat("PAD + TKD melebihi pendapatan", komponen_lebih, komponen_lebih > 0)

    rincian = sum(pd.to_numeric(th[k], errors="coerce").fillna(0) for k in ["belanja_pegawai", "belanja_barang", "belanja_modal", "belanja_lainnya"])
    belanja_tak_cocok = int(((rincian - belanja).abs() > belanja.abs() * 0.001).sum())
    catat("Rincian belanja tidak sama dengan total", belanja_tak_cocok, belanja_tak_cocok > 0)

    return pd.DataFrame(baris, columns=["pemeriksaan", "nilai", "status"])


def laporan_markdown(th: pd.DataFrame, tahun: int, basis: str, n_teratas: int = 5) -> str:
    """Laporan Markdown: angka nasional, provinsi dengan belanja terbesar, dan kemandirian fiskal tertinggi."""
    baris = [f"# Follow the Money: APBD provinsi {tahun} ({basis})", ""]
    if th.empty:
        baris.append("_Tidak ada data untuk tahun ini._")
        return "\n".join(baris)
    nasional = analisis.ringkasan_nasional(th)
    baris += [
        f"- Pendapatan daerah: **{rupiah(nasional['pendapatan'])}**",
        f"- Belanja daerah: **{rupiah(nasional['belanja'])}**",
        f"- Porsi transfer pusat: **{persen(nasional['ketergantungan'])}**; kemandirian (PAD): **{persen(nasional['kemandirian'])}**",
        f"- Porsi belanja modal: **{persen(nasional['porsi_modal'])}**; belanja pegawai: **{persen(nasional['porsi_pegawai'])}**",
    ]
    for kalimat in analisis.temuan_cepat(th):
        baris.append(f"- {kalimat}")
    besar = analisis.peringkat(th, "belanja", n_teratas)
    baris += ["", "## Belanja terbesar", "", "| # | Provinsi | Belanja |", "|---|---|---|"]
    baris += [f"| {r.peringkat} | {r.provinsi} | {rupiah(r.belanja)} |" for r in besar.itertuples()]
    mandiri = analisis.peringkat(th, "kemandirian", n_teratas)
    baris += ["", "## Kemandirian fiskal tertinggi (PAD / pendapatan)", "", "| # | Provinsi | Kemandirian |", "|---|---|---|"]
    baris += [f"| {r.peringkat} | {r.provinsi} | {persen(r.kemandirian)} |" for r in mandiri.itertuples()]
    baris += ["", "_Sumber: Portal SIKD DJPK Kemenkeu dan BPS; diolah di Follow the Money._"]
    return "\n".join(baris)


def teks_bagikan(th: pd.DataFrame, tahun: int, basis: str, batas: int = 280) -> str:
    """Satu paragraf pendek (maks. `batas` karakter) yang merangkum tahun terpilih, siap ditempel ke media sosial."""
    if th.empty:
        return f"Follow the Money: belum ada data APBD provinsi untuk {tahun}."
    nasional = analisis.ringkasan_nasional(th)
    kata = "membelanjakan" if basis == "realisasi" else "merencanakan belanja"
    teks = (
        f"Follow the Money {tahun}: pemda se-Indonesia {kata} {rupiah(nasional['belanja'])}, "
        f"{persen(nasional['ketergantungan'], 0)} pendapatannya dari transfer pusat dan hanya "
        f"{persen(nasional['porsi_modal'], 0)} belanja untuk modal. #APBD #OpenData"
    )
    if len(teks) > batas:
        teks = teks[: batas - 1].rstrip() + "…"
    return teks


KETERANGAN_KOLOM = {
    "kode_bps": "Kode provinsi BPS", "provinsi": "Nama provinsi", "pulau": "Kelompok pulau", "tahun": "Tahun anggaran",
    "penduduk": "Jumlah penduduk (BPS)", "pendapatan": "Total pendapatan daerah (Rp)",
    "pad": "Pendapatan Asli Daerah (Rp)", "tkdd": "Transfer ke Daerah (Rp)",
    "belanja": "Total belanja daerah (Rp)", "belanja_pegawai": "Belanja pegawai (Rp)",
    "belanja_barang": "Belanja barang dan jasa (Rp)", "belanja_modal": "Belanja modal (Rp)",
    "belanja_lainnya": "Belanja lainnya (Rp)", "belanja_per_kapita": "Belanja per penduduk (Rp)",
    "kemandirian": "PAD / pendapatan (%)", "ketergantungan": "TKD / pendapatan (%)",
    "porsi_modal": "Belanja modal / belanja (%)", "porsi_pegawai": "Belanja pegawai / belanja (%)",
    "serapan_belanja": "Realisasi / anggaran belanja (%)", "capaian_pendapatan": "Realisasi / anggaran pendapatan (%)",
    "surplus": "Pendapatan dikurangi belanja (Rp)",
}


def kamus_kolom(df: pd.DataFrame, keterangan: dict[str, str] | None = None) -> pd.DataFrame:
    """Kamus kolom otomatis: nama, tipe data, persentase terisi, contoh nilai, dan keterangan."""
    keterangan = KETERANGAN_KOLOM if keterangan is None else keterangan
    baris = []
    for kolom in df.columns:
        seri = df[kolom]
        terisi = seri.notna() & ~seri.astype(str).str.strip().eq("")
        contoh = seri[terisi]
        baris.append({
            "kolom": kolom,
            "tipe": str(seri.dtype),
            "terisi_persen": round(float(terisi.mean() * 100), 1) if len(seri) else 0.0,
            "contoh": str(contoh.iloc[0]) if len(contoh) else "",
            "keterangan": keterangan.get(kolom, ""),
        })
    return pd.DataFrame(baris, columns=["kolom", "tipe", "terisi_persen", "contoh", "keterangan"])
