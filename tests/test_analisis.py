import math

import pandas as pd
import pytest

from src import analisis


def test_tabel_lebar_menghitung_rasio_dasar(apbd_mini, penduduk_mini):
    lebar = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    a = lebar[lebar["kode_bps"] == "11"].iloc[0]
    assert a["pendapatan"] == 100 and a["belanja"] == 80
    assert a["kemandirian"] == pytest.approx(40.0)
    assert a["ketergantungan"] == pytest.approx(50.0)
    assert a["porsi_modal"] == pytest.approx(20.0)
    assert a["porsi_pegawai"] == pytest.approx(50.0)
    assert a["serapan_belanja"] == pytest.approx(80.0)
    assert a["capaian_pendapatan"] == pytest.approx(100 / 110 * 100)
    assert a["belanja_per_kapita"] == pytest.approx(80 / 1_000_000)
    assert a["surplus"] == 20


def test_pembagi_nol_menghasilkan_nan_bukan_error(apbd_mini, penduduk_mini):
    lebar = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    b = lebar[lebar["kode_bps"] == "12"].iloc[0]
    assert math.isnan(b["belanja_per_kapita"])
    assert b["kemandirian"] == 0.0  # PAD tidak ada -> 0, bukan NaN
    assert b["porsi_modal"] == pytest.approx(100.0)


def test_basis_anggaran_memakai_kolom_anggaran(apbd_mini, penduduk_mini):
    lebar = analisis.tabel_lebar(apbd_mini, penduduk_mini, basis="anggaran")
    a = lebar[lebar["kode_bps"] == "11"].iloc[0]
    assert a["pendapatan"] == 110 and a["belanja"] == 100
    with pytest.raises(ValueError):
        analisis.tabel_lebar(apbd_mini, penduduk_mini, basis="perkiraan")


def test_ringkasan_nasional_menjumlahkan_semua_provinsi(apbd_mini, penduduk_mini):
    lebar = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    r = analisis.ringkasan_nasional(lebar)
    assert r["pendapatan"] == 150 and r["belanja"] == 130
    assert r["ketergantungan"] == pytest.approx(100 / 150 * 100)
    assert r["porsi_modal"] == pytest.approx(66 / 130 * 100)


def test_peringkat_mengurutkan_dan_menomori(apbd_mini, penduduk_mini):
    lebar = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    teratas = analisis.peringkat(lebar, "belanja", n=1)
    assert list(teratas["provinsi"]) == ["A"] and list(teratas["peringkat"]) == [1]
    terbawah = analisis.peringkat(lebar, "belanja", terbesar=False)
    assert list(terbawah["provinsi"]) == ["B", "A"]


def test_sankey_seimbang_dan_tanpa_tautan_nol(apbd_mini):
    s = analisis.aliran_sankey(apbd_mini, "11", 2024)
    assert "Kas Daerah" in s["label"]
    assert all(v > 0 for v in s["nilai"])
    kas = s["label"].index("Kas Daerah")
    masuk = sum(v for t, v in zip(s["tujuan"], s["nilai"]) if t == kas)
    keluar = sum(v for t, v in zip(s["sumber"], s["nilai"]) if t == kas)
    assert masuk == 100 and keluar == 80
    # rincian PAD mengalir ke simpul PAD
    pad = s["label"].index("Pendapatan Asli Daerah")
    ke_pad = sum(v for t, v in zip(s["tujuan"], s["nilai"]) if t == pad)
    assert ke_pad == 40


def test_sankey_melewati_nilai_kosong(apbd_mini):
    df = apbd_mini.copy()
    df["realisasi"] = df["realisasi"].astype("Float64")
    df.loc[df["akun"] == "Belanja Modal", "realisasi"] = pd.NA
    df.loc[df["akun"] == "Pajak Daerah", "realisasi"] = float("nan")
    s = analisis.aliran_sankey(df, "11", 2024)
    assert "Belanja Modal" not in s["label"]
    assert all(v > 0 for v in s["nilai"])


def test_pertumbuhan_tahunan():
    import pandas as pd

    df = pd.DataFrame({"kode_bps": ["11", "11", "11"], "tahun": [2022, 2023, 2024], "belanja": [100.0, 110.0, 99.0]})
    hasil = analisis.tambah_pertumbuhan(df)
    nilai = hasil["pertumbuhan_belanja"].tolist()
    assert math.isnan(nilai[0])
    assert nilai[1] == pytest.approx(10.0)
    assert nilai[2] == pytest.approx(-10.0)


def test_pertumbuhan_tahun_bolong_tidak_dianggap_setahun():
    import pandas as pd

    df = pd.DataFrame({"kode_bps": ["11", "11", "12", "12"], "tahun": [2022, 2024, 2023, 2024],
                       "belanja": [100.0, 121.0, 50.0, 55.0]})
    hasil = analisis.tambah_pertumbuhan(df).set_index(["kode_bps", "tahun"])["pertumbuhan_belanja"]
    assert math.isnan(hasil[("11", 2024)])
    assert hasil[("12", 2024)] == pytest.approx(10.0)


def test_komposisi_belanja_berjumlah_100_persen(apbd_mini, penduduk_mini):
    lebar = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    panjang = analisis.komposisi_belanja(lebar)
    total = panjang.groupby("provinsi")["porsi"].sum()
    assert total["A"] == pytest.approx(100.0)
    assert total["B"] == pytest.approx(100.0)


def test_agregat_pulau_menjumlahkan_dan_menghitung_rasio(apbd, penduduk):
    lebar = analisis.tabel_lebar(apbd, penduduk)
    th = lebar[lebar["tahun"] == 2024]
    pulau = analisis.agregat_pulau(th).set_index("pulau")
    assert len(pulau) == 7
    assert pulau["belanja"].sum() == pytest.approx(th["belanja"].sum())
    jawa = pulau.loc["Jawa"]
    assert jawa["porsi_modal"] + jawa["porsi_pegawai"] + jawa["porsi_barang"] + jawa["porsi_lainnya"] == pytest.approx(100.0)
    assert jawa["kemandirian"] > pulau.loc["Papua", "kemandirian"]


def test_agregat_pulau_tidak_membuang_pulau_kosong():
    import pandas as pd

    kolom = ["pendapatan", "belanja", "pad", "tkdd", "belanja_modal", "belanja_pegawai",
             "belanja_barang", "belanja_lainnya", "penduduk"]
    df = pd.DataFrame([[100.0] * len(kolom), [50.0] * len(kolom)], columns=kolom)
    df["pulau"] = ["Jawa", None]
    pulau = analisis.agregat_pulau(df).set_index("pulau")
    assert pulau["belanja"].sum() == pytest.approx(150.0)
    assert pulau.loc["Lainnya", "belanja"] == pytest.approx(50.0)


def test_metrik_terdaftar_ada_di_tabel(apbd, penduduk):
    lebar = analisis.tabel_lebar(apbd, penduduk)
    for kunci in analisis.METRIK:
        assert kunci in lebar.columns, kunci


def test_data_nyata_masuk_akal(apbd, penduduk):
    lebar = analisis.tabel_lebar(apbd, penduduk)
    th = lebar[lebar["tahun"] == 2024]
    assert len(th) == 38
    assert th["kemandirian"].between(0, 100).all()
    assert th["ketergantungan"].between(0, 100).all()
    assert (th["porsi_modal"] + th["porsi_pegawai"] + th["porsi_barang"] + th["porsi_lainnya"]).round(3).eq(100).all()
    # total pendapatan daerah seluruh Indonesia 2024 berada di kisaran 1,2-1,6 kuadriliun rupiah
    assert 1.2e15 < th["pendapatan"].sum() < 1.6e15
    # DKI Jakarta adalah provinsi paling mandiri secara fiskal
    assert analisis.peringkat(th, "kemandirian", n=1)["provinsi"].iloc[0] == "DKI Jakarta"


def test_peringkat_n_nol_mengembalikan_tabel_kosong(apbd_mini, penduduk_mini):
    lebar = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    assert analisis.peringkat(lebar, "belanja", n=0).empty
    assert len(analisis.peringkat(lebar, "belanja")) == 2


def test_penduduk_ganda_tidak_menggandakan_provinsi(apbd_mini, penduduk_mini):
    import pandas as pd

    ganda = pd.concat([penduduk_mini, penduduk_mini.iloc[[0]]], ignore_index=True)
    lebar = analisis.tabel_lebar(apbd_mini, ganda)
    assert len(lebar) == len(analisis.tabel_lebar(apbd_mini, penduduk_mini))
    assert not lebar.duplicated(["kode_bps", "tahun"]).any()


def test_ringkasan_nasional_per_kapita_abaikan_provinsi_tanpa_penduduk():
    lebar = pd.DataFrame({
        "pendapatan": [100.0, 100.0], "belanja": [100.0, 300.0], "pad": [10.0, 10.0], "tkdd": [80.0, 80.0],
        "belanja_modal": [20.0, 20.0], "belanja_pegawai": [30.0, 30.0], "penduduk": [10.0, float("nan")],
    })
    hasil = analisis.ringkasan_nasional(lebar)
    assert hasil["belanja"] == 400.0
    # Hanya provinsi pertama yang punya penduduk: 100 / 10, bukan 400 / 10.
    assert hasil["belanja_per_kapita"] == 10.0


def test_peringkat_nilai_sama_berbagi_nomor():
    df = pd.DataFrame({"provinsi": ["A", "B", "C", "D"], "kemandirian": [50.0, 30.0, 30.0, 10.0]})
    assert analisis.peringkat(df, "kemandirian")["peringkat"].tolist() == [1, 2, 2, 4]
    assert analisis.peringkat(df, "kemandirian", terbesar=False)["peringkat"].tolist() == [1, 2, 2, 4]


def test_pertumbuhan_basis_negatif_arahnya_benar():
    df = pd.DataFrame({"kode_bps": ["11"] * 3, "tahun": [2022, 2023, 2024], "surplus": [-10.0, -5.0, 5.0]})
    hasil = analisis.tambah_pertumbuhan(df, "surplus")["pertumbuhan_surplus"].tolist()
    assert math.isnan(hasil[0])
    assert hasil[1:] == [50.0, 200.0]


def test_agregat_pulau_per_kapita_abaikan_provinsi_tanpa_penduduk():
    nol = [0.0, 0.0, 0.0]
    lebar = pd.DataFrame({
        "pulau": ["Jawa", "Jawa", "Bali"], "pendapatan": [50.0, 70.0, 30.0], "belanja": [100.0, 300.0, 60.0],
        "pad": nol, "tkdd": [20.0, 40.0, 10.0], "belanja_modal": nol, "belanja_pegawai": nol,
        "belanja_barang": nol, "belanja_lainnya": nol, "penduduk": [10.0, float("nan"), 0.0],
    })
    hasil = analisis.agregat_pulau(lebar).set_index("pulau")
    assert hasil.loc["Jawa", "belanja"] == 400.0
    assert hasil.loc["Jawa", "belanja_per_kapita"] == 10.0
    assert hasil.loc["Jawa", "tkdd_per_kapita"] == 2.0
    assert math.isnan(hasil.loc["Bali", "belanja_per_kapita"])


def test_sankey_akun_ganda_dijumlahkan_seperti_tabel_lebar(apbd_mini):
    # Belanja Modal tercatat dua kali (16 + 4); tabel_lebar menjumlahkannya jadi 20.
    tambahan = apbd_mini[(apbd_mini["kode_bps"] == "11") & (apbd_mini["akun"] == "Belanja Modal")].copy()
    tambahan["realisasi"] = 4
    df = pd.concat([apbd_mini, tambahan], ignore_index=True)
    s = analisis.aliran_sankey(df, "11", 2024)
    kas = s["label"].index("Kas Daerah")
    modal = s["label"].index("Belanja Modal")
    nilai = [v for a, b, v in zip(s["sumber"], s["tujuan"], s["nilai"]) if a == kas and b == modal]
    assert nilai == [20.0]


def test_tabel_lebar_tanpa_baris_pendapatan_tidak_error(apbd_mini, penduduk_mini):
    hanya_belanja = apbd_mini[apbd_mini["akun"] != "Pendapatan Daerah"]
    lebar = analisis.tabel_lebar(hanya_belanja, penduduk_mini)
    assert "serapan_belanja" in lebar
    # Kolomnya tetap ada tapi kosong, supaya peta/peringkat yang memilih metrik ini tidak KeyError.
    assert lebar["capaian_pendapatan"].isna().all()
    assert analisis.peringkat(lebar, "capaian_pendapatan").empty
    assert analisis.peringkat_provinsi(lebar, "capaian_pendapatan", "11") == (None, 0)


def test_sankey_rincian_ganda_jadi_satu_tautan(apbd_mini):
    # Pajak Daerah tercatat dua kali (30 + 5): harus jadi satu tautan bernilai 35, bukan dua tautan.
    tambahan = apbd_mini[(apbd_mini["kode_bps"] == "11") & (apbd_mini["akun"] == "Pajak Daerah")].copy()
    tambahan["realisasi"] = 5
    df = pd.concat([apbd_mini, tambahan], ignore_index=True)
    s = analisis.aliran_sankey(df, "11", 2024)
    pajak = s["label"].index("Pajak Daerah")
    nilai = [v for a, v in zip(s["sumber"], s["nilai"]) if a == pajak]
    assert nilai == [35.0]


def test_peringkat_provinsi_tanpa_nilai_tidak_keyerror(apbd_mini, penduduk_mini):
    lebar = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    # Provinsi B berpenduduk 0, jadi belanja per kapitanya kosong.
    assert analisis.peringkat_provinsi(lebar, "belanja_per_kapita", "12") == (None, 1)
    assert analisis.peringkat_provinsi(lebar, "belanja_per_kapita", "11") == (1, 1)
    assert analisis.peringkat_provinsi(lebar, "belanja", "12", terbesar=False) == (1, 2)


def test_per_kapita_nasional_mengabaikan_provinsi_berpenduduk_nol(apbd_mini, penduduk_mini):
    lebar = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    # Provinsi B tercatat 0 jiwa: belanjanya (50) tidak boleh ikut pembilang tanpa penduduk di penyebut.
    assert analisis.ringkasan_nasional(lebar)["belanja_per_kapita"] == pytest.approx(80 / 1_000_000)
    pulau = analisis.agregat_pulau(lebar).set_index("pulau")
    assert pulau.loc["Sumatera", "belanja_per_kapita"] == pytest.approx(80 / 1_000_000)


def test_tabel_lebar_provinsi_kosong_tidak_hilang(apbd_mini, penduduk_mini):
    rusak = apbd_mini.copy()
    rusak.loc[rusak["kode_bps"] == "12", "provinsi"] = None
    lebar = analisis.tabel_lebar(rusak, penduduk_mini)
    assert sorted(lebar["kode_bps"]) == ["11", "12"]
    assert lebar.loc[lebar["kode_bps"] == "12", "provinsi"].iloc[0] == "Sumatera Utara"


def test_peringkat_mengabaikan_nilai_tak_hingga(apbd_mini, penduduk_mini):
    lebar = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    lebar.loc[lebar["kode_bps"] == "12", "belanja_per_kapita"] = float("inf")
    urut = analisis.peringkat(lebar, "belanja_per_kapita")
    assert urut["kode_bps"].tolist() == ["11"]
    assert analisis.peringkat_provinsi(lebar, "belanja_per_kapita", "12") == (None, 1)


def test_sankey_basis_salah_memberi_pesan_jelas(apbd_mini):
    with pytest.raises(ValueError, match="basis"):
        analisis.aliran_sankey(apbd_mini, "11", 2024, basis="perkiraan")
    # kode provinsi yang tidak ada tetap mengembalikan diagram kosong, bukan error
    assert analisis.aliran_sankey(apbd_mini, "99", 2024)["label"] == []


def test_bandingkan_dua_menentukan_yang_lebih_besar(apbd_mini, penduduk_mini):
    lebar = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    hasil = analisis.bandingkan_dua(lebar, "11", "12", ["pendapatan", "porsi_modal", "belanja_per_kapita"])
    per = hasil.set_index("metrik")
    assert per.loc["pendapatan", "a"] == 100 and per.loc["pendapatan", "b"] == 50
    assert per.loc["pendapatan", "lebih_besar"] == "A"
    assert per.loc["porsi_modal", "lebih_besar"] == "B"  # 20% vs 100%
    # penduduk B = 0 -> per kapita kosong, tidak ada pemenang
    assert per.loc["belanja_per_kapita", "lebih_besar"] == "-"


def test_bandingkan_dua_menolak_kode_atau_metrik_aneh(apbd_mini, penduduk_mini):
    lebar = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    with pytest.raises(ValueError, match="kode '99'"):
        analisis.bandingkan_dua(lebar, "11", "99")
    with pytest.raises(ValueError, match="Metrik tidak dikenal"):
        analisis.bandingkan_dua(lebar, "11", "12", ["gaji_bupati"])
    assert len(analisis.bandingkan_dua(lebar, "11", "12")) == len(analisis.METRIK)


def test_provinsi_mirip_memilih_yang_terdekat():
    th = pd.DataFrame({
        "kode_bps": ["1", "2", "3", "4"],
        "provinsi": ["P", "Q", "R", "S"],
        "belanja_per_kapita": [5.0, 5.1, 9.0, float("inf")],
        "kemandirian": [30.0, 31.0, 80.0, 30.0],
    })
    hasil = analisis.provinsi_mirip(th, "1", n=5, metrik=["belanja_per_kapita", "kemandirian"])
    assert list(hasil["provinsi"]) == ["Q", "R"]  # S dilewati karena inf
    assert hasil["jarak"].is_monotonic_increasing


def test_provinsi_mirip_kode_tidak_ada_atau_n_negatif(apbd_mini, penduduk_mini):
    lebar = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    assert analisis.provinsi_mirip(lebar, "99").empty
    th = pd.DataFrame({"kode_bps": ["1", "2"], "provinsi": ["P", "Q"], "x": [1.0, 2.0]})
    assert analisis.provinsi_mirip(th, "1", n=-1, metrik=["x"]).empty


def test_surplus_defisit_status_dan_persen():
    th = pd.DataFrame({
        "kode_bps": ["1", "2", "3", "4"], "provinsi": ["P", "Q", "R", "S"],
        "pendapatan": [100.0, 50.0, 0.0, None], "belanja": [80.0, 60.0, 0.0, 10.0],
    })
    hasil = analisis.surplus_defisit(th)
    assert list(hasil["provinsi"]) == ["P", "R", "Q"]  # S tanpa pendapatan dilewati
    assert list(hasil["status"]) == ["Surplus", "Seimbang", "Defisit"]
    assert hasil.loc[0, "persen"] == pytest.approx(20.0)
    assert hasil.loc[2, "persen"] == pytest.approx(-20.0)
    assert math.isnan(hasil.loc[1, "persen"])


def test_porsi_pajak_dalam_pad(apbd_mini, penduduk_mini):
    lebar = analisis.tabel_lebar(apbd_mini, penduduk_mini).set_index("kode_bps")
    # Provinsi A: pajak 30 dari PAD 40 -> 75%. Provinsi B tanpa PAD -> kosong, bukan inf.
    assert lebar.loc["11", "porsi_pajak"] == pytest.approx(75.0)
    assert pd.isna(lebar.loc["12", "porsi_pajak"])
    assert "porsi_pajak" in analisis.METRIK


def test_porsi_silpa_terhadap_belanja(apbd_mini, penduduk_mini):
    tambahan = pd.DataFrame([{
        "kode_bps": "11", "provinsi": "A", "tahun": 2024, "akun": "Sisa Lebih Perhitungan Anggaran Tahun Sebelumnya",
        "induk": "Penerimaan Pembiayaan Daerah", "tingkat": 3, "anggaran": 10, "realisasi": 12,
    }])
    lebar = analisis.tabel_lebar(pd.concat([apbd_mini, tambahan], ignore_index=True), penduduk_mini).set_index("kode_bps")
    # SiLPA 12 dibanding belanja 80 -> 15%; provinsi B tanpa SiLPA -> 0%.
    assert lebar.loc["11", "porsi_silpa"] == pytest.approx(15.0)
    assert lebar.loc["12", "porsi_silpa"] == pytest.approx(0.0)
    assert analisis.METRIK["porsi_silpa"].satuan == "persen"


def test_perubahan_antar_tahun_urut_kenaikan():
    lebar = pd.DataFrame({
        "kode_bps": ["11", "12", "13", "11", "12", "13"],
        "provinsi": ["A", "B", "C", "A", "B", "C"],
        "tahun": [2022, 2022, 2022, 2024, 2024, 2024],
        "belanja": [100.0, 0.0, 50.0, 150.0, 20.0, float("nan")],
    })
    hasil = analisis.perubahan_antar_tahun(lebar, "belanja", 2022, 2024)
    assert list(hasil["provinsi"]) == ["A", "B"]          # C tanpa nilai 2024 dilewati
    assert hasil.loc[0, "selisih"] == pytest.approx(50.0)
    assert hasil.loc[0, "persen"] == pytest.approx(50.0)
    assert pd.isna(hasil.loc[1, "persen"])                # dari 0 tidak punya persen


def test_perubahan_antar_tahun_metrik_tidak_dikenal():
    with pytest.raises(ValueError, match="tidak dikenal"):
        analisis.perubahan_antar_tahun(pd.DataFrame({"tahun": []}), "xyz", 2022, 2024)


def test_temuan_cepat_satu_tahun(apbd_mini, penduduk_mini):
    lebar = analisis.tabel_lebar(apbd_mini, penduduk_mini)
    kalimat = analisis.temuan_cepat(lebar)
    assert kalimat[0] == "Paling mandiri: A, 40% pendapatannya dari PAD sendiri."
    assert kalimat[1] == "Paling bergantung pada pusat: B, 100% pendapatan dari transfer."
    # Provinsi B tidak punya penduduk, jadi perbandingan per kapita butuh minimal dua provinsi -> dilewati.
    assert len(kalimat) == 2


def test_temuan_cepat_kosong():
    assert analisis.temuan_cepat(pd.DataFrame()) == []
