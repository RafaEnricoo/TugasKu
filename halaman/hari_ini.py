import datetime
from html import escape

import streamlit as st

import tampilan as t
from konfigurasi import hari_ini

HARI_TAMPIL = 14

manajer = t.ambil_manajer()
semua = manajer.semua()
aktif = [x for x in semua if not x.selesai]
kini = hari_ini()

if not semua:
    t.kepala("Hari ini", t.tanggal_panjang(kini))
    t.kosong()
    st.stop()

warna = t.warna_matkul()
terlambat = [x for x in aktif if x.terlambat(kini)]
dekat = [x for x in aktif if 0 <= x.sisa_hari(kini) <= 1]
minggu = [x for x in aktif if 2 <= x.sisa_hari(kini) <= 7]

if terlambat:
    kalimat = f"{len(terlambat)} tugas terlambat. Mulai dari {terlambat[0].matkul}."
elif dekat:
    kalimat = f"{len(dekat)} tugas untuk hari ini dan besok."
elif aktif:
    kalimat = f"Aman. Deadline terdekat {t.tanggal_panjang(aktif[0].deadline)}."
else:
    kalimat = "Semua tugas selesai."


def kolom_hari(tanggal: datetime.date) -> str:
    isi = [x for x in aktif if x.deadline == tanggal]
    blok = "".join(
        f'<i style="background:{warna[x.matkul]}" title="{escape(x.matkul)}: {escape(x.deskripsi)}"></i>' for x in isi
    )
    kelas = "kini" if tanggal == kini else "libur" if tanggal.weekday() > 4 else ""
    return (
        f'<li class="{kelas}"><div>{blok}</div><b>{tanggal.day}</b>'
        f"<span>{t.HARI[tanggal.weekday()][:3]}</span></li>"
    )


with st.container(key="papan-tulis"):
    with st.container(horizontal=True, vertical_alignment="top"):
        st.html(f"<h1>{t.tanggal_panjang(kini)}</h1><p>{escape(kalimat)}</p>")
        if st.button("Tambah tugas", type="primary", icon=":material/add:", key="tambah", width="content"):
            t.dialog_tambah()
    rentang = [kini + datetime.timedelta(days=i) for i in range(HARI_TAMPIL)]
    dipakai = [m for m in warna if any(x.matkul == m and x.deadline in rentang for x in aktif)]
    legenda = "".join(f'<li><i style="background:{warna[m]}"></i>{escape(m)}</li>' for m in dipakai)
    st.html(
        f'<ol class="tk-garis" aria-label="Deadline 14 hari ke depan">{"".join(map(kolom_hari, rentang))}</ol>'
        f'<ul class="tk-legenda">{legenda}</ul>'
    )

for kolom, (judul, isi, pesan_kosong) in zip(
    st.columns(3, gap="medium"),
    [
        ("Terlambat", terlambat, "Tidak ada yang terlambat."),
        ("Hari ini dan besok", dekat, "Tidak ada deadline sampai besok."),
        ("Minggu ini", minggu, "Belum ada deadline lain minggu ini."),
    ],
):
    with kolom:
        st.html(f'<h2 class="tk-kolom">{judul}<span>{len(isi)}</span></h2>')
        if not isi:
            st.html(f'<p class="tk-hampa">{pesan_kosong}</p>')
        for tugas in isi:
            t.kartu(tugas, warna[tugas.matkul])
