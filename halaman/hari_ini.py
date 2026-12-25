import datetime
from html import escape

import streamlit as st

import tampilan as t
from konfigurasi import hari_ini

HARI_TAMPIL = 14

manajer = t.ambil_manajer()
semua = manajer.semua()
aktif = [x for x in semua if not x.selesai]
kini = hari_ini()

warna = t.warna_matkul()
terlambat = [x for x in aktif if x.terlambat(kini)]
dekat = [x for x in aktif if 0 <= x.sisa_hari(kini) <= 1]
# Tugas yang baru diselesaikan tetap terlihat sebentar, jadi masih bisa dibuka lagi.
terlihat = [x for x in semua if not x.selesai or x.id == st.session_state.sorot]

if not semua:
    kalimat = "Papanmu masih kosong, nih! Yuk, tulis tugas pertamamu."
elif terlambat:
    kalimat = f"Ada {len(terlambat)} tugas yang terlambat, nih. Kejar {terlambat[0].matkul} dulu, yuk!"
elif dekat:
    kalimat = f"Ada {len(dekat)} tugas buat hari ini dan besok. Yuk, cicil sekarang!"
elif aktif:
    kalimat = f"Masih aman, nih! Deadline terdekat {t.tanggal_panjang(aktif[0].deadline)}."
else:
    kalimat = "Yeay, semua tugas selesai! Waktunya istirahat."


def rentang_hari(awal: int, akhir: int) -> list:
    return [x for x in terlihat if awal <= x.sisa_hari(kini) <= akhir]


def contoh_kalimat() -> None:
    """Contoh yang bisa diklik untuk mengisi kotak tulis cepat, sampai ada tugas pertama."""
    with st.container(key="contoh", horizontal=True, vertical_alignment="center", gap="small"):
        st.html("<p>Klik untuk mencoba:</p>", width="content")
        for n, contoh in enumerate(manajer.profil().isi.contoh):
            st.button(contoh, key=f"contoh-{n}", on_click=st.session_state.update, kwargs={"kalimat": contoh})
        st.button("Isi data contoh", icon=":material/dataset:", key="isi-contoh", type="tertiary", on_click=t.isi_contoh)


def kemajuan() -> str:
    """Bar kemajuan yang bergerak dari nilai sebelumnya ke nilai sekarang."""
    selesai = len(semua) - len(aktif)
    persen = round(100 * selesai / len(semua))
    dari = 0 if st.session_state.masuk else st.session_state.get("persen_lalu", persen)
    st.session_state.persen_lalu = persen
    return (
        f'<div class="tk-maju" style="--dari:{dari}%;--ke:{persen}%"><p><b>{selesai}</b> dari {len(semua)} selesai</p>'
        f'<div role="progressbar" aria-label="Tugas selesai" aria-valuenow="{persen}"><i></i></div></div>'
    )


with st.container(key="papan-tulis"):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.html(f"<h1>{t.tanggal_panjang(kini)}</h1><p>{escape(kalimat)}</p>")
        if semua:
            st.html(kemajuan(), width=230)
    with st.form("tulis-cepat", border=False), st.container(horizontal=True, vertical_alignment="center"):
        st.text_input(
            "Tulis cepat",
            key="kalimat",
            placeholder=f"Ada tugas apa? Contoh: {manajer.profil().isi.contoh[0]}",
            label_visibility="collapsed",
        )
        st.form_submit_button(
            "Tambah", icon=":material/keyboard_return:", key="tambah", on_click=t.tulis_cepat
        )
    if galat := st.session_state.pop("galat_kalimat", None):
        st.html(f'<p class="tk-galat" role="alert">{escape(galat)}</p>')
    if not semua:
        contoh_kalimat()
        if not manajer.profil().diatur:
            with st.container(key="ajak-profil"):
                st.page_link("halaman/profil.py", label="Masih sekolah? Atur jenjangmu di Profil", icon=":material/person:")
    rentang = [kini + datetime.timedelta(days=i) for i in range(HARI_TAMPIL)]
    per_hari = {d: [x for x in aktif if x.deadline == d] for d in rentang}
    st.html(t.garis_hari(per_hari, warna, "Deadline 14 hari ke depan"))

if st.session_state.pop("buka_formulir", False):
    t.dialog_tambah()

if semua:
    hampa = ["Tidak ada yang terlambat. Pertahankan!", "Aman sampai besok.", "Tidak ada deadline lain, masih longgar.", "Belum ada tugas untuk nanti."]
else:
    hampa = [
        "Tugas yang lewat deadline-nya pindah ke sini.",
        "Tugas yang harus kamu dahulukan.",
        "Tugas yang bisa mulai kamu cicil.",
        "Tugas yang deadline-nya masih lama.",
    ]
papan = st.container(key="papan")
for kolom, pesan_kosong, (judul, isi) in zip(
    papan.columns(4, gap="medium"),
    hampa,
    [
        ("Terlambat", rentang_hari(-99999, -1)),
        ("Hari ini dan besok", rentang_hari(0, 1)),
        ("7 hari ke depan", rentang_hari(2, 7)),
        ("Berikutnya", rentang_hari(8, 99999)),
    ],
):
    with kolom:
        st.html(f'<h2 class="tk-kolom">{judul}<span>{sum(not x.selesai for x in isi)}</span></h2>')
        if not isi:
            st.html(f'<p class="tk-hampa">{pesan_kosong}</p>')
        for tugas in isi:
            t.kartu(tugas, warna[tugas.matkul])
