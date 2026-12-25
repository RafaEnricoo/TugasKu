"""Halaman masuk, tampil sebelum pengguna login atau memilih mode coba."""

import streamlit as st

import akun
import coba
import tampilan

# Demo di sisi kanan. Gerakannya ada di gaya.css, bagian "halaman masuk".
PERAGA = """
<div class="tk-peraga" aria-hidden="true">
  <div class="tk-ketik"><p><span>Kuis regresi #Statistika besok !tinggi</span><i></i></p><b>Tambah</b></div>
  <div class="tk-lajur">
    <section><h2>Belum mulai</h2><div class="tk-slot"></div>
      <article style="--w:#4D8405"><b>Bahasa Inggris</b><p>Presentasi produk</p><small>Kamis<em>Sedang</em></small></article></section>
    <section><h2>Dikerjakan</h2><div class="tk-slot"></div>
      <article style="--w:#7C3AED"><b>Jaringan Komputer</b><p>Konfigurasi VLAN</p><small>Senin<em>Tinggi</em></small></article></section>
    <section><h2>Selesai</h2><div class="tk-slot"></div>
      <article class="usai" style="--w:#E11B79"><b>Sistem Tertanam</b><p><span>Laporan sensor</span></p><small>Kemarin<em>Sedang</em></small></article></section>
    <article class="tk-jalan" style="--w:#2563EB"><b>Statistika</b><p><span>Kuis regresi</span></p><small>Besok<em>Tinggi</em></small></article>
  </div>
</div>
"""


def tampilkan() -> None:
    coba.bersihkan()
    with st.container(key="pintu"):
        with st.container(key="pintu-masuk"):
            st.html(
                '<img src="app/static/logo-terang.svg" alt="TugasKu" width="201" height="62">'
                "<h1>Tugas boleh banyak,<br>kepala tetap tenang.</h1>"
                "<p>Ketik tugas sekolah atau kuliahmu dalam satu kalimat, biar TugasKu yang mengurutkan. Kamu tinggal lihat mana yang paling mepet, lalu kerjakan.</p>"
            )
            with st.container(key="pintu-tombol", gap="small"):
                if st.button("Masuk dengan Google", key="masuk-google", width="stretch"):
                    if akun.login_aktif():
                        st.login()
                    else:
                        st.session_state.belum_aktif = True
                st.button("Coba tanpa akun", key="masuk-coba", width="stretch", on_click=akun.mulai_coba)
                if st.session_state.pop("belum_aktif", False):
                    st.html('<p role="alert" class="tk-belum">Login Google belum diaktifkan. Pakai Coba tanpa akun dulu.</p>')
            st.html("<small>Mau lihat-lihat dulu? Coba pakai tugas contoh. Datanya dihapus 24 jam setelah terakhir dibuka.</small>")
        with st.container(key="pintu-peraga"):
            st.html(PERAGA)
    tampilan.ingat_coba()
    tampilan.komponen("pembuka")(key="pembuka")
