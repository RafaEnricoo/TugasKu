"""Siapa yang sedang memakai aplikasi: akun Google, mode coba, atau komputer sendiri."""

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

import coba
import konfigurasi
from database import KOLOM_TAMBAHAN, TABEL


def login_aktif() -> bool:
    """Login Google menyala jika kedua kodenya sudah diisi di bagian [auth] secrets.toml."""
    try:
        auth = st.secrets.get("auth", {})
        return bool(auth.get("client_id") and auth.get("client_secret"))
    except StreamlitSecretNotFoundError:
        return False


@st.cache_resource(show_spinner=False)
def _buka_online(alamat: str, password: str, susunan: str):
    """`susunan` membuat database dibuka ulang, dan kolom barunya ditambahkan, setiap kali tabelnya berubah."""
    from database_online import DatabaseOnline

    return DatabaseOnline(alamat, password)


def database_online():
    """Database bersama untuk semua akun, atau None jika bagian [database] di secrets.toml belum diisi."""
    try:
        isi = st.secrets.get("database", {})
    except StreamlitSecretNotFoundError:
        return None
    if not (isi.get("url") and isi.get("password")):
        return None
    return _buka_online(isi["url"], isi["password"], repr((TABEL, KOLOM_TAMBAHAN)))


def sedang_coba() -> bool:
    return "coba" in st.session_state


def lanjutkan_coba() -> None:
    """Buka lagi papan coba milik browser ini setelah halamannya dimuat ulang."""
    if sedang_coba() or sudah_masuk() or st.session_state.get("coba_ditutup"):
        return
    kode = st.context.cookies.get(coba.KUE, "")
    if (login_aktif() or konfigurasi.MODE_DEMO) and coba.masih_ada(kode):
        st.session_state.coba = kode


def sudah_masuk() -> bool:
    return login_aktif() and st.user.is_logged_in


def perlu_masuk() -> bool:
    """Di komputer sendiri, tanpa login dan tanpa mode demo, aplikasi langsung terbuka."""
    if sedang_coba() or sudah_masuk():
        return False
    return login_aktif() or konfigurasi.MODE_DEMO


def pemilik() -> str:
    """Penanda pemilik data. `sub` adalah nomor tetap dari Google, tidak berubah walau emailnya diganti."""
    return st.user["sub"] if sudah_masuk() else ""


def mulai_coba() -> None:
    st.session_state.pop("manajer", None)
    st.session_state.coba = coba.kode_baru()


def keluar() -> None:
    st.session_state.pop("manajer", None)
    if kode := st.session_state.pop("coba", ""):
        coba.hapus(kode)
        # Cookie yang dibaca server baru berubah setelah halaman dimuat ulang, jadi penutupannya dicatat di sini.
        st.session_state.coba_ditutup = True
        return
    st.logout()
