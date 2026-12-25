import streamlit as st

import tampilan as t
from konfigurasi import PRIORITAS, STATUS

BATAS_SELESAI = 5

manajer = t.ambil_manajer()
semua = manajer.semua()
belum = sum(not x.selesai for x in semua)

if not semua:
    guna = [None, "Tugas yang sedang kamu kerjakan.", "Sudah dikirim, tinggal menunggu persetujuan.", "Sudah beres. Tercatat juga di Riwayat."]
    t.kepala("Papan tugas", "Tiap tugas jadi satu kartu. Geser kartunya ke kanan sampai selesai.")
    with st.container(key="papan"):
        for kolom, nama, teks in zip(st.columns(4, gap="medium"), STATUS.values(), guna):
            with kolom:
                st.html(f'<h2 class="tk-kolom">{nama}<span>0</span></h2>')
                if teks:
                    st.html(f'<p class="tk-bayang">{teks}</p>')
                elif st.button("Tambah tugas pertama", icon=":material/add:", key="tambah-pertama", width="stretch"):
                    t.dialog_tambah()
    st.stop()

warna = t.warna_matkul()
with st.container(key="kepala-papan"):
    judul, cari, matkul, prioritas = st.columns([1.35, 1, 1, 1], gap="medium", vertical_alignment="center")
judul.html(f"<h1>Papan tugas</h1><p>{belum} belum selesai dari {len(semua)} tugas</p>")
kata = cari.text_input("Cari", placeholder="Cari tugas", icon=":material/search:", label_visibility="collapsed")
pilih_matkul = matkul.multiselect(
    t.sebutan().capitalize(),
    [m for m in warna if any(x.matkul == m for x in semua)],
    placeholder=f"Semua {t.sebutan()}",
    label_visibility="collapsed",
)
pilih_prioritas = prioritas.multiselect(
    "Prioritas",
    list(PRIORITAS),
    format_func=PRIORITAS.get,
    placeholder="Semua prioritas",
    label_visibility="collapsed",
)
disaring = bool(kata.strip() or pilih_matkul or pilih_prioritas)
hasil = manajer.saring(kata, pilih_matkul, pilih_prioritas)

if not hasil:
    st.html('<p class="tk-hampa">Tidak ada tugas yang cocok. Coba kurangi saringannya.</p>')
    st.stop()

with st.container(key="papan"):
    for kolom, (status, nama) in zip(st.columns(4, gap="medium"), STATUS.items()):
        isi = [x for x in hasil if x.status == status]
        with kolom, st.container(key=f"kolom-{list(STATUS).index(status)}"):
            st.html(f'<h2 class="tk-kolom">{nama}<span>{len(isi)}</span></h2>')
            if not isi:
                pesan = "Tidak ada yang cocok" if disaring else "Belum ada tugas di sini"
                st.html(
                    f'<div class="tk-jatuhkan"><span class="geser">Seret tugas ke sini</span>'
                    f'<span class="sentuh">{pesan}</span></div>'
                )
            if status == "Complete":
                cocok = {x.id for x in isi}
                isi = [x for x in manajer.riwayat() if x.id in cocok]
                sisa = len(isi) - BATAS_SELESAI
                isi = isi[:BATAS_SELESAI]
            for tugas in isi:
                t.kartu(tugas, warna[tugas.matkul])
            if status == "Complete" and sisa > 0:
                with st.container(key="lagi"):
                    st.page_link("halaman/riwayat.py", label=f"{sisa} lagi di Riwayat", icon=":material/history:", width="stretch")

t.geser_kartu()
