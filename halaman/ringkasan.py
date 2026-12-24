import datetime

import altair as alt
import pandas as pd
import streamlit as st

import tampilan as t
from konfigurasi import PRIORITAS, STATUS, STATUS_SELESAI, hari_ini

HIJAU, KUNING, ABU = "#12604A", "#E0A800", "#53655D"

manajer = t.ambil_manajer()
semua = manajer.semua()
kini = hari_ini()
t.kepala("Ringkasan", "Beban dan kemajuan semua tugas" if semua else "")

if not semua:
    t.kosong()
    st.stop()

tabel = manajer.tabel()
tabel["Keadaan"] = tabel["Status"].eq(STATUS[STATUS_SELESAI]).map({True: "Selesai", False: "Belum selesai"})
selesai = sum(x.selesai for x in semua)
terlambat = sum(x.terlambat(kini) for x in semua)
sepekan = sum(not x.selesai and 0 <= x.sisa_hari(kini) <= 7 for x in semua)

st.html(
    '<div class="tk-angka">'
    f"<div><b>{selesai / len(semua):.0%}</b>{selesai} dari {len(semua)} tugas selesai</div>"
    f"<div><b>{sepekan}</b>deadline 7 hari ke depan</div>"
    f'<div class="{"lewat" if terlambat else ""}"><b>{terlambat}</b>tugas terlambat</div>'
    "</div>"
)

WARNA = alt.Color(
    "Keadaan:N",
    scale=alt.Scale(domain=["Selesai", "Belum selesai"], range=[HIJAU, KUNING]),
    legend=alt.Legend(orient="top", title=None),
)
URUT = alt.Order("Keadaan:N", sort="descending")


def rapikan(grafik: alt.Chart, tinggi: int) -> alt.Chart:
    return (
        grafik.properties(height=tinggi, background="transparent")
        .configure_view(stroke=None)
        .configure_axis(labelColor=ABU, gridColor="#E3EAE5", domainColor="#A9BDB2", ticks=False, labelFontSize=13)
        .configure_legend(labelFontSize=13, labelColor="#14231E", symbolType="square")
    )


kiri, kanan = st.columns(2, gap="medium")
with kiri, st.container(key="grafik-minggu"):
    st.html("<h2>Beban per minggu</h2><p>Jumlah deadline, dihitung mulai Senin</p>")
    senin = tabel["Deadline"].map(lambda d: d - datetime.timedelta(days=d.weekday()))
    minggu = tabel.assign(Senin=senin).groupby(["Senin", "Keadaan"]).size().reset_index(name="Jumlah")
    # Hanya minggu di sekitar sekarang supaya grafik tetap terbaca saat datanya banyak.
    batas = [kini + datetime.timedelta(weeks=n) for n in (-5, 5)]
    minggu = minggu[minggu["Senin"].between(*batas)]
    minggu["Minggu"] = minggu["Senin"].map(t.tanggal_pendek)
    if minggu.empty:
        st.html('<p class="tk-hampa">Tidak ada deadline di sekitar minggu ini.</p>')
    else:
        st.altair_chart(
            rapikan(
                alt.Chart(minggu)
                .mark_bar(size=48, stroke="#fff", strokeWidth=2)
                .encode(
                    x=alt.X("Minggu:N", sort=list(dict.fromkeys(minggu["Minggu"])), title=None, axis=alt.Axis(labelAngle=0)),
                    y=alt.Y("Jumlah:Q", title=None, axis=alt.Axis(tickMinStep=1, format="d")),
                    color=WARNA,
                    order=URUT,
                    tooltip=[alt.Tooltip("Minggu:N", title="Minggu mulai"), "Keadaan:N", "Jumlah:Q"],
                ),
                300,
            ),
            width="stretch",
            theme=None,
        )

with kanan, st.container(key="grafik-matkul"):
    st.html("<h2>Kemajuan per mata kuliah</h2><p>Mata kuliah dengan sisa terbanyak di atas</p>")
    matkul = tabel.groupby(["Mata kuliah", "Keadaan"]).size().reset_index(name="Jumlah")
    sisa = tabel[tabel["Keadaan"].eq("Belum selesai")]["Mata kuliah"].value_counts()
    urutan = sorted(tabel["Mata kuliah"].unique(), key=lambda m: -sisa.get(m, 0))
    st.altair_chart(
        rapikan(
            alt.Chart(matkul)
            .mark_bar(size=22, stroke="#fff", strokeWidth=2)
            .encode(
                y=alt.Y("Mata kuliah:N", sort=urutan, title=None, axis=alt.Axis(labelLimit=240, domain=False)),
                x=alt.X("Jumlah:Q", title=None, axis=alt.Axis(tickMinStep=1, format="d")),
                color=WARNA,
                order=URUT,
                tooltip=["Mata kuliah:N", "Keadaan:N", "Jumlah:Q"],
            ),
            max(300, 38 * len(urutan)),
        ),
        width="stretch",
        theme=None,
    )

st.html('<h2 style="font-size:1.200rem;margin-top:1rem">Status dan prioritas</h2>')
silang = pd.crosstab(tabel["Prioritas"], tabel["Status"]).reindex(
    index=PRIORITAS.values(), columns=STATUS.values(), fill_value=0
)
silang["Total"] = silang.sum(axis=1)
st.table(silang)

st.download_button(
    "Unduh semua tugas (CSV)",
    tabel.drop(columns="Keadaan").to_csv(index=False).encode("utf-8-sig"),
    file_name=f"tugasku-{kini.isoformat()}.csv",
    mime="text/csv",
    icon=":material/download:",
)
