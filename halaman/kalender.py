import calendar
import datetime
from html import escape

import streamlit as st

import tampilan as t
from ekspor import buat_ics
from konfigurasi import WIB, hari_ini
from warna import gaya_warna

manajer = t.ambil_manajer()
semua = manajer.semua()
kini = hari_ini()

awal = st.session_state.setdefault("bulan", kini.replace(day=1))


def geser(langkah: int) -> None:
    st.session_state.arah = "maju" if langkah > 0 else "mundur"
    urutan = awal.year * 12 + awal.month - 1 + langkah
    st.session_state.bulan = datetime.date(urutan // 12, urutan % 12 + 1, 1)


def ke_bulan_ini() -> None:
    st.session_state.bulan = kini.replace(day=1)


def tombol_simpan() -> None:
    st.download_button(
        "Simpan ke kalender HP",
        buat_ics(semua, datetime.datetime.now(WIB)),
        file_name="tugasku.ics",
        mime="text/calendar",
        icon=":material/event_upcoming:",
        help="Berkas .ics untuk Google Calendar, Outlook, atau kalender HP",
        width="content",
        on_click="ignore",
    )


def navigasi() -> None:
    if semua:
        tombol_simpan()
    with st.container(horizontal=True, gap="xsmall", width="content", key="geser"):
        st.button("", icon=":material/chevron_left:", help="Bulan sebelumnya", key="mundur", on_click=geser, args=(-1,))
        st.button("Bulan ini", key="kini", on_click=ke_bulan_ini)
        st.button("", icon=":material/chevron_right:", help="Bulan berikutnya", key="maju", on_click=geser, args=(1,))


bulan_ini = [x for x in semua if (x.deadline.year, x.deadline.month) == (awal.year, awal.month)]
usai = sum(x.selesai for x in bulan_ini)
if not semua:
    kalimat = "Klik sebuah tanggal untuk mencatat deadline di hari itu."
elif not bulan_ini:
    kalimat = "Belum ada deadline bulan ini, nih. Masih longgar!"
elif usai == len(bulan_ini):
    kalimat = f"{len(bulan_ini)} deadline, semuanya sudah selesai. Mantap!"
else:
    kalimat = f"{len(bulan_ini)} deadline, {usai} sudah selesai."

warna = t.warna_matkul()
tampil = list(calendar.Calendar().itermonthdates(awal.year, awal.month))
# Urutan muncul menurut tanggal, untuk animasi masuk.
urutan = {x.id: n for n, x in enumerate(x for x in semua if tampil[0] <= x.deadline <= tampil[-1])}


def sel(tanggal: datetime.date) -> str:
    isi = [x for x in semua if x.deadline == tanggal]
    kelas = ["luar"] if tanggal.month != awal.month else []
    kelas += ["kini"] if tanggal == kini else ["lalu"] if tanggal < kini else []
    # Di HP, hari yang hampa disembunyikan. Selama belum ada tugas, hari mendatang tetap tampil supaya bisa diklik.
    if not isi and (semua or tanggal < kini or tanggal.month != awal.month):
        kelas.append("hampa")
    tugas = "".join(
        f'<li class="{"usai" if x.selesai else "lewat" if x.terlambat(kini) else ""}" '
        f'style="{gaya_warna(warna[x.matkul])};--n:{urutan[x.id]}"><button data-tugas="{x.id}">'
        f"<b>{escape(x.matkul)}</b><span>{escape(x.deskripsi)}</span></button></li>"
        for x in isi
    )
    return (
        f'<div class="{" ".join(kelas)}" data-tanggal="{tanggal.isoformat()}">'
        f"<time>{tanggal.day}<span> {t.HARI[tanggal.weekday()]}</span></time>"
        f'<button class="tambah" aria-label="Tambah tugas {t.tanggal_panjang(tanggal)}">+</button>'
        f"<ul>{tugas}</ul></div>"
    )


with st.container(key="papan-tulis"):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.html(f"<h1>{t.BULAN[awal.month - 1]} {awal.year}</h1><p>{kalimat}</p>")
        navigasi()
    hari = "".join(f'<b class="{"kini" if n == kini.weekday() else ""}">{h}</b>' for n, h in enumerate(t.HARI))
    isi = "".join(sel(x) for x in tampil)
    arah = st.session_state.pop("arah", "")
    st.html(f'<div class="tk-kal {arah}"><div class="tk-hari">{hari}</div><div class="tk-bulan">{isi}</div></div>')

klik = t.komponen("kalender")(
    key="klik-kalender", height=1, on_tugas_change=lambda: None, on_tanggal_change=lambda: None
)
if klik.tugas:
    t.dialog_rincian(int(klik.tugas))
elif klik.tanggal:
    t.dialog_tambah(datetime.date.fromisoformat(klik.tanggal))
