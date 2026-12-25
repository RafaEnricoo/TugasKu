"""Titik masuk aplikasi: streamlit run main_app.py"""

import streamlit as st

import akun
import pintu
import tampilan

st.set_page_config(page_title="TugasKu", page_icon="static/ikon.svg", layout="wide")
tampilan.pasang_gaya()

menu = [
    st.Page("halaman/hari_ini.py", title="Hari ini", icon=":material/today:", default=True),
    st.Page("halaman/papan.py", title="Papan tugas", icon=":material/view_kanban:"),
    st.Page("halaman/kalender.py", title="Kalender", icon=":material/calendar_month:"),
    st.Page("halaman/fokus.py", title="Fokus", icon=":material/timer:"),
    st.Page("halaman/riwayat.py", title="Riwayat", icon=":material/history:"),
    st.Page("halaman/ringkasan.py", title="Ringkasan", icon=":material/monitoring:"),
]
akun.lanjutkan_coba()
profil = st.Page("halaman/profil.py", title="Profil", icon=":material/person:", visibility="hidden")
belum_masuk = akun.perlu_masuk()
halaman = st.navigation([*menu, profil], position="hidden" if belum_masuk else "top")
if belum_masuk:
    st.session_state.pop("halaman", None)
    pintu.tampilkan()
    st.stop()
tampilan.ambil_manajer().segarkan()
tampilan.ingat_coba()
tampilan.siapkan_animasi(halaman.title)
tampilan.bilah_atas(menu, halaman)
tampilan.tampilkan_pesan()
with st.container(key=f"hal-{halaman.title.lower().replace(' ', '-')}"):
    halaman.run()
tampilan.lanjut_edit()
