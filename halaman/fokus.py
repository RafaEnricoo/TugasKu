import datetime
from html import escape

import streamlit as st

import tampilan as t
from konfigurasi import hari_ini

manajer = t.ambil_manajer()
semua = manajer.semua()
aktif = [x for x in semua if not x.selesai]
kini = hari_ini()


def catat() -> None:
    hasil = st.session_state["timer"].usai
    if not hasil:
        return
    if manajer.catat_fokus(int(hasil["id"]), int(hasil["menit"]), kini):
        t.pesan(f"{hasil['menit']} menit belajar dicatat.")
    else:
        t.pesan("Belum sampai satu menit, jadi tidak dicatat.")


t.kepala("Fokus", "Pilih satu tugas, nyalakan timer, kerjakan sampai bunyi" if aktif else "")
if not semua:
    t.kosong()
    st.stop()
if not aktif:
    st.html('<p class="tk-hampa">Semua tugas sudah selesai.</p>')
    st.stop()

nama = {x.id: f"{x.matkul}: {x.deskripsi}" for x in aktif}
awal = st.session_state.pop("fokus_ke", None)
if awal in nama:
    st.session_state.tugas_fokus = awal
elif st.session_state.get("tugas_fokus") not in nama:
    st.session_state.tugas_fokus = aktif[0].id

kiri, kanan = st.columns([3, 2], gap="large")
with kanan:
    pilihan = st.selectbox("Tugas yang dikerjakan", list(nama), format_func=nama.get, key="tugas_fokus")
    tugas = manajer.cari(pilihan)
    t.rincian(tugas)
    st.button(
        "Tandai selesai", icon=":material/check:", key=f"selesai-{tugas.id}",
        on_click=t.aksi_status, args=(tugas.id, "Complete"),
    )  # fmt: skip
with kiri:
    t.komponen("fokus")(key="timer", data={"id": tugas.id, "nama": nama[tugas.id]}, on_usai_change=catat)
    sesi = [s for s in manajer.sesi_fokus(kini - datetime.timedelta(days=6)) if s.tanggal <= kini]
    sesi_kini = [s for s in sesi if s.tanggal == kini]
    st.html(
        '<div class="tk-angka">'
        f"<div><b>{sum(s.menit for s in sesi_kini)}</b>menit hari ini</div>"
        f"<div><b>{len(sesi_kini)}</b>sesi hari ini</div>"
        f"<div><b>{sum(s.menit for s in sesi)}</b>menit 7 hari terakhir</div></div>"
    )
