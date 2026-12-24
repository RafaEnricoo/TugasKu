import calendar
import datetime
from html import escape

import streamlit as st

import tampilan as t
from ekspor import buat_ics
from konfigurasi import WIB, hari_ini

manajer = t.ambil_manajer()
semua = manajer.semua()
kini = hari_ini()

if not semua:
    t.kepala("Kalender")
    t.kosong()
    st.stop()

awal = st.session_state.setdefault("bulan", kini.replace(day=1))


def geser(langkah: int) -> None:
    st.session_state.arah = "maju" if langkah > 0 else "mundur"
    urutan = awal.year * 12 + awal.month - 1 + langkah
    st.session_state.bulan = datetime.date(urutan // 12, urutan % 12 + 1, 1)


def ke_bulan_ini() -> None:
    st.session_state.bulan = kini.replace(day=1)


def navigasi() -> None:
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
    with st.container(horizontal=True, gap="xsmall", width="content", key="geser"):
        st.button("", icon=":material/chevron_left:", help="Bulan sebelumnya", key="mundur", on_click=geser, args=(-1,))
        st.button("Bulan ini", key="kini", on_click=ke_bulan_ini)
        st.button("", icon=":material/chevron_right:", help="Bulan berikutnya", key="maju", on_click=geser, args=(1,))


bulan_ini = [x for x in semua if (x.deadline.year, x.deadline.month) == (awal.year, awal.month)]
t.kepala(f"{t.BULAN[awal.month - 1]} {awal.year}", f"{len(bulan_ini)} deadline bulan ini", navigasi)

warna = t.warna_matkul()


# Urutan muncul menurut tanggal, untuk animasi masuk.
tampil = list(calendar.Calendar().itermonthdates(awal.year, awal.month))
urutan = {x.id: n for n, x in enumerate(x for x in semua if tampil[0] <= x.deadline <= tampil[-1])}


def sel(tanggal: datetime.date) -> str:
    isi = [x for x in semua if x.deadline == tanggal]
    kelas = ["luar"] if tanggal.month != awal.month else []
    kelas += ["kini"] if tanggal == kini else []
    kelas += [] if isi else ["hampa"]
    tugas = "".join(
        f'<li class="{"usai" if x.selesai else "lewat" if x.terlambat(kini) else ""}" '
        f'style="--w:{warna[x.matkul]};--n:{urutan[x.id]}" title="{escape(x.matkul)}: {escape(x.deskripsi)}">'
        f"<b>{escape(x.matkul)}</b>{escape(x.deskripsi)}</li>"
        for x in isi
    )
    return (
        f'<div class="{" ".join(kelas)}"><time>{tanggal.day}<span> {t.HARI[tanggal.weekday()]}</span></time>'
        f"<ul>{tugas}</ul></div>"
    )


hari = "".join(f"<b>{h}</b>" for h in t.HARI)
isi = "".join(sel(x) for x in tampil)
arah = st.session_state.pop("arah", "")
st.html(f'<div class="tk-kal {arah}"><div class="tk-hari">{hari}</div><div class="tk-bulan">{isi}</div></div>')
