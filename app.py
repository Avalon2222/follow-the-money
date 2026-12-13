"""Follow the Money: ke mana uang daerah mengalir?

Dashboard Streamlit untuk menelusuri APBD 38 provinsi (agregat pemprov + kabupaten/kota)
dari data publik DJPK Kementerian Keuangan.
"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium

from src import (
    aksesibel, analisis, cuplikan, dua_periode, glosarium, kamus_data, kesegaran, klasemen, laporan, muat_data, mulai_cepat,
    panduan, pencarian, peta, sitasi, tautan,
)
from src.format import angka_id, orang, persen, rupiah
from src.skema import label

st.set_page_config(page_title="Follow the Money", page_icon="💸", layout="wide")

WARNA_PULAU = {
    "Sumatera": "#1b9e77", "Jawa": "#d95f02", "Bali & Nusa Tenggara": "#7570b3", "Kalimantan": "#e7298a",
    "Sulawesi": "#66a61e", "Maluku": "#e6ab02", "Papua": "#a6761d",
}
WARNA_BELANJA = {
    "Pegawai": "#d62728", "Barang & Jasa": "#ff7f0e", "Modal": "#1f77b4",
    "Lainnya (bagi hasil, bankeu, hibah, bansos)": "#7f7f7f",
}


# ---------------------------------------------------------------- data
@st.cache_data(show_spinner="Memuat semua berkas data…")
def muat_tabel_pencarian():
    """Semua berkas tabel di data/ sebagai teks, dimuat sekali untuk kotak 🔍 Cari di semua data."""
    return pencarian.muat_semua()


@st.cache_data(show_spinner="Memuat berkas data berwaktu…")
def muat_tabel_periode():
    """Berkas data yang punya kolom waktu, dimuat sekali untuk 📆 Bandingkan dua periode."""
    return dua_periode.muat_berkas_waktu()

@st.cache_data(show_spinner="Memuat berkas data berkategori…")
def muat_tabel_klasemen():
    """Berkas data yang punya kolom kategori, dimuat sekali untuk 🏆 Klasemen."""
    return klasemen.muat_berkas_kategori()


@st.cache_data(show_spinner="Menyusun kamus data…")
def muat_kamus_data():
    """Ringkasan setiap kolom di semua berkas data, dibuat sekali untuk 📒 Kamus data."""
    return kamus_data.buat_kamus()


@st.cache_data(show_spinner=False)
def muat_semua():
    apbd = muat_data.muat_apbd()
    penduduk = muat_data.muat_penduduk()
    geojson = muat_data.muat_geojson()
    return apbd, penduduk, geojson


@st.cache_data(show_spinner=False)
def tabel(basis: str) -> pd.DataFrame:
    apbd, penduduk, _ = muat_semua()
    return analisis.tabel_lebar(apbd, penduduk, basis=basis)


def nilai_terformat(nilai: float, satuan: str) -> str:
    return peta.format_nilai(nilai, satuan)


def grafik_rapi(fig: go.Figure, tinggi: int = 420) -> go.Figure:
    fig.update_layout(height=tinggi, margin=dict(l=10, r=10, t=40, b=10), legend_title_text="",
                      plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    return fig


apbd, penduduk, geojson = muat_semua()
TAHUN_TERSEDIA = sorted(apbd["tahun"].unique())

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    # APA: nilai awal filter bisa datang dari URL, dibaca sekali per sesi. MENGAPA: tautan yang dibagikan
    # membuka tampilan yang sama, dan URL rusak cukup diabaikan.
    if "params_awal" not in st.session_state:
        st.session_state.params_awal = st.query_params.to_dict()
    params_url = st.session_state.params_awal

    st.title("💸 Follow the Money")
    st.caption("Every rupiah has a destination.")
    tahun = st.select_slider("Fiscal year", options=TAHUN_TERSEDIA,
                             value=tautan.baca_pilihan(params_url, "tahun", TAHUN_TERSEDIA, TAHUN_TERSEDIA[-1]))
    basis = st.radio("Figures", ["realisasi", "anggaran"], horizontal=True,
                     index=["realisasi", "anggaran"].index(
                         tautan.baca_pilihan(params_url, "basis", ["realisasi", "anggaran"], "realisasi")),
                     help="Realisasi = yang benar-benar diterima/dibelanjakan. Anggaran = rencana dalam APBD.")
    # APA: filter aktif ditulis ke URL. MENGAPA: alamat halaman bisa disalin untuk membagikan tampilan ini;
    # nilai bawaan tidak ditulis supaya tautan tetap pendek.
    nilai_url = {"tahun": tahun, "basis": basis}
    bawaan_url = {"tahun": TAHUN_TERSEDIA[-1], "basis": "realisasi"}
    tautan.terapkan(st.query_params, tautan.buat_params(nilai_url, bawaan_url), list(bawaan_url))
    st.caption("🔗 Filter tersimpan di alamat halaman. Salin URL untuk membagikan tampilan ini.")

    mode_belajar = st.toggle("🎓 Learning mode", value=False,
                             help="Menampilkan penjelasan konsep dan rumus di setiap bagian.")
    st.divider()
    st.markdown(
        "Data: APBD seluruh pemda per provinsi (pemprov + kabupaten/kota) dari "
        "[Portal SIKD DJPK Kemenkeu](https://djpk.kemenkeu.go.id/portal/data/apbd); "
        "penduduk dari BPS. Rincian di tab **Data & Sources**."
    )

lebar = tabel(basis)
th = lebar[lebar["tahun"] == tahun].copy()
nasional = analisis.ringkasan_nasional(th)

# ---------------------------------------------------------------- header
st.title("💸 Follow the Money")
st.markdown(
    f"**Setiap rupiah punya tujuan.** Pada {tahun}, pemerintah daerah di seluruh Indonesia "
    f"{'membelanjakan' if basis == 'realisasi' else 'merencanakan belanja'} **{rupiah(nasional['belanja'])}**. "
    f"Sekitar **{persen(nasional['ketergantungan'])}** pendapatannya berasal dari kiriman pemerintah pusat. "
    "Dari mana uang itu datang, dan ke mana ia pergi?"
)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Pendapatan daerah", rupiah(nasional["pendapatan"]))
k2.metric("Belanja daerah", rupiah(nasional["belanja"]))
k3.metric("Porsi transfer pusat", persen(nasional["ketergantungan"]), help="TKD / total pendapatan daerah")
k4.metric("Porsi belanja modal", persen(nasional["porsi_modal"]), help="Belanja modal / total belanja daerah")

# APA: tanggal terakhir tiap dataset + umurnya, ringkasannya tampil di sidebar.
# MENGAPA: pembaca langsung tahu seberapa baru data yang dilihat, dan pipeline pembaruan
# yang macet cepat terlihat.
KESEGARAN = [
    kesegaran.ringkas_dataset("APBD provinsi (DJPK)", apbd["tahun"], "tahunan", jenis="tahun"),
    kesegaran.ringkas_dataset("Penduduk provinsi", [2025], "statis", jenis="tahun", baris=len(penduduk)),
]
st.sidebar.caption(kesegaran.teks_lencana(KESEGARAN[0]))
tampil_tips = st.sidebar.toggle("💡 Tips per tab", value=True,
                                 help="Satu tips singkat di atas setiap tab, berganti setiap hari.")


def tampilkan_tip(label: str) -> None:
    """Satu tips singkat di atas tab, berganti setiap hari (lihat src/panduan.py)."""
    tip = panduan.tip_hari_ini(label) if tampil_tips else None
    if tip:
        st.caption(panduan.teks_tip(tip))


LABEL_TAB = ["🗺️ Map", "🔍 Province profile", "⚖️ Comparison", "📈 Trends", "📋 Data & Sources", "🧭 How it works"]
# APA: tiga langkah pertama untuk pengunjung baru (lihat src/mulai_cepat.py). MENGAPA: aplikasi ini punya
# banyak tab; pengunjung yang baru datang langsung tahu harus mulai dari mana.
with st.expander(mulai_cepat.JUDUL, expanded=False):
    st.markdown(mulai_cepat.teks_mulai(LABEL_TAB))
tab_peta, tab_profil, tab_banding, tab_tren, tab_data, tab_cara = st.tabs(LABEL_TAB)

# ---------------------------------------------------------------- tab peta
with tab_peta:
    tampilkan_tip(LABEL_TAB[0])
    temuan = analisis.temuan_cepat(th)
    if temuan:
        st.markdown("**Temuan cepat:**\n" + "\n".join(f"- {k}" for k in temuan))
    kolom_kiri, kolom_kanan = st.columns([3, 2])
    with kolom_kiri:
        pilihan = st.selectbox(
            "Indikator pada peta",
            options=list(analisis.METRIK),
            format_func=lambda k: analisis.METRIK[k].nama,
            index=list(analisis.METRIK).index("belanja_per_kapita"),
        )
        m = analisis.METRIK[pilihan]
        st.caption(m.keterangan)
        peta_folium = peta.buat_peta(geojson, th, pilihan, tahun)
        st_folium(peta_folium, height=520, use_container_width=True, returned_objects=[])

    with kolom_kanan:
        urut = analisis.peringkat(th, pilihan)
        st.subheader("38 provinces ranked")
        fig = px.bar(
            urut.sort_values(pilihan), x=pilihan, y="provinsi", orientation="h", color="pulau",
            color_discrete_map=WARNA_PULAU, custom_data=["peringkat"],
        )
        fig.update_traces(hovertemplate="%{y}<br>Peringkat %{customdata[0]}<br>%{x:,.0f}<extra></extra>")
        fig.update_layout(yaxis_title="", xaxis_title=m.nama)
        aksesibel.tampilkan_grafik(st, "g1", grafik_rapi(fig, 760), width="stretch")

    teratas, terbawah = urut.iloc[0], urut.iloc[-1]
    median = th[pilihan].median()
    st.info(
        f"**{teratas['provinsi']}** tertinggi dengan {nilai_terformat(teratas[pilihan], m.satuan)}, "
        f"**{terbawah['provinsi']}** terendah dengan {nilai_terformat(terbawah[pilihan], m.satuan)}. "
        f"Median 38 provinsi: {nilai_terformat(median, m.satuan)}."
    )
    if mode_belajar:
        with st.expander("🎓 Membaca peta choropleth"):
            st.markdown(
                """
                Peta ini adalah **choropleth**: setiap provinsi diwarnai menurut satu angka. Semakin gelap,
                semakin besar nilainya. Tiga hal yang perlu diingat:

                1. **Total vs per kapita.** Jawa Barat selalu gelap pada total belanja karena penduduknya 50 juta.
                   Ganti ke *Belanja per Penduduk* dan peta berbalik: provinsi di Papua dan Kalimantan Timur
                   menjadi paling gelap.
                2. **Kelas warna** dibentuk dari 7 pembagian rentang nilai (*bins*). Satu provinsi ekstrem
                   (misalnya DKI Jakarta pada kemandirian fiskal) dapat "menyedot" satu kelas sendiri.
                3. **Luas bukan nilai.** Mata cenderung menganggap wilayah luas sebagai wilayah penting.
                   Kalimantan Tengah luasnya 4 kali Jawa Barat, tetapi belanjanya seperempatnya.

                Kode peta ada di `src/peta.py`; data per provinsi digabungkan dengan GeoJSON lewat kunci `kode_bps`.
                """
            )

# ---------------------------------------------------------------- tab profil
with tab_profil:
    tampilkan_tip(LABEL_TAB[1])
    daftar = th.sort_values("provinsi")["provinsi"].tolist()
    prov = st.selectbox("Select province", daftar, index=daftar.index(tautan.baca_pilihan(
        params_url, "prov", daftar, "Jawa Barat" if "Jawa Barat" in daftar else daftar[0])))
    tautan.terapkan(st.query_params, tautan.buat_params({"prov": prov}, {"prov": "Jawa Barat"}), ["prov"])
    baris = th[th["provinsi"] == prov].iloc[0]
    kode = baris["kode_bps"]
    semua_tahun = lebar[lebar["kode_bps"] == kode].sort_values("tahun")

    def peringkat_dari(metrik: str, terbesar: bool = True) -> str:
        # Provinsi tanpa nilai (mis. penduduk kosong) tidak punya peringkat; jangan sampai tab ini KeyError.
        posisi, total = analisis.peringkat_provinsi(th, metrik, kode, terbesar=terbesar)
        return f"peringkat {posisi if posisi is not None else '-'} dari {total}"

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Pendapatan", rupiah(baris["pendapatan"]), peringkat_dari("pendapatan"), delta_color="off")
    c2.metric("Belanja", rupiah(baris["belanja"]), peringkat_dari("belanja"), delta_color="off")
    c3.metric("Belanja per penduduk", rupiah(baris["belanja_per_kapita"], 2),
              peringkat_dari("belanja_per_kapita"), delta_color="off")
    c4.metric("Kemandirian fiskal", persen(baris["kemandirian"]),
              peringkat_dari("kemandirian"), delta_color="off")
    c5.metric("Penduduk (jiwa)", f"{angka_id(baris['penduduk'] / 1e6, 2)} juta", f"{baris['pulau']}", delta_color="off")

    mirip = analisis.provinsi_mirip(th, kode, 3)
    if not mirip.empty:
        st.caption("Profil fiskal paling mirip (belanja per penduduk, kemandirian, porsi modal & pegawai): "
                   + ", ".join(mirip["provinsi"]) + ".")

    st.subheader(f"Aliran uang {prov} {tahun} ({basis})")
    s = analisis.aliran_sankey(apbd, kode, tahun, basis=basis)
    if s["nilai"]:
        warna_simpul = []
        for nama in s["label"]:
            if nama == "Kas Daerah":
                warna_simpul.append("#444444")
            elif nama.startswith("Belanja"):
                warna_simpul.append("#d95f02")
            else:
                warna_simpul.append("#1b9e77")
        sankey = go.Figure(go.Sankey(
            arrangement="snap",
            node=dict(label=s["label"], pad=18, thickness=16, color=warna_simpul),
            link=dict(source=s["sumber"], target=s["tujuan"], value=s["nilai"],
                      customdata=[rupiah(v) for v in s["nilai"]],
                      hovertemplate="%{source.label} → %{target.label}<br>%{customdata}<extra></extra>",
                      color="rgba(150,150,150,0.35)"),
        ))
        aksesibel.tampilkan_grafik(st, "g2", grafik_rapi(sankey, 520), width="stretch")
        st.caption("Kiri: dari mana uang datang. Tengah: kas daerah. Kanan: untuk apa uang dipakai. "
                   "Lebar pita sebanding dengan jumlah rupiah.")
    else:
        st.warning("Tidak ada data untuk kombinasi provinsi dan tahun ini.")

    kiri, kanan = st.columns(2)
    with kiri:
        st.subheader("Anggaran vs realisasi belanja")
        jenis = apbd[(apbd["kode_bps"] == kode) & (apbd["tahun"] == tahun) & (apbd["induk"] == "Belanja Daerah")]
        panjang = jenis.melt(id_vars="akun", value_vars=["anggaran", "realisasi"], var_name="basis", value_name="nilai")
        fig = px.bar(panjang, x="akun", y="nilai", color="basis", barmode="group",
                     color_discrete_map={"anggaran": "#bbbbbb", "realisasi": "#d95f02"})
        fig.update_layout(xaxis_title="", yaxis_title="Rupiah")
        aksesibel.tampilkan_grafik(st, "g3", grafik_rapi(fig, 380), width="stretch")
    with kanan:
        st.subheader("Komposisi belanja vs rata-rata nasional")
        banding = pd.DataFrame({
            "jenis": ["Pegawai", "Barang & Jasa", "Modal", "Lainnya"],
            prov: [baris["porsi_pegawai"], baris["porsi_barang"], baris["porsi_modal"], baris["porsi_lainnya"]],
            "Nasional": [nasional["porsi_pegawai"],
                         th["belanja_barang"].sum() / th["belanja"].sum() * 100,
                         nasional["porsi_modal"],
                         th["belanja_lainnya"].sum() / th["belanja"].sum() * 100],
        }).melt(id_vars="jenis", var_name="wilayah", value_name="porsi")
        fig = px.bar(banding, x="jenis", y="porsi", color="wilayah", barmode="group",
                     color_discrete_map={prov: "#1b9e77", "Nasional": "#bbbbbb"})
        fig.update_layout(xaxis_title="", yaxis_title="% dari total belanja")
        aksesibel.tampilkan_grafik(st, "g4", grafik_rapi(fig, 380), width="stretch")

    if len(semua_tahun) > 1:
        st.subheader(f"Perjalanan {prov} {semua_tahun['tahun'].min()}–{semua_tahun['tahun'].max()}")
        tren = semua_tahun.melt(id_vars="tahun", value_vars=["pendapatan", "belanja", "pad", "tkdd"],
                                var_name="indikator", value_name="nilai")
        nama_ind = {"pendapatan": "Pendapatan", "belanja": "Belanja", "pad": "PAD", "tkdd": "Transfer pusat"}
        tren["indikator"] = tren["indikator"].map(nama_ind)
        fig = px.line(tren, x="tahun", y="nilai", color="indikator", markers=True)
        fig.update_layout(xaxis=dict(tickmode="array", tickvals=TAHUN_TERSEDIA), yaxis_title="Rupiah", xaxis_title="")
        aksesibel.tampilkan_grafik(st, "g5", grafik_rapi(fig, 340), width="stretch")

    if mode_belajar:
        with st.expander("🎓 Struktur APBD dalam satu halaman"):
            st.markdown(
                """
                APBD selalu punya tiga blok besar:

                | Blok | Isi | Pertanyaan yang dijawab |
                |---|---|---|
                | **Pendapatan** | PAD (pajak, retribusi, BUMD), transfer dari pusat (TKD), pendapatan lainnya | Dari mana uangnya? |
                | **Belanja** | Pegawai, barang & jasa, modal, lainnya (bagi hasil, bantuan keuangan, hibah, bansos) | Untuk apa uangnya? |
                | **Pembiayaan** | SiLPA tahun lalu, pinjaman, penyertaan modal | Bagaimana selisihnya ditutup? |

                Diagram Sankey di atas hanya menggambar dua blok pertama. Jika pita kiri lebih lebar dari pita
                kanan, daerah itu surplus (atau belanjanya belum terserap); jika sebaliknya, kekurangannya ditutup
                dari blok pembiayaan, biasanya SiLPA.

                **Kemandirian fiskal** = PAD ÷ Pendapatan × 100 %. Nilai nasional sekitar 30 %; DKI Jakarta di atas
                70 %, sementara banyak provinsi di luar Jawa di bawah 15 %.
                """
            )

# ---------------------------------------------------------------- tab perbandingan
with tab_banding:
    tampilkan_tip(LABEL_TAB[2])
    st.subheader("Siapa mandiri, siapa bergantung, siapa membelanjakan paling banyak per orang?")
    skala_log = st.checkbox("Sumbu belanja per penduduk dalam skala logaritmik", value=True)
    fig = px.scatter(
        th, x="belanja_per_kapita", y="kemandirian", size="penduduk", color="pulau", hover_name="provinsi",
        color_discrete_map=WARNA_PULAU, size_max=55, log_x=skala_log,
        hover_data={"belanja_per_kapita": ":,.0f", "kemandirian": ":.1f", "penduduk": ":,.0f", "pulau": False},
        labels={"belanja_per_kapita": "Belanja per penduduk (Rp)", "kemandirian": "Kemandirian fiskal (%)", "penduduk": "Penduduk"},
    )
    fig.add_hline(y=nasional["kemandirian"], line_dash="dot", line_color="#888",
                  annotation_text=f"Nasional {persen(nasional['kemandirian'])}", annotation_position="top left")
    fig.add_vline(x=nasional["belanja_per_kapita"], line_dash="dot", line_color="#888",
                  annotation_text=f"Nasional {rupiah(nasional['belanja_per_kapita'], 2)}", annotation_position="top right")
    aksesibel.tampilkan_grafik(st, "g6", grafik_rapi(fig, 520), width="stretch")
    st.caption("Ukuran lingkaran = jumlah penduduk. Kanan atas: kaya dan mandiri. Kanan bawah: belanja per orang "
               "tinggi tetapi hampir seluruhnya dari pusat. Kiri bawah: belanja per orang kecil dan bergantung pada pusat.")

    st.subheader("Head-to-head dua provinsi")
    urut_prov = th.sort_values("provinsi")
    nama_ke_kode = dict(zip(urut_prov["provinsi"], urut_prov["kode_bps"]))
    daftar_prov = list(nama_ke_kode)
    hh1, hh2 = st.columns(2)
    prov_a = hh1.selectbox("Provinsi A", daftar_prov, index=daftar_prov.index("DKI Jakarta") if "DKI Jakarta" in daftar_prov else 0)
    prov_b = hh2.selectbox("Provinsi B", daftar_prov, index=daftar_prov.index("Papua") if "Papua" in daftar_prov else min(1, len(daftar_prov) - 1))
    if prov_a == prov_b:
        st.info("Pilih dua provinsi yang berbeda.")
    else:
        hh = analisis.bandingkan_dua(th, nama_ke_kode[prov_a], nama_ke_kode[prov_b])
        st.dataframe(
            pd.DataFrame({
                "Indikator": hh["nama"],
                prov_a: [peta.format_nilai(v, s) for v, s in zip(hh["a"], hh["satuan"])],
                prov_b: [peta.format_nilai(v, s) for v, s in zip(hh["b"], hh["satuan"])],
                "Lebih besar": hh["lebih_besar"],
            }),
            hide_index=True, width="stretch",
        )

    st.subheader("Komposisi belanja setiap provinsi")
    urutkan = st.selectbox("Sort by share", ["Modal", "Pegawai", "Barang & Jasa"], index=0)
    komposisi = analisis.komposisi_belanja(th)
    kunci_urut = {"Modal": "porsi_modal", "Pegawai": "porsi_pegawai", "Barang & Jasa": "porsi_barang"}[urutkan]
    urutan = th.sort_values(kunci_urut, ascending=False)["provinsi"].tolist()
    fig = px.bar(komposisi, x="porsi", y="provinsi", color="jenis", orientation="h",
                 category_orders={"provinsi": urutan, "jenis": list(WARNA_BELANJA)},
                 color_discrete_map=WARNA_BELANJA)
    fig.update_layout(xaxis_title="% dari total belanja", yaxis_title="", barmode="stack", legend=dict(orientation="h", y=-0.08))
    aksesibel.tampilkan_grafik(st, "g7", grafik_rapi(fig, 820), width="stretch")

    st.subheader("Per pulau besar")
    pulau = analisis.agregat_pulau(th).sort_values("belanja", ascending=False)
    tampil = pd.DataFrame({
        "Pulau": pulau["pulau"],
        "Penduduk": pulau["penduduk"].map(orang),
        "Pendapatan": pulau["pendapatan"].map(rupiah),
        "Belanja": pulau["belanja"].map(rupiah),
        "Belanja per penduduk": pulau["belanja_per_kapita"].map(lambda v: rupiah(v, 2)),
        "Kemandirian fiskal": pulau["kemandirian"].map(persen),
        "Porsi belanja modal": pulau["porsi_modal"].map(persen),
    })
    st.dataframe(tampil, hide_index=True, width="stretch")

    if mode_belajar:
        with st.expander("🎓 Mengapa per kapita dan skala log?"):
            st.markdown(
                """
                - **Per kapita** menjawab "berapa rupiah untuk setiap warga", bukan "berapa rupiah untuk provinsi".
                  Rp 14 triliun untuk 1,5 juta penduduk Papua Pegunungan berarti sekitar Rp 10 juta per orang;
                  Rp 144 triliun untuk 50 juta penduduk Jawa Barat hanya sekitar Rp 2,8 juta per orang.
                - **Skala logaritmik** memberi jarak yang sama untuk setiap kelipatan 10. Tanpa skala log, provinsi
                  dengan belanja per kapita Rp 2–4 juta akan menumpuk di pojok kiri dan sulit dibedakan.
                - **Ukuran lingkaran** dipetakan ke luas, bukan jari-jari (`size` di Plotly Express), supaya lingkaran
                  dua kali penduduk tampak dua kali lebih besar, bukan empat kali.
                """
            )

# ---------------------------------------------------------------- tab tren
with tab_tren:
    tampilkan_tip(LABEL_TAB[3])
    st.subheader("Perubahan 2022 → 2024")
    metrik_tren = st.selectbox("Indicator", options=list(analisis.METRIK),
                               format_func=lambda k: analisis.METRIK[k].nama, index=0, key="metrik_tren")
    m_tren = analisis.METRIK[metrik_tren]
    bawaan = analisis.peringkat(th, metrik_tren, n=6)["provinsi"].tolist()
    pilih_prov = st.multiselect("Province", sorted(lebar["provinsi"].unique()), default=bawaan)
    data_tren = lebar[lebar["provinsi"].isin(pilih_prov)]
    fig = px.line(data_tren, x="tahun", y=metrik_tren, color="provinsi", markers=True)
    fig.update_layout(xaxis=dict(tickmode="array", tickvals=TAHUN_TERSEDIA), xaxis_title="", yaxis_title=m_tren.nama)
    aksesibel.tampilkan_grafik(st, "g8", grafik_rapi(fig, 460), width="stretch")

    awal_tren, akhir_tren = TAHUN_TERSEDIA[0], TAHUN_TERSEDIA[-1]
    berubah = analisis.perubahan_antar_tahun(lebar, metrik_tren, awal_tren, akhir_tren)
    if not berubah.empty:
        satuan_selisih = "poin persen" if m_tren.satuan == "persen" else "selisih"
        n1, n2 = st.columns(2)
        for kolom_naik, judul, bagian in ((n1, "Naik paling banyak", berubah.head(5)),
                                          (n2, "Turun paling banyak", berubah.tail(5).iloc[::-1])):
            with kolom_naik:
                st.markdown(f"**{judul} ({awal_tren} → {akhir_tren})**")
                st.dataframe(
                    bagian[["provinsi", "nilai_awal", "nilai_akhir", "selisih"]].assign(
                        nilai_awal=bagian["nilai_awal"].map(lambda v: nilai_terformat(v, m_tren.satuan)),
                        nilai_akhir=bagian["nilai_akhir"].map(lambda v: nilai_terformat(v, m_tren.satuan)),
                        selisih=bagian["selisih"].map(
                            lambda v: f"{v:+.1f}" if m_tren.satuan == "persen" else nilai_terformat(v, m_tren.satuan)
                        ),
                    ).rename(columns={"provinsi": "Provinsi", "nilai_awal": str(awal_tren),
                                      "nilai_akhir": str(akhir_tren), "selisih": satuan_selisih.capitalize()}),
                    hide_index=True, width="stretch",
                )

    st.subheader("Siapa yang tumbuh paling cepat?")
    kolom_tumbuh = st.radio("Growth", ["belanja", "pendapatan", "pad", "tkdd"], horizontal=True,
                            format_func=lambda k: {"belanja": "Belanja", "pendapatan": "Pendapatan", "pad": "PAD", "tkdd": "Transfer pusat"}[k])
    tumbuh = analisis.tambah_pertumbuhan(lebar, kolom_tumbuh)
    tumbuh_th = tumbuh[(tumbuh["tahun"] == tahun)].dropna(subset=[f"pertumbuhan_{kolom_tumbuh}"])
    if tumbuh_th.empty:
        st.info("Pertumbuhan membutuhkan tahun sebelumnya. Pilih tahun yang lebih baru di sidebar.")
    else:
        fig = px.bar(tumbuh_th.sort_values(f"pertumbuhan_{kolom_tumbuh}"), x=f"pertumbuhan_{kolom_tumbuh}", y="provinsi",
                     orientation="h", color="pulau", color_discrete_map=WARNA_PULAU)
        fig.update_layout(xaxis_title=f"Pertumbuhan {kolom_tumbuh} {tahun - 1}→{tahun} (%)", yaxis_title="")
        aksesibel.tampilkan_grafik(st, "g9", grafik_rapi(fig, 760), width="stretch")
        st.caption("Lonjakan atau penurunan tajam pada provinsi di Papua tahun 2023 mencerminkan pemekaran wilayah, "
                   "bukan perubahan kebijakan fiskal.")

    st.subheader(f"Siapa surplus, siapa defisit? ({tahun})")
    sd = analisis.surplus_defisit(th)
    if not sd.empty:
        jumlah_defisit = int((sd["status"] == "Defisit").sum())
        st.caption(f"{jumlah_defisit} dari {len(sd)} provinsi membelanjakan lebih banyak daripada pendapatannya "
                   "(biasanya ditutup SiLPA tahun lalu atau pinjaman).")
        fig = px.bar(sd.iloc[::-1], x="persen", y="provinsi", orientation="h", color="status",
                     color_discrete_map={"Surplus": "#2a9d8f", "Defisit": "#e76f51", "Seimbang": "#888"},
                     hover_data={"surplus": ":,.0f", "persen": ":.1f", "status": False})
        fig.update_layout(xaxis_title="Surplus/defisit (% pendapatan)", yaxis_title="", legend_title="")
        aksesibel.tampilkan_grafik(st, "g10", grafik_rapi(fig, 760), width="stretch")

    st.subheader("Potret nasional per jenis belanja")
    nas = lebar.groupby("tahun", as_index=False)[["belanja_pegawai", "belanja_barang", "belanja_modal", "belanja_lainnya"]].sum()
    nas = nas.melt(id_vars="tahun", var_name="jenis", value_name="nilai")
    nas["jenis"] = nas["jenis"].map({"belanja_pegawai": "Pegawai", "belanja_barang": "Barang & Jasa",
                                     "belanja_modal": "Modal", "belanja_lainnya": "Lainnya (bagi hasil, bankeu, hibah, bansos)"})
    fig = px.area(nas, x="tahun", y="nilai", color="jenis", color_discrete_map=WARNA_BELANJA)
    fig.update_layout(xaxis=dict(tickmode="array", tickvals=TAHUN_TERSEDIA), xaxis_title="", yaxis_title="Rupiah")
    aksesibel.tampilkan_grafik(st, "g11", grafik_rapi(fig, 380), width="stretch")

# ---------------------------------------------------------------- tab data
with tab_data:
    tampilkan_tip(LABEL_TAB[4])
    st.subheader(f"Tabel indikator per provinsi, {tahun} ({basis})")
    kolom_tampil = ["provinsi", "pulau", "penduduk", "pendapatan", "pad", "tkdd", "belanja", "belanja_pegawai",
                    "belanja_barang", "belanja_modal", "belanja_lainnya", "belanja_per_kapita", "kemandirian",
                    "ketergantungan", "porsi_modal", "porsi_pegawai", "serapan_belanja", "capaian_pendapatan"]
    st.dataframe(
        th[kolom_tampil].sort_values("belanja", ascending=False),
        hide_index=True, width="stretch", height=520,
        column_config={
            "penduduk": st.column_config.NumberColumn("Penduduk", format="localized"),
            **{k: st.column_config.NumberColumn(k, format="localized") for k in
               ["pendapatan", "pad", "tkdd", "belanja", "belanja_pegawai", "belanja_barang", "belanja_modal",
                "belanja_lainnya", "belanja_per_kapita"]},
            **{k: st.column_config.NumberColumn(k, format="%.1f %%") for k in
               ["kemandirian", "ketergantungan", "porsi_modal", "porsi_pegawai", "serapan_belanja", "capaian_pendapatan"]},
        },
    )
    u1, u2 = st.columns(2)
    u1.download_button("⬇️ Download tabel indikator (CSV)", lebar.to_csv(index=False).encode("utf-8"),
                       file_name="indikator_apbd_provinsi.csv", mime="text/csv")
    u2.download_button("⬇️ Download data mentah per akun (CSV)", apbd.to_csv(index=False).encode("utf-8"),
                       file_name="apbd_provinsi.csv", mime="text/csv")
    st.download_button("📝 Unduh laporan Markdown", laporan.laporan_markdown(th, tahun, basis).encode("utf-8"),
                       file_name=f"laporan_apbd_{tahun}.md", mime="text/markdown",
                       help="Angka nasional, provinsi dengan belanja terbesar, dan kemandirian tertinggi dalam format Markdown.")
    with st.expander("📣 Teks ringkas untuk dibagikan"):
        st.caption("Satu paragraf (maks. 280 karakter) yang merangkum tahun terpilih. Salin dari kotak di bawah.")
        st.code(laporan.teks_bagikan(th, tahun, basis), language=None)
    with st.expander("🩺 Cek kualitas data (tahun terpilih)"):
        st.caption("Pemeriksaan otomatis: kode provinsi ganda, penduduk kosong, PAD + TKD melebihi pendapatan, rincian belanja "
                   "yang tidak sama dengan totalnya. Baris berstatus *perhatian* perlu dicek sebelum angka dikutip.")
        st.dataframe(laporan.cek_kualitas(th), width="stretch", hide_index=True)
    with st.expander("📖 Kamus kolom"):
        st.caption("Tipe data, persentase terisi, dan contoh nilai setiap kolom indikator; berguna sebelum mengolah CSV hasil unduhan.")
        st.dataframe(
            laporan.kamus_kolom(th), width="stretch", hide_index=True,
            column_config={"terisi_persen": st.column_config.ProgressColumn("Terisi", format="%.0f%%", min_value=0, max_value=100)},
        )

    st.subheader("Account details")
    prov_data = st.selectbox("Province", sorted(apbd["provinsi"].unique()), key="prov_data")
    rinci = apbd[(apbd["provinsi"] == prov_data) & (apbd["tahun"] == tahun)].copy()
    rinci["akun"] = rinci.apply(lambda r: ("    " * (r["tingkat"] - 1)) + label(r["akun"]), axis=1)
    rinci["% realisasi"] = (rinci["realisasi"] / rinci["anggaran"].where(rinci["anggaran"] != 0) * 100).round(1)
    st.dataframe(rinci[["akun", "anggaran", "realisasi", "% realisasi"]], hide_index=True, width="stretch",
                 column_config={"anggaran": st.column_config.NumberColumn(format="localized"),
                                "realisasi": st.column_config.NumberColumn(format="localized")})

    st.subheader("Sources & limitations")
    st.markdown(muat_data.muat_sumber())

# ---------------------------------------------------------------- tab cara kerja
with tab_cara:
    tampilkan_tip(LABEL_TAB[5])
    # APA: cakupan dan umur setiap dataset. MENGAPA: rincian dari lencana 🕒 di sidebar.
    with st.expander("📅 Cakupan & kesegaran data"):
        st.caption("Tanggal terakhir tiap dataset dibanding hari ini. Status mengikuti jadwal pembaruan sumbernya: "
                   "🟢 sesuai jadwal, 🟡 mulai terlambat, 🔴 jauh lewat jadwal, ⚪ arsip yang memang tidak diperbarui.")
        st.dataframe(kesegaran.tabel_kesegaran(KESEGARAN), hide_index=True, width="stretch")
    # APA: kamus data per berkas dan kolom. MENGAPA: jenis, isi kosong, dan rentang tiap kolom kelihatan tanpa membuka
    # berkasnya; dokumen Markdown-nya bisa diunduh.
    with st.expander(kamus_data.JUDUL):
        st.caption(kamus_data.PENGANTAR)
        kamus = muat_kamus_data()
        if not kamus:
            st.info(kamus_data.TANPA_DATA)
        else:
            st.caption(kamus_data.teks_ringkasan(kamus))
            st.dataframe(pd.DataFrame(kamus_data.tabel_berkas(kamus)), hide_index=True, width="stretch")
            pilihan_kamus = st.selectbox("Berkas", [b.nama for b in kamus], key="kamus_berkas")
            berkas_kamus = next(b for b in kamus if b.nama == pilihan_kamus)
            st.dataframe(pd.DataFrame(kamus_data.tabel_kolom(berkas_kamus)), hide_index=True, width="stretch")
            st.download_button("⬇️ Unduh kamus data (.md)", kamus_data.teks_markdown(kamus),
                               kamus_data.NAMA_BERKAS, "text/markdown", key="unduh_kamus")
    # APA: klasemen kategori menurut satu ukuran. MENGAPA: "siapa yang paling besar?" adalah pertanyaan pertama pada
    # tabel apa pun, dan jawabannya tidak boleh bergantung pada pengurutan manual di spreadsheet.
    with st.expander(klasemen.JUDUL):
        st.caption(klasemen.PENGANTAR)
        kl_tabel = muat_tabel_klasemen()
        if not kl_tabel:
            st.info(klasemen.TANPA_DATA)
        else:
            kl_nama = list(kl_tabel)
            kl_berkas = st.selectbox(
                "Berkas data", kl_nama, key="klasemen_berkas",
                index=kl_nama.index(klasemen.BERKAS_CONTOH) if klasemen.BERKAS_CONTOH in kl_nama else 0,
            )
            kl_df = kl_tabel[kl_berkas]
            kl_kategori_awal, kl_ukuran_awal, kl_angka_awal = klasemen.bawaan(kl_df)
            kl_opsi_kategori = klasemen.kolom_kategori(kl_df)
            kl_opsi_ukuran = klasemen.ukuran_tersedia(kl_df)
            kl_kiri, kl_kanan = st.columns(2)
            kl_kategori = kl_kiri.selectbox("Kolom kategori", kl_opsi_kategori, key="klasemen_kategori",
                                            index=kl_opsi_kategori.index(kl_kategori_awal))
            kl_ukuran = kl_kanan.selectbox("Ukuran", kl_opsi_ukuran, key="klasemen_ukuran",
                                           index=kl_opsi_ukuran.index(kl_ukuran_awal))
            kl_angka = None
            if kl_ukuran != klasemen.BARIS:
                kl_opsi_angka = klasemen.kolom_angka(kl_df)
                kl_angka = st.selectbox("Kolom angka", kl_opsi_angka, key="klasemen_angka",
                                        index=kl_opsi_angka.index(kl_angka_awal) if kl_angka_awal in kl_opsi_angka else 0)
            kl_kiri, kl_kanan = st.columns(2)
            kl_n = kl_kiri.radio("Tampilkan", klasemen.PILIHAN_N, horizontal=True, key="klasemen_n",
                                 index=klasemen.PILIHAN_N.index(klasemen.N_BAWAAN))
            kl_arah = kl_kanan.radio("Urutan", klasemen.ARAH, horizontal=True, key="klasemen_arah")
            kl_hasil = klasemen.susun(kl_df, kl_kategori, kl_ukuran, kl_angka, kl_n, kl_arah)
            st.caption(klasemen.teks_ringkasan(kl_hasil))
            if kl_hasil.baris:
                aksesibel.tampilkan_grafik(st, "klasemen", klasemen.grafik(kl_hasil, template="plotly_white"),
                                           width="stretch", key="grafik_klasemen")
                st.dataframe(pd.DataFrame(klasemen.tabel_klasemen(kl_hasil)), hide_index=True, width="stretch")
    # APA: dua periode dari satu berkas data berdampingan. MENGAPA: pertanyaan "dibanding periode sebelumnya naik
    # atau turun?" bisa dijawab langsung dari data yang ada, tanpa mengunduh dan mengolahnya di spreadsheet.
    with st.expander(dua_periode.JUDUL):
        st.caption(dua_periode.PENGANTAR)
        bp_tabel = muat_tabel_periode()
        if not bp_tabel:
            st.info(dua_periode.TANPA_DATA)
        else:
            bp_nama = list(bp_tabel)
            bp_berkas = st.selectbox(
                "Berkas data", bp_nama, key="periode_berkas",
                index=bp_nama.index(dua_periode.BERKAS_CONTOH) if dua_periode.BERKAS_CONTOH in bp_nama else 0,
            )
            bp_df = bp_tabel[bp_berkas]
            bp_jenis = dua_periode.kolom_waktu(bp_df)
            bp_kolom = st.selectbox("Kolom waktu", list(bp_jenis), key="periode_kolom")
            bp_waktu = dua_periode.ke_waktu(bp_df[bp_kolom], bp_jenis[bp_kolom])
            bp_satuan = st.radio(
                "Satuan periode", dua_periode.SATUAN, horizontal=True, key="periode_satuan",
                index=dua_periode.SATUAN.index(dua_periode.satuan_bawaan(bp_waktu, bp_jenis[bp_kolom])),
            )
            bp_daftar = dua_periode.daftar_periode(bp_waktu, bp_satuan)
            bp_bawaan = dua_periode.periode_bawaan(bp_daftar)
            if bp_bawaan is None:
                st.info(dua_periode.TANPA_DATA)
            else:
                bp_label = [p.label for p in bp_daftar]
                bp_kiri, bp_kanan = st.columns(2)
                bp_a = dua_periode.cari_periode(bp_daftar, bp_kiri.selectbox(
                    "Periode A", bp_label, index=bp_label.index(bp_bawaan[0].label), key="periode_a"))
                bp_b = dua_periode.cari_periode(bp_daftar, bp_kanan.selectbox(
                    "Periode B", bp_label, index=bp_label.index(bp_bawaan[1].label), key="periode_b"))
                bp_baris = dua_periode.bandingkan(bp_df, bp_kolom, bp_a, bp_b)
                st.caption(dua_periode.teks_ringkasan(bp_baris, bp_a.label, bp_b.label))
                st.dataframe(pd.DataFrame(dua_periode.tabel_banding(bp_baris, bp_a.label, bp_b.label)),
                             hide_index=True, width="stretch")
    # APA: satu kotak pencarian untuk semua berkas data. MENGAPA: pertanyaan "kata ini ada di berkas mana?" tidak perlu
    # membuka berkas satu per satu.
    with st.expander(pencarian.JUDUL):
        st.caption(pencarian.PENGANTAR)
        kata_cari = st.text_input("Kata kunci", placeholder=f"contoh: {pencarian.CONTOH}", key="cari_data")
        if kata_cari.strip():
            tabel_cari = muat_tabel_pencarian()
            hasil_cari = pencarian.cari(tabel_cari, kata_cari)
            (st.success if hasil_cari else st.info)(pencarian.teks_ringkasan(hasil_cari, kata_cari, len(tabel_cari)))
            if hasil_cari:
                st.dataframe(pd.DataFrame(pencarian.tabel_hasil(hasil_cari)), hide_index=True, width="stretch")
                for cocokan in hasil_cari:
                    st.markdown(pencarian.contoh_markdown(cocokan, kata_cari))
    with st.expander(cuplikan.JUDUL):
        st.caption(cuplikan.PENGANTAR)
        cuplikan_lama = cuplikan.muat_cuplikan()
        if cuplikan_lama is None:
            st.info(cuplikan.TANPA_CUPLIKAN)
        else:
            daftar_perubahan = cuplikan.bandingkan(cuplikan_lama, cuplikan.buat_cuplikan())
            pesan = st.warning if cuplikan.ada_perubahan(daftar_perubahan) else st.success
            pesan(cuplikan.teks_ringkasan(daftar_perubahan, cuplikan_lama.get("dibuat")))
            st.dataframe(pd.DataFrame(cuplikan.tabel_perubahan(daftar_perubahan)), hide_index=True, width="stretch")

    # APA: glosarium yang bisa dicari. MENGAPA: banyak singkatan teknis; pembaca baru bisa langsung mencari artinya.
    with st.expander(sitasi.JUDUL):
        st.markdown(sitasi.PENGANTAR)
        gaya_sitasi = st.radio("Gaya kutipan", sitasi.GAYA, horizontal=True, key="gaya_sitasi")
        tanggal_akses = sitasi.hari_ini()
        st.code(sitasi.sitasi_proyek(gaya_sitasi, tanggal_akses), language=sitasi.bahasa_kode(gaya_sitasi),
                wrap_lines=True)
        st.markdown("**Sumber data asli**")
        st.dataframe(pd.DataFrame(sitasi.tabel_sumber()), hide_index=True, width="stretch",
                     column_config={"Tautan": st.column_config.LinkColumn("Tautan")})
        st.code(sitasi.sitasi_sumber(gaya_sitasi, tanggal_akses), language=sitasi.bahasa_kode(gaya_sitasi),
                wrap_lines=True)
        st.download_button("⬇️ Unduh semua kutipan (.bib)", sitasi.berkas_bib(tanggal_akses),
                           sitasi.nama_berkas_bib(), "application/x-bibtex", key="unduh_bib")
    with st.expander("💡 Semua tips"):
        st.caption("Tips yang sama tampil bergiliran di atas setiap tab, satu per hari.")
        st.markdown(panduan.tips_markdown(LABEL_TAB))
    with st.expander("📖 Glosarium istilah"):
        kueri_istilah = st.text_input("Cari istilah", placeholder="contoh: PAD", key="cari_istilah")
        hasil_istilah = glosarium.cari_istilah(kueri_istilah)
        if not hasil_istilah:
            st.caption("Istilah tidak ditemukan. Coba kata lain.")
        for istilah, arti in hasil_istilah:
            st.markdown(f"**{istilah}**: {arti}")

    st.markdown(
        """
        ### Dari portal pemerintah sampai peta

        ```
        Portal SIKD DJPK ──(XML per provinsi & tahun)──▶ scripts/unduh_djpk.py
                                                             │  rapikan: tingkat akun, alias, buang ganda
                                                             ▼
                                                  data/apbd_provinsi.csv  (3.600 baris)
                                                             │
        data/penduduk_provinsi.csv ───────────▶ src/analisis.tabel_lebar() ──▶ 38 provinsi × 3 tahun × indikator
        data/provinsi.geojson ────────────────▶ src/peta.buat_peta()        ──▶ choropleth Folium
                                                             │
                                                             ▼
                                                        app.py (Streamlit)
        ```

        ### Rumus yang dipakai

        | Indikator | Rumus |
        |---|---|
        | Belanja per penduduk | Belanja Daerah ÷ Penduduk |
        | Kemandirian fiskal | PAD ÷ Pendapatan Daerah × 100 % |
        | Ketergantungan pada pusat | TKD ÷ Pendapatan Daerah × 100 % |
        | Porsi belanja modal | Belanja Modal ÷ Belanja Daerah × 100 % |
        | Serapan belanja | Realisasi Belanja ÷ Anggaran Belanja × 100 % |
        | Pertumbuhan | (Nilai tahun ini ÷ Nilai tahun lalu − 1) × 100 % |

        ### Mengapa agregat per provinsi?

        Portal DJPK memungkinkan pemilihan satu pemda saja, tetapi membandingkan APBD *pemprov* antar provinsi
        bisa menyesatkan: di provinsi tertentu urusan dan uang lebih banyak berada di kabupaten/kota. Menjumlahkan
        semua pemda dalam satu provinsi memberi gambaran "berapa uang publik yang beredar di wilayah ini",
        yang lebih adil untuk peta.

        ### Yang perlu diwaspadai

        - Transfer antar daerah (pemprov → kab/kota) tercatat dua kali dalam agregat: sebagai belanja pemprov dan pendapatan kab/kota.
        - Penduduk memakai proyeksi 2025 untuk semua tahun.
        - Realisasi adalah angka yang dilaporkan pemda ke SIKD, belum tentu sama dengan laporan keuangan yang diaudit.
        - Papua 2022 masih provinsi induk sebelum pemekaran; tren 2022→2023 untuk Papua dan Papua Barat tidak dapat dibandingkan langsung.

        Bacaan lebih lanjut: `docs/BELAJAR.md` (konsep) dan `docs/LATIHAN.md` (soal latihan).
        """
    )
