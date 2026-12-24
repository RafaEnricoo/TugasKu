import datetime
from html import escape
from itertools import groupby

import streamlit as st

import tampilan as t
from konfigurasi import hari_ini

BATAS = 30

manajer = t.ambil_manajer()
kini = hari_ini()
selesai = manajer.riwayat()
t.kepala("Riwayat", "Semua tugas yang sudah kamu selesaikan" if selesai else "")

if not selesai:
    st.html('<p class="tk-hampa">Belum ada tugas yang selesai. Tugas yang kamu tandai selesai akan tercatat di sini.</p>')
    st.stop()

tercatat = [x for x in selesai if x.selesai_pada]
tepat = sum(x.selisih_selesai <= 0 for x in tercatat)
senin = kini - datetime.timedelta(days=kini.weekday())
angka = [(len(selesai), "tugas selesai"), (sum(x.selesai_pada >= senin for x in tercatat), "selesai minggu ini")]
if tercatat:
    angka.append((f"{round(100 * tepat / len(tercatat))}%", "tepat waktu"))
st.html('<div class="tk-angka">' + "".join(f"<div><b>{n}</b>{teks}</div>" for n, teks in angka) + "</div>")

warna = t.warna_matkul()
cari, matkul = st.columns([2, 1], gap="medium")
kata = cari.text_input(
    "Cari", placeholder="Cari di riwayat", icon=":material/search:", label_visibility="collapsed", key="cari-riwayat"
)
pilihan = [m for m in warna if any(x.matkul == m for x in selesai)]
pilih = matkul.multiselect("Mata kuliah", pilihan, placeholder="Semua mata kuliah", label_visibility="collapsed")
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
    return f"{t.BULAN[tanggal.month - 1]} {tanggal.year}"


def ketepatan(tugas) -> str:
    if tugas.selesai_pada is None:
        return f"<span>Deadline {t.tanggal_pendek(tugas.deadline)}</span>"
    selisih = tugas.selisih_selesai
    if selisih > 0:
        return f'<span class="lewat">Terlambat {selisih} hari</span>'
    return f"<span>{f'{-selisih} hari lebih awal' if selisih else 'Tepat di hari deadline'}</span>"


def baris(tugas) -> None:
    tanggal = tugas.selesai_pada
    waktu = f"<time><b>{tanggal.day}</b>{t.BULAN[tanggal.month - 1][:3]}</time>" if tanggal else "<time><b>?</b></time>"
    belajar = f"<span>{menit[tugas.id]} menit belajar</span>" if tugas.id in menit else ""
    with st.container(key=f"riwayat-{tugas.id}", horizontal=True, vertical_alignment="center"):
        st.html(
            f'<div class="tk-riwayat" style="--w:{warna[tugas.matkul]}">{waktu}'
            f"<p><b>{escape(tugas.matkul)}</b>{escape(tugas.deskripsi)}</p>"
            f"<div>{ketepatan(tugas)}{belajar}</div></div>"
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
for judul, isi in groupby(hasil[:batas], key=kelompok):
    st.html(f'<h2 class="tk-kolom">{judul}</h2>')
    with st.container(gap="xsmall"):
        for tugas in isi:
            baris(tugas)
if len(hasil) > batas:
    st.button(
        f"Tampilkan {min(BATAS, len(hasil) - batas)} lagi",
        on_click=st.session_state.update,
        kwargs={"batas_riwayat": batas + BATAS},
    )
