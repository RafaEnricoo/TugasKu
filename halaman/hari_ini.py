import datetime
from html import escape

import streamlit as st

import tampilan as t
from konfigurasi import hari_ini

HARI_TAMPIL = 14
MAKS_BLOK = 3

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
sepekan = [x for x in aktif if 2 <= x.sisa_hari(kini) <= 7]
nanti = [x for x in aktif if x.sisa_hari(kini) > 7]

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
    tampil = isi if len(isi) <= MAKS_BLOK else isi[: MAKS_BLOK - 1]
    blok = "".join(
        f'<i style="background:{warna[x.matkul]}" title="{escape(x.matkul)}: {escape(x.deskripsi)}">'
        f"<em>{escape(x.matkul)}</em></i>"
        for x in tampil
    )
    if len(isi) > len(tampil):
        blok += f'<i class="lagi"><em>+{len(isi) - len(tampil)} lagi</em></i>'
    kelas = "kini" if tanggal == kini else "libur" if tanggal.weekday() > 4 else ""
    return (
        f'<li class="{kelas}"><div>{blok}</div><b>{tanggal.day}</b>'
        f"<span>{t.HARI[tanggal.weekday()][:3]}</span></li>"
    )


with st.container(key="papan-tulis"):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.html(f"<h1>{t.tanggal_panjang(kini)}</h1><p>{escape(kalimat)}</p>")
        if st.button("Tambah tugas", type="primary", icon=":material/add:", key="tambah", width="content"):
            t.dialog_tambah()
    rentang = [kini + datetime.timedelta(days=i) for i in range(HARI_TAMPIL)]
    dipakai = [m for m in warna if any(x.matkul == m and x.deadline in rentang for x in aktif)]
    legenda = "".join(f'<li><i style="background:{warna[m]}"></i>{escape(m)}</li>' for m in dipakai)
    paling_banyak = max(sum(x.deadline == d for x in aktif) for d in rentang)
    baris = min(max(paling_banyak, 1), MAKS_BLOK)
    st.html(
        f'<ol class="tk-garis" style="--baris:{baris}" aria-label="Deadline 14 hari ke depan">{"".join(map(kolom_hari, rentang))}</ol>'
        f'<ul class="tk-legenda">{legenda}</ul>'
    )

papan = st.container(key="papan")
for kolom, (judul, isi, pesan_kosong) in zip(
    papan.columns(4, gap="medium"),
    [
        ("Terlambat", terlambat, "Tidak ada yang terlambat."),
        ("Hari ini dan besok", dekat, "Tidak ada deadline sampai besok."),
        ("7 hari ke depan", sepekan, "Tidak ada deadline lain sepekan ini."),
        ("Berikutnya", nanti, "Belum ada tugas untuk nanti."),
    ],
):
    with kolom:
        st.html(f'<h2 class="tk-kolom">{judul}<span>{len(isi)}</span></h2>')
        if not isi:
            st.html(f'<p class="tk-hampa">{pesan_kosong}</p>')
        for tugas in isi:
            t.kartu(tugas, warna[tugas.matkul])
