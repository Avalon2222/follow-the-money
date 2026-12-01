"""Perhitungan indikator fiskal per provinsi dari tabel APBD rapi."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from src.skema import NAMA_PROVINSI, PULAU, label

# Akun yang diangkat menjadi kolom pada tabel lebar
AKUN_KOLOM: dict[str, str] = {
    "Pendapatan Daerah": "pendapatan",
    "PAD": "pad",
    "TKDD": "tkdd",
    "Pendapatan Lainnya": "pendapatan_lainnya",
    "Pajak Daerah": "pajak",
    "Belanja Daerah": "belanja",
    "Belanja Pegawai": "belanja_pegawai",
    "Belanja Barang dan Jasa": "belanja_barang",
    "Belanja Modal": "belanja_modal",
    "Belanja Lainnya": "belanja_lainnya",
    "Sisa Lebih Perhitungan Anggaran Tahun Sebelumnya": "silpa",
}


@dataclass(frozen=True)
class Metrik:
    kunci: str
    nama: str
    satuan: str  # "rupiah" | "persen" | "rupiah_per_orang"
    keterangan: str
    skema_warna: str = "YlGnBu"


METRIK: dict[str, Metrik] = {
    m.kunci: m
    for m in [
        Metrik("belanja", "Total Belanja Daerah", "rupiah",
               "Seluruh belanja pemda (provinsi + kabupaten/kota) di provinsi tersebut.", "YlGnBu"),
        Metrik("pendapatan", "Total Pendapatan Daerah", "rupiah",
               "PAD + transfer dari pusat + pendapatan lainnya.", "YlGnBu"),
        Metrik("tkdd", "Transfer dari Pusat (TKD)", "rupiah",
               "Dana yang dikirim APBN ke daerah: DAU, DBH, DAK, Dana Desa, Otsus, dan lain-lain.", "PuBu"),
        Metrik("pad", "Pendapatan Asli Daerah", "rupiah",
               "Pajak daerah, retribusi, hasil BUMD, dan lain-lain PAD.", "BuGn"),
        Metrik("belanja_per_kapita", "Belanja per Penduduk", "rupiah_per_orang",
               "Total belanja daerah dibagi jumlah penduduk.", "YlOrRd"),
        Metrik("tkdd_per_kapita", "Transfer Pusat per Penduduk", "rupiah_per_orang",
               "Transfer dari pusat dibagi jumlah penduduk.", "PuRd"),
        Metrik("kemandirian", "Kemandirian Fiskal (PAD / Pendapatan)", "persen",
               "Semakin tinggi, semakin sedikit daerah bergantung pada kiriman pusat.", "Greens"),
        Metrik("ketergantungan", "Ketergantungan pada Pusat (TKD / Pendapatan)", "persen",
               "Porsi pendapatan yang berasal dari transfer pusat.", "Oranges"),
        Metrik("porsi_modal", "Porsi Belanja Modal", "persen",
               "Bagian belanja untuk aset jangka panjang: jalan, gedung, irigasi, alat.", "Blues"),
        Metrik("porsi_pegawai", "Porsi Belanja Pegawai", "persen",
               "Bagian belanja untuk gaji dan tunjangan aparatur.", "Reds"),
        Metrik("porsi_pajak", "Porsi Pajak dalam PAD", "persen",
               "Bagian PAD yang berasal dari pajak daerah (kendaraan, BBM, rokok, dan lain-lain).", "PuBuGn"),
        Metrik("porsi_silpa", "SiLPA terhadap Belanja", "persen",
               "Sisa anggaran tahun lalu yang terbawa, dibanding belanja tahun ini. Tinggi = banyak dana mengendap.",
               "OrRd"),
        Metrik("serapan_belanja", "Serapan Belanja (Realisasi / Anggaran)", "persen",
               "Seberapa besar anggaran belanja benar-benar terpakai.", "Purples"),
        Metrik("capaian_pendapatan", "Capaian Pendapatan (Realisasi / Target)", "persen",
               "Realisasi pendapatan dibanding target di APBD.", "GnBu"),
    ]
}


def tabel_lebar(apbd: pd.DataFrame, penduduk: pd.DataFrame, basis: str = "realisasi") -> pd.DataFrame:
    """Satu baris per (provinsi, tahun) dengan kolom indikator.

    basis: "realisasi" (default) atau "anggaran" untuk nilai pokok. Rasio
    serapan/capaian selalu memakai keduanya.
    """
    if basis not in ("realisasi", "anggaran"):
        raise ValueError("basis harus 'realisasi' atau 'anggaran'")
    inti = apbd[apbd["akun"].isin(AKUN_KOLOM)].copy()
    inti["kolom"] = inti["akun"].map(AKUN_KOLOM)
    # pivot_table membuang baris yang nama provinsinya kosong, sehingga provinsi itu hilang diam-diam
    # dari tabel; isi dari kode BPS supaya angkanya tetap terhitung.
    provinsi = inti["provinsi"].astype("object").where(inti["provinsi"].notna() & (inti["provinsi"].astype(str).str.strip() != ""))
    inti["provinsi"] = provinsi.fillna(inti["kode_bps"].map(NAMA_PROVINSI)).fillna(inti["kode_bps"])
    lebar = inti.pivot_table(index=["kode_bps", "provinsi", "tahun"], columns="kolom",
                             values=basis, aggfunc="sum").reset_index()
    for kolom in AKUN_KOLOM.values():
        if kolom not in lebar:
            lebar[kolom] = 0.0
    lebar = lebar.fillna(0.0)

    # pasangan anggaran vs realisasi untuk rasio serapan
    pasang = apbd[apbd["akun"].isin(["Belanja Daerah", "Pendapatan Daerah"])]
    pasang = pasang.pivot_table(index=["kode_bps", "tahun"], columns="akun",
                                values=["anggaran", "realisasi"], aggfunc="sum")
    pasang.columns = [f"{a}_{'belanja' if b == 'Belanja Daerah' else 'pendapatan'}" for a, b in pasang.columns]
    lebar = lebar.merge(pasang.reset_index(), on=["kode_bps", "tahun"], how="left")

    # Baris penduduk ganda akan menggandakan provinsi saat merge (dan total nasional ikut dobel).
    pend = penduduk.drop_duplicates("kode_bps", keep="last")[["kode_bps", "penduduk_2025", "luas_km2"]]
    lebar = lebar.merge(pend, on="kode_bps", how="left")
    lebar = lebar.rename(columns={"penduduk_2025": "penduduk"})
    lebar["pulau"] = lebar["kode_bps"].map(PULAU)
    return tambah_rasio(lebar)


def tambah_rasio(lebar: pd.DataFrame) -> pd.DataFrame:
    """Menambahkan kolom rasio turunan; aman terhadap pembagi nol."""
    df = lebar.copy()

    def bagi(a: str, b: str, kali: float = 1.0) -> pd.Series:
        pembagi = df[b].where(df[b] != 0)
        return (df[a] / pembagi * kali).astype(float)

    df["belanja_per_kapita"] = bagi("belanja", "penduduk")
    df["pendapatan_per_kapita"] = bagi("pendapatan", "penduduk")
    df["tkdd_per_kapita"] = bagi("tkdd", "penduduk")
    df["kemandirian"] = bagi("pad", "pendapatan", 100)
    df["ketergantungan"] = bagi("tkdd", "pendapatan", 100)
    df["porsi_modal"] = bagi("belanja_modal", "belanja", 100)
    df["porsi_pegawai"] = bagi("belanja_pegawai", "belanja", 100)
    df["porsi_barang"] = bagi("belanja_barang", "belanja", 100)
    df["porsi_lainnya"] = bagi("belanja_lainnya", "belanja", 100)
    # Tabel agregat (mis. per pulau) bisa tidak membawa kolom pajak; rasio dibiarkan kosong, bukan KeyError.
    df["porsi_silpa"] = bagi("silpa", "belanja", 100) if {"silpa", "belanja"} <= set(df.columns) else float("nan")
    df["porsi_pajak"] = bagi("pajak", "pad", 100) if {"pajak", "pad"} <= set(df.columns) else float("nan")
    # Tiap pasangan dicek sendiri: data yang hanya punya baris belanja (tanpa pendapatan) tidak boleh KeyError.
    # Kolom rasionya tetap dibuat (kosong) supaya metrik di METRIK selalu ada: peta dan peringkat
    # memilih kolom menurut nama dan dulu KeyError kalau salah satu pasangan tidak ada di data.
    if {"realisasi_belanja", "anggaran_belanja"} <= set(df.columns):
        df["serapan_belanja"] = bagi("realisasi_belanja", "anggaran_belanja", 100)
    else:
        df["serapan_belanja"] = float("nan")
    if {"realisasi_pendapatan", "anggaran_pendapatan"} <= set(df.columns):
        df["capaian_pendapatan"] = bagi("realisasi_pendapatan", "anggaran_pendapatan", 100)
    else:
        df["capaian_pendapatan"] = float("nan")
    df["surplus"] = df["pendapatan"] - df["belanja"]
    return df


def tambah_pertumbuhan(lebar: pd.DataFrame, kolom: str = "belanja") -> pd.DataFrame:
    """Pertumbuhan tahunan (%) kolom tertentu per provinsi.

    Hanya dihitung bila baris sebelumnya memang tahun tepat sebelumnya. Kalau ada
    tahun yang bolong (misalnya 2022 lalu 2024), hasilnya NaN, bukan pertumbuhan
    dua tahun yang tampil seolah-olah setahun.
    """
    df = lebar.sort_values(["kode_bps", "tahun"]).copy()
    grup = df.groupby("kode_bps")
    sebelumnya = grup[kolom].shift(1)
    tahun_lalu = grup["tahun"].shift(1)
    sebelumnya = sebelumnya.where((sebelumnya != 0) & (df["tahun"] - tahun_lalu == 1))
    # Dibagi nilai mutlak agar arahnya benar saat basisnya negatif (mis. surplus -10 -> -5 = naik 50%).
    df[f"pertumbuhan_{kolom}"] = (df[kolom] - sebelumnya) / sebelumnya.abs() * 100
    return df


def ringkasan_nasional(lebar_tahun: pd.DataFrame) -> dict[str, float]:
    """Agregat seluruh provinsi untuk satu tahun."""
    total = lebar_tahun[["pendapatan", "belanja", "pad", "tkdd", "belanja_modal", "belanja_pegawai", "penduduk"]].sum()
    # Provinsi tanpa data penduduk tidak boleh ikut menyumbang belanja ke pembilang per kapita,
    # karena penduduknya tidak ada di penyebut (hasilnya jadi terlalu besar).
    # Penduduk 0 (data rusak) juga tidak dihitung, sama seperti tambah_rasio yang menganggapnya kosong.
    berpenduduk = lebar_tahun[lebar_tahun["penduduk"] > 0]
    belanja_berpenduduk = berpenduduk["belanja"].sum()
    return {
        "pendapatan": float(total["pendapatan"]),
        "belanja": float(total["belanja"]),
        "pad": float(total["pad"]),
        "tkdd": float(total["tkdd"]),
        "ketergantungan": float(total["tkdd"] / total["pendapatan"] * 100) if total["pendapatan"] else float("nan"),
        "kemandirian": float(total["pad"] / total["pendapatan"] * 100) if total["pendapatan"] else float("nan"),
        "porsi_modal": float(total["belanja_modal"] / total["belanja"] * 100) if total["belanja"] else float("nan"),
        "porsi_pegawai": float(total["belanja_pegawai"] / total["belanja"] * 100) if total["belanja"] else float("nan"),
        "belanja_per_kapita": float(belanja_berpenduduk / total["penduduk"]) if total["penduduk"] else float("nan"),
    }


def peringkat(lebar_tahun: pd.DataFrame, metrik: str, n: int | None = None, terbesar: bool = True) -> pd.DataFrame:
    """Mengurutkan provinsi menurut sebuah metrik dan memberi nomor peringkat."""
    # Nilai tak hingga (hasil bagi data rusak) bukan juara; peta pun menganggapnya "tidak ada data".
    nilai = pd.to_numeric(lebar_tahun[metrik], errors="coerce").replace([float("inf"), float("-inf")], float("nan"))
    df = lebar_tahun.assign(**{metrik: nilai}).dropna(subset=[metrik])
    df = df.sort_values(metrik, ascending=not terbesar, kind="stable").copy()
    # Nilai yang sama berbagi peringkat (1, 2, 2, 4), tidak bergantung urutan baris.
    df["peringkat"] = df[metrik].rank(method="min", ascending=not terbesar).astype(int)
    # n=0 berarti nol baris, bukan semua; hanya None yang berarti tanpa batas.
    return df if n is None else df.head(max(n, 0))


def peringkat_provinsi(lebar_tahun: pd.DataFrame, metrik: str, kode_bps: str, terbesar: bool = True) -> tuple[int | None, int]:
    """(peringkat, jumlah provinsi yang punya nilai) untuk satu provinsi.

    Peringkat None bila nilai provinsi itu kosong (mis. tanpa data penduduk), alih-alih KeyError
    karena provinsinya dibuang oleh `peringkat`.
    """
    urut = peringkat(lebar_tahun, metrik, terbesar=terbesar)
    cocok = urut.loc[urut["kode_bps"] == kode_bps, "peringkat"]
    return (int(cocok.iloc[0]) if len(cocok) else None), len(urut)


def aliran_sankey(apbd: pd.DataFrame, kode_bps: str, tahun: int, basis: str = "realisasi") -> dict:
    """Simpul dan tautan untuk diagram Sankey: sumber pendapatan -> kas daerah -> jenis belanja.

    Mengembalikan dict {"label": [...], "sumber": [...], "tujuan": [...], "nilai": [...]}.
    """
    # Samakan dengan tabel_lebar: basis salah diberi pesan jelas, bukan KeyError kolom.
    if basis not in ("realisasi", "anggaran"):
        raise ValueError("basis harus 'realisasi' atau 'anggaran'")
    df = apbd[(apbd["kode_bps"] == kode_bps) & (apbd["tahun"] == tahun)]
    # Dijumlahkan seperti pivot di tabel_lebar; dict(zip()) diam-diam hanya menyimpan baris terakhir.
    nilai = df.groupby("akun")[basis].sum(min_count=1).to_dict()
    kas = "Kas Daerah"
    label_simpul: list[str] = []
    indeks: dict[str, int] = {}

    def simpul(nama: str) -> int:
        if nama not in indeks:
            indeks[nama] = len(label_simpul)
            label_simpul.append(nama)
        return indeks[nama]

    sumber, tujuan, jumlah = [], [], []

    def tautan(a: str, b: str, v: float) -> None:
        # pd.isna dulu: `pd.NA and ...` melempar TypeError, NaN juga harus dilewati.
        if not pd.isna(v) and v > 0:
            sumber.append(simpul(a))
            tujuan.append(simpul(b))
            jumlah.append(float(v))

    # pendapatan: rincian -> jenis -> kas
    def rincian(induk: str) -> pd.Series:
        # Rincian yang tercatat dua kali dijumlahkan jadi satu tautan, sama seperti nilai per jenis.
        baris = df[(df["induk"] == induk) & (df["tingkat"] == 3)]
        return baris.groupby("akun", sort=False)[basis].sum(min_count=1)

    for jenis in ("PAD", "TKDD", "Pendapatan Lainnya"):
        for akun, v in rincian(jenis).items():
            tautan(label(akun), label(jenis), v)
        tautan(label(jenis), kas, nilai.get(jenis, 0))

    # belanja: kas -> jenis -> rincian (untuk belanja lainnya)
    for jenis in ("Belanja Pegawai", "Belanja Barang dan Jasa", "Belanja Modal", "Belanja Lainnya"):
        tautan(kas, jenis, nilai.get(jenis, 0))
    for akun, v in rincian("Belanja Lainnya").items():
        tautan("Belanja Lainnya", label(akun), v)

    return {"label": label_simpul, "sumber": sumber, "tujuan": tujuan, "nilai": jumlah}


def komposisi_belanja(lebar_tahun: pd.DataFrame) -> pd.DataFrame:
    """Tabel panjang porsi belanja (%) per jenis untuk grafik batang bertumpuk."""
    kolom = {
        "porsi_pegawai": "Pegawai",
        "porsi_barang": "Barang & Jasa",
        "porsi_modal": "Modal",
        "porsi_lainnya": "Lainnya (bagi hasil, bankeu, hibah, bansos)",
    }
    panjang = lebar_tahun.melt(id_vars=["kode_bps", "provinsi", "pulau"], value_vars=list(kolom),
                               var_name="jenis", value_name="porsi")
    panjang["jenis"] = panjang["jenis"].map(kolom)
    return panjang


def agregat_pulau(lebar_tahun: pd.DataFrame) -> pd.DataFrame:
    """Jumlah pendapatan, belanja, TKD, dan penduduk per pulau besar beserta rasionya."""
    kolom = ["pendapatan", "belanja", "pad", "tkdd", "belanja_modal", "belanja_pegawai",
             "belanja_barang", "belanja_lainnya", "penduduk"]
    # Provinsi yang belum terpetakan ke pulau tetap dihitung, jangan sampai
    # hilang diam-diam karena groupby membuang NaN.
    df = lebar_tahun.assign(pulau=lebar_tahun["pulau"].fillna("Lainnya"))
    g = df.groupby("pulau", as_index=False)[kolom].sum()
    hasil = tambah_rasio(g)
    # Per kapita hanya dari provinsi yang punya data penduduk, sama seperti ringkasan_nasional.
    berpenduduk = df[df["penduduk"] > 0].groupby("pulau")[["belanja", "pendapatan", "tkdd"]].sum()
    penduduk = hasil["penduduk"].where(hasil["penduduk"] != 0)
    for k in ["belanja", "pendapatan", "tkdd"]:
        hasil[f"{k}_per_kapita"] = (hasil["pulau"].map(berpenduduk[k]) / penduduk).astype(float)
    return hasil


def bandingkan_dua(lebar_tahun: pd.DataFrame, kode_a: str, kode_b: str, metrik: list[str] | None = None) -> pd.DataFrame:
    """Tabel head-to-head dua provinsi: satu baris per metrik dengan nilai A, nilai B, dan siapa yang lebih besar.

    Kode provinsi yang tidak ada di tahun itu ditolak dengan pesan jelas; nilai kosong/inf tidak punya pemenang.
    """
    metrik = list(METRIK) if metrik is None else metrik
    tak_dikenal = [m for m in metrik if m not in METRIK]
    if tak_dikenal:
        raise ValueError(f"Metrik tidak dikenal: {', '.join(tak_dikenal)}")
    baris = {}
    for kode in (kode_a, kode_b):
        cocok = lebar_tahun[lebar_tahun["kode_bps"] == kode]
        if cocok.empty:
            raise ValueError(f"Provinsi dengan kode {kode!r} tidak ada di data tahun ini")
        baris[kode] = cocok.iloc[0]
    hasil = []
    for m in metrik:
        a = pd.to_numeric(pd.Series([baris[kode_a].get(m)]), errors="coerce").iloc[0]
        b = pd.to_numeric(pd.Series([baris[kode_b].get(m)]), errors="coerce").iloc[0]
        sah = pd.notna(a) and pd.notna(b) and abs(a) != float("inf") and abs(b) != float("inf")
        lebih = (baris[kode_a]["provinsi"] if a > b else baris[kode_b]["provinsi"] if b > a else "Sama") if sah else "-"
        hasil.append({"metrik": m, "nama": METRIK[m].nama, "satuan": METRIK[m].satuan, "a": a, "b": b, "lebih_besar": lebih})
    return pd.DataFrame(hasil)


METRIK_KEMIRIPAN = ["belanja_per_kapita", "kemandirian", "porsi_modal", "porsi_pegawai"]


def provinsi_mirip(lebar_tahun: pd.DataFrame, kode_bps: str, n: int = 3, metrik: list[str] | None = None) -> pd.DataFrame:
    """Provinsi dengan profil fiskal paling mirip: jarak Euclid pada metrik yang dibakukan (z-score).

    Provinsi yang salah satu metriknya kosong/inf dilewati. Kode yang tidak ada atau tanpa nilai lengkap
    menghasilkan tabel kosong. Kolom ``jarak``: makin kecil makin mirip.
    """
    metrik = METRIK_KEMIRIPAN if metrik is None else metrik
    nilai = lebar_tahun[metrik].apply(pd.to_numeric, errors="coerce").replace([float("inf"), float("-inf")], float("nan"))
    lengkap = lebar_tahun[nilai.notna().all(axis=1)]
    nilai = nilai.loc[lengkap.index]
    kolom = ["kode_bps", "provinsi", "jarak", *metrik]
    if kode_bps not in set(lengkap["kode_bps"]) or len(lengkap) < 2:
        return pd.DataFrame(columns=kolom)
    std = nilai.std(ddof=0).replace(0, 1)
    z = (nilai - nilai.mean()) / std
    pusat = z[lengkap["kode_bps"] == kode_bps].iloc[0]
    jarak = ((z - pusat) ** 2).sum(axis=1) ** 0.5
    hasil = lengkap.assign(jarak=jarak)[lengkap["kode_bps"] != kode_bps]
    hasil = hasil.sort_values(["jarak", "provinsi"], kind="mergesort")
    return hasil.head(max(n, 0))[kolom].reset_index(drop=True)


def surplus_defisit(lebar_tahun: pd.DataFrame) -> pd.DataFrame:
    """Selisih pendapatan - belanja per provinsi beserta persennya terhadap pendapatan dan statusnya.

    Status "Surplus" (> 0), "Defisit" (< 0), atau "Seimbang"; persen kosong bila pendapatan 0.
    Urut dari surplus terbesar ke defisit terdalam.
    """
    pendapatan = pd.to_numeric(lebar_tahun["pendapatan"], errors="coerce")
    selisih = pendapatan - pd.to_numeric(lebar_tahun["belanja"], errors="coerce")
    hasil = lebar_tahun[["kode_bps", "provinsi"]].assign(
        surplus=selisih,
        persen=(selisih / pendapatan.where(pendapatan != 0) * 100).astype(float),
    ).dropna(subset=["surplus"])
    hasil["status"] = hasil["surplus"].map(lambda v: "Surplus" if v > 0 else "Defisit" if v < 0 else "Seimbang")
    return hasil.sort_values(["surplus", "provinsi"], ascending=[False, True], kind="mergesort").reset_index(drop=True)


def perubahan_antar_tahun(lebar: pd.DataFrame, metrik: str, tahun_awal: int, tahun_akhir: int) -> pd.DataFrame:
    """Perubahan sebuah metrik per provinsi dari ``tahun_awal`` ke ``tahun_akhir``, urut dari kenaikan terbesar.

    Kolom: provinsi, nilai_awal, nilai_akhir, selisih, persen. Provinsi yang tidak punya nilai di salah satu
    tahun dilewati; persen kosong bila nilai awal 0. Untuk metrik persen, ``selisih`` berarti poin persen.
    """
    if metrik not in lebar.columns:
        raise ValueError(f"Metrik tidak dikenal: {metrik!r}")
    nilai = pd.to_numeric(lebar[metrik], errors="coerce").replace([float("inf"), float("-inf")], float("nan"))
    kerja = lebar.assign(_nilai=nilai)
    awal = kerja[kerja["tahun"] == tahun_awal].drop_duplicates("kode_bps", keep="last").set_index("kode_bps")
    akhir = kerja[kerja["tahun"] == tahun_akhir].drop_duplicates("kode_bps", keep="last").set_index("kode_bps")
    hasil = pd.DataFrame({
        "provinsi": akhir["provinsi"],
        "nilai_awal": awal["_nilai"],
        "nilai_akhir": akhir["_nilai"],
    }).dropna(subset=["nilai_awal", "nilai_akhir"])
    hasil["selisih"] = hasil["nilai_akhir"] - hasil["nilai_awal"]
    hasil["persen"] = (hasil["selisih"] / hasil["nilai_awal"].where(hasil["nilai_awal"] != 0).abs() * 100).astype(float)
    hasil = hasil.sort_values(["selisih", "provinsi"], ascending=[False, True], kind="mergesort")
    return hasil.rename_axis("kode_bps").reset_index()


def temuan_cepat(lebar_tahun: pd.DataFrame) -> list[str]:
    """Kalimat temuan singkat untuk satu tahun: provinsi paling mandiri, paling bergantung, belanja per penduduk.

    Memakai `peringkat`, jadi nilai kosong/inf dilewati. Data kosong menghasilkan list kosong.
    """
    if lebar_tahun.empty:
        return []
    kalimat = []
    mandiri = peringkat(lebar_tahun, "kemandirian", n=1)
    if len(mandiri):
        r = mandiri.iloc[0]
        kalimat.append(f"Paling mandiri: {r['provinsi']}, {r['kemandirian']:.0f}% pendapatannya dari PAD sendiri.")
    gantung = peringkat(lebar_tahun, "ketergantungan", n=1)
    if len(gantung):
        r = gantung.iloc[0]
        kalimat.append(f"Paling bergantung pada pusat: {r['provinsi']}, {r['ketergantungan']:.0f}% pendapatan dari transfer.")
    per_kapita = peringkat(lebar_tahun, "belanja_per_kapita")
    if len(per_kapita) >= 2:
        atas, bawah = per_kapita.iloc[0], per_kapita.iloc[-1]
        kali = atas["belanja_per_kapita"] / bawah["belanja_per_kapita"] if bawah["belanja_per_kapita"] else float("nan")
        if pd.notna(kali):
            kalimat.append(f"Belanja per penduduk di {atas['provinsi']} {kali:.1f} kali lipat {bawah['provinsi']}.")
    return kalimat
