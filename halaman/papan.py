import streamlit as st

import tampilan as t
from konfigurasi import PRIORITAS, STATUS

BATAS_SELESAI = 5

manajer = t.ambil_manajer()
semua = manajer.semua()
belum = sum(not x.selesai for x in semua)
t.kepala("Papan tugas", f"{belum} belum selesai dari {len(semua)} tugas" if semua else "")

if not semua:
    t.kosong()
    st.stop()

warna = t.warna_matkul()
cari, matkul, prioritas = st.columns(3, gap="medium")
kata = cari.text_input("Cari", placeholder="Cari tugas atau mata kuliah", icon=":material/search:", label_visibility="collapsed")
pilih_matkul = matkul.multiselect("Mata kuliah", list(warna), placeholder="Semua mata kuliah", label_visibility="collapsed")
pilih_prioritas = prioritas.multiselect(
    "Prioritas",
    list(PRIORITAS),
    format_func=PRIORITAS.get,
    placeholder="Semua prioritas",
    label_visibility="collapsed",
)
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
                st.html('<p class="tk-hampa">Kosong</p>')
            if status == "Complete":
                isi.reverse()
                if len(isi) > BATAS_SELESAI and not st.session_state.get("semua_selesai"):
                    sisa = len(isi) - BATAS_SELESAI
                    isi = isi[:BATAS_SELESAI]
                else:
                    sisa = 0
            for tugas in isi:
                t.kartu(tugas, warna[tugas.matkul])
            if status == "Complete" and sisa:
                st.button(
                    f"Tampilkan {sisa} lagi",
                    width="stretch",
                    on_click=st.session_state.update,
                    kwargs={"semua_selesai": True},
                )

t.geser_kartu()
