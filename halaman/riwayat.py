import datetime
from collections import Counter
from html import escape
from itertools import groupby

import streamlit as st

import tampilan as t
from konfigurasi import hari_ini
from warna import gaya_warna

BATAS = 30
HARI_TAMPIL = 14

manajer = t.ambil_manajer()
kini = hari_ini()
selesai = manajer.riwayat()

if not selesai:
    with st.container(key="papan-tulis"):
        st.html("<h1>Riwayat</h1><p>Tugas yang kamu tandai selesai terkumpul di sini, lengkap dengan tanggalnya.</p>")
        rentang = [kini - datetime.timedelta(days=n) for n in range(HARI_TAMPIL - 1, -1, -1)]
        st.html(t.garis_hari({d: [] for d in rentang}, {}, "Tugas selesai 14 hari terakhir"))
    belum = len(manajer.semua())
    ajakan = f"Masih ada {belum} tugas yang menunggu, nih. Yuk, selesaikan satu!" if belum else "Yuk, mulai dari mencatat satu tugas!"
    with st.container(key="riwayat-kosong", horizontal=True, vertical_alignment="center"):
        st.html(f"<h2>Belum ada yang selesai</h2><p>{ajakan}</p>")
        if belum:
            st.page_link("halaman/hari_ini.py", label="Lihat tugas", icon=":material/today:", width="content")
        elif st.button("Tambah tugas", icon=":material/add:", key="tambah-pertama", type="primary"):
            t.dialog_tambah()
    st.html('<ul class="tk-baris-kosong" aria-hidden="true"><li></li><li></li></ul>')
    st.stop()

tercatat = [x for x in selesai if x.selesai_pada]
tepat = sum(x.selisih_selesai <= 0 for x in tercatat)
senin = kini - datetime.timedelta(days=kini.weekday())
angka = t.angka(len(selesai), "tugas selesai")
angka += t.angka(sum(x.selesai_pada >= senin for x in tercatat), "selesai minggu ini")
if tercatat:
    angka += t.angka(round(100 * tepat / len(tercatat)), "tepat waktu", "%")
warna = t.warna_matkul()
if tercatat:
    terakhir = tercatat[0]
    kalimat = f"Terakhir selesai {t.tanggal_panjang(terakhir.selesai_pada)}: {terakhir.deskripsi}"
else:
    kalimat = "Semua tugas yang sudah kamu selesaikan"

with st.container(key="papan-tulis"):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.html(f"<h1>Riwayat</h1><p>{escape(kalimat)}</p>")
        st.html(f'<div class="tk-angka">{angka}</div>', width="content")
    rentang = [kini - datetime.timedelta(days=n) for n in range(HARI_TAMPIL - 1, -1, -1)]
    per_hari = {d: [x for x in tercatat if x.selesai_pada == d] for d in rentang}
    st.html(t.garis_hari(per_hari, warna, "Tugas selesai 14 hari terakhir"))

cari, matkul = st.columns([2, 1], gap="medium")
kata = cari.text_input(
    "Cari", placeholder="Cari di riwayat", icon=":material/search:", label_visibility="collapsed", key="cari-riwayat"
)
pilihan = [m for m in warna if any(x.matkul == m for x in selesai)]
pilih = matkul.multiselect(t.sebutan().capitalize(), pilihan, placeholder=f"Semua {t.sebutan()}", label_visibility="collapsed")
cocok = {x.id for x in manajer.saring(kata, pilih)}
hasil = [x for x in selesai if x.id in cocok]


def kelompok(tugas) -> str:
    """Judul kelompok menurut kapan tugasnya selesai."""
    tanggal = tugas.selesai_pada
    if tanggal is None:
        return "Tanggal selesai tidak tercatat"
    if tanggal >= senin:
        return "Minggu ini"
    if tanggal >= senin - datetime.timedelta(days=7):
        return "Minggu lalu"
    bulan = t.BULAN[tanggal.month - 1]
    if (tanggal.year, tanggal.month) == (kini.year, kini.month):
        return f"Lebih awal di {bulan}"
    return f"{bulan} {tanggal.year}"


def ketepatan(tugas) -> str:
    selisih = tugas.selisih_selesai
    if selisih is None:
        return "<span></span>"
    if selisih > 0:
        return f'<span class="lewat">Terlambat {selisih} hari</span>'
    return f'<span class="tepat">{f"{-selisih} hari lebih awal" if selisih else "Tepat di hari deadline"}</span>'


def baris(tugas) -> None:
    tanggal = tugas.selesai_pada
    waktu = f"<time><b>{tanggal.day}</b>{t.BULAN[tanggal.month - 1][:3]}</time>" if tanggal else "<time><b>?</b></time>"
    belajar = f"{menit[tugas.id]} menit belajar" if tugas.id in menit else ""
    with st.container(key=f"riwayat-{tugas.id}", horizontal=True, vertical_alignment="center"):
        st.html(
            f'<div class="tk-riwayat" style="{gaya_warna(warna[tugas.matkul])}">{waktu}'
            f"<p><b>{escape(tugas.matkul)}</b>{escape(tugas.deskripsi)}</p>"
            f"<div><span>{belajar}</span><span>Deadline {t.tanggal_pendek(tugas.deadline)}</span>{ketepatan(tugas)}</div></div>"
        )
        st.button(
            "Buka lagi", icon=":material/undo:", key=f"buka-{tugas.id}",
            on_click=t.aksi_status, args=(tugas.id, "In Progress"),
        )  # fmt: skip


if not hasil:
    st.html('<p class="tk-hampa">Tidak ada yang cocok. Coba kata lain.</p>')
    st.stop()

menit = manajer.menit_per_tugas()
batas = st.session_state.get("batas_riwayat", BATAS)
jumlah = Counter(map(kelompok, hasil))
for judul, isi in groupby(hasil[:batas], key=kelompok):
    st.html(f'<h2 class="tk-kolom">{judul}<span>{jumlah[judul]}</span></h2>')
    with st.container(gap="xsmall"):
        for tugas in isi:
            baris(tugas)
if len(hasil) > batas:
    st.button(
        f"Tampilkan {min(BATAS, len(hasil) - batas)} lagi",
        on_click=st.session_state.update,
        kwargs={"batas_riwayat": batas + BATAS},
    )
