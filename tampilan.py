"""Bagian tampilan yang dipakai bersama oleh semua halaman."""

import datetime
import tempfile
from collections.abc import Callable
from html import escape
from pathlib import Path

import streamlit as st

from data_contoh import isi_data_contoh
from database import Database
from konfigurasi import (
    DIREKTORI,
    LOKASI_DB,
    MODE_DEMO,
    PRIORITAS,
    PRIORITAS_AWAL,
    STATUS,
    STATUS_AWAL,
    hari_ini,
)
from manajer_tugas import ManajerTugas
from model import Tugas

HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]  # fmt: skip

# Warna pembatas binder. Mata kuliah kesembilan dan seterusnya memakai abu-abu.
WARNA_MATKUL = ["#2F6FDE", "#D9480F", "#7A4FD0", "#0E8A7D", "#C2307A", "#8A6A00", "#4D7C0F", "#A33A3A"]
WARNA_LAIN = "#5E6E67"

# Tulisan tombol untuk memindahkan tugas ke status berikutnya.
LANJUT = {"In Progress": "Kerjakan", "Need Approval": "Ajukan"}


def pasang_gaya() -> None:
    st.logo(str(DIREKTORI / "static" / "logo.svg"), size="large")
    st.html(DIREKTORI / "static" / "gaya.css")


def ambil_manajer() -> ManajerTugas:
    """Satu manajer per sesi. Pada mode demo, databasenya juga satu per sesi."""
    if "manajer" not in st.session_state:
        if MODE_DEMO:
            st.session_state.folder_demo = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
            lokasi = Path(st.session_state.folder_demo.name) / "demo.db"
        else:
            lokasi = LOKASI_DB
        st.session_state.manajer = ManajerTugas(Database(lokasi))
        if MODE_DEMO:
            isi_data_contoh(st.session_state.manajer, hari_ini())
    return st.session_state.manajer


# ---------- teks ----------


def tanggal_pendek(tanggal: datetime.date) -> str:
    return f"{tanggal.day} {BULAN[tanggal.month - 1][:3]}"


def tanggal_panjang(tanggal: datetime.date) -> str:
    return f"{HARI[tanggal.weekday()]}, {tanggal.day} {BULAN[tanggal.month - 1]}"


def teks_deadline(tugas: Tugas) -> tuple[str, str]:
    """Teks deadline dan kelas CSS-nya."""
    sisa = tugas.sisa_hari(hari_ini())
    if tugas.selesai:
        return tanggal_pendek(tugas.deadline), "usai"
    if sisa < 0:
        return f"Terlambat {-sisa} hari", "lewat"
    if sisa == 0:
        return "Hari ini", "dekat"
    if sisa == 1:
        return "Besok", "dekat"
    if sisa < 7:
        return f"{HARI[tugas.deadline.weekday()]}, {sisa} hari lagi", ""
    return f"{tanggal_pendek(tugas.deadline)}, {sisa} hari lagi", ""


def warna_matkul() -> dict[str, str]:
    """Warna tetap untuk tiap mata kuliah, tidak berubah saat daftar disaring."""
    daftar = ambil_manajer().daftar_matkul()
    return {m: WARNA_MATKUL[i] if i < len(WARNA_MATKUL) else WARNA_LAIN for i, m in enumerate(daftar)}


# ---------- pesan ----------


def pesan(teks: str) -> None:
    """Simpan pesan supaya tetap muncul setelah halaman dimuat ulang."""
    st.session_state.pesan = teks


def tampilkan_pesan() -> None:
    if teks := st.session_state.pop("pesan", None):
        st.toast(teks, icon=":material/check_circle:")


# ---------- aksi ----------


def aksi_status(id_tugas: int, status: str) -> None:
    if ambil_manajer().ubah_status(id_tugas, status):
        pesan(f"Tugas dipindah ke {STATUS[status]}.")


def isi_contoh() -> None:
    jumlah = isi_data_contoh(ambil_manajer(), hari_ini())
    pesan(f"{jumlah} tugas contoh ditambahkan.")


def _formulir(tugas: Tugas | None) -> None:
    manajer = ambil_manajer()
    daftar = manajer.daftar_matkul()
    with st.form("formulir_tugas", border=False):
        matkul = st.selectbox(
            "Mata kuliah",
            daftar,
            index=daftar.index(tugas.matkul) if tugas else None,
            placeholder="Pilih atau ketik nama baru",
            accept_new_options=True,
        )
        deskripsi = st.text_input(
            "Tugas", value=tugas.deskripsi if tugas else "", placeholder="Contoh: Laporan jobsheet 6"
        )
        kiri, kanan = st.columns(2)
        deadline = kiri.date_input("Deadline", value=tugas.deadline if tugas else hari_ini(), format="DD/MM/YYYY")
        status = kanan.selectbox(
            "Status",
            list(STATUS),
            index=list(STATUS).index(tugas.status if tugas else STATUS_AWAL),
            format_func=STATUS.get,
        )
        prioritas = st.segmented_control(
            "Prioritas",
            list(PRIORITAS),
            default=tugas.prioritas if tugas else PRIORITAS_AWAL,
            format_func=PRIORITAS.get,
            width="stretch",
            required=True,
        )
        if st.form_submit_button("Simpan tugas", type="primary", width="stretch"):
            try:
                baru = Tugas(matkul, deskripsi, deadline, prioritas, status, tugas.id if tugas else None)
            except ValueError as galat:
                st.error(str(galat))
                return
            if tugas:
                manajer.ubah(baru)
                pesan("Perubahan disimpan.")
            else:
                manajer.tambah(baru)
                pesan("Tugas ditambahkan.")
            st.rerun()


@st.dialog("Tambah tugas")
def dialog_tambah() -> None:
    _formulir(None)


@st.dialog("Edit tugas")
def dialog_edit(tugas: Tugas) -> None:
    _formulir(tugas)


@st.dialog("Hapus tugas ini?")
def dialog_hapus(tugas: Tugas) -> None:
    st.markdown(f"**{escape(tugas.matkul)}**")
    st.text(tugas.deskripsi)
    st.caption("Tugas yang sudah dihapus tidak bisa dikembalikan.")
    batal, hapus = st.columns(2)
    if batal.button("Batal", width="stretch"):
        st.rerun()
    if hapus.button("Hapus tugas", type="primary", width="stretch", key="yakin-hapus"):
        ambil_manajer().hapus(tugas.id)
        pesan("Tugas dihapus.")
        st.rerun()


# ---------- komponen ----------


def kepala(judul: str, keterangan: str = "", tombol_lain: Callable[[], None] | None = None) -> None:
    """Judul halaman dengan tombol tambah, dan tombol lain bila ada, di kanannya."""
    with st.container(horizontal=True, vertical_alignment="center", key="kepala"):
        st.html(f"<h1>{escape(judul)}</h1><p>{escape(keterangan)}</p>")
        if tombol_lain:
            tombol_lain()
        if st.button("Tambah tugas", type="primary", icon=":material/add:", key="tambah", width="content"):
            dialog_tambah()


def kosong() -> None:
    """Dipakai saat belum ada satu pun tugas."""
    with st.container(key="kosong"):
        st.html(
            "<h2>Belum ada tugas</h2>"
            "<p>Catat tugas pertamamu, atau isi dengan data contoh untuk melihat cara kerjanya.</p>"
        )
        with st.container(horizontal=True, horizontal_alignment="center"):
            if st.button("Tambah tugas", type="primary", icon=":material/add:", key="tambah-pertama"):
                dialog_tambah()
            st.button("Isi data contoh", icon=":material/dataset:", on_click=isi_contoh)


def kartu(tugas: Tugas, warna: str) -> None:
    """Satu tugas beserta tombolnya."""
    teks, kelas = teks_deadline(tugas)
    with st.container(key=f"kartu-{tugas.id}", gap="small"):
        st.html(
            f'<div class="tk-tab" style="background:{warna}">{escape(tugas.matkul)}</div>'
            f'<p class="tk-isi {"tk-usai" if tugas.selesai else ""}">{escape(tugas.deskripsi)}</p>'
            f'<p class="tk-info"><span class="tk-tgl {kelas}">{teks}</span>'
            f'<span class="tk-pri {tugas.prioritas.lower()}">{PRIORITAS[tugas.prioritas]}</span></p>'
        )
        with st.container(horizontal=True, gap="xsmall", vertical_alignment="center"):
            if tugas.selesai:
                st.button(
                    "Buka lagi", icon=":material/undo:", key=f"buka-{tugas.id}",
                    on_click=aksi_status, args=(tugas.id, "In Progress"),
                )  # fmt: skip
            else:
                st.button(
                    "Selesai", icon=":material/check:", key=f"selesai-{tugas.id}",
                    on_click=aksi_status, args=(tugas.id, "Complete"),
                )  # fmt: skip
                lanjut = tugas.status_berikutnya
                if lanjut != "Complete":
                    st.button(
                        LANJUT[lanjut], key=f"lanjut-{tugas.id}",
                        help=f"Pindah ke {STATUS[lanjut]}",
                        on_click=aksi_status, args=(tugas.id, lanjut),
                    )  # fmt: skip
            if st.button("", icon=":material/edit:", key=f"edit-{tugas.id}", help="Edit tugas"):
                dialog_edit(tugas)
            if st.button("", icon=":material/delete:", key=f"hapus-{tugas.id}", help="Hapus tugas"):
                dialog_hapus(tugas)
