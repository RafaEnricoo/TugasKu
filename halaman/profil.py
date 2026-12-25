from collections import Counter
from html import escape

import streamlit as st

import akun
import tampilan as t
from jenjang import JENJANG, WAJIB
from manajer_tugas import MAKS_DATA_DIRI
from warna import gaya_warna

manajer = t.ambil_manajer()
profil = manajer.profil()
jenjang = profil.isi
sebutan = jenjang.pelajaran
semua = manajer.semua()
warna = t.warna_matkul()
aktif = manajer.daftar_matkul()
jumlah = Counter(x.matkul for x in semua)
sisa = Counter(x.matkul for x in semua if not x.selesai)


def ganti_jenjang() -> None:
    simpan(st.session_state["pilih-jenjang"], 0)


def ganti_tingkat() -> None:
    simpan(profil.jenjang, st.session_state[f"tingkat-{profil.jenjang}"] or 0)


def simpan_diri(kolom: str) -> None:
    try:
        manajer.simpan_data_diri(kolom, st.session_state[f"isi-{kolom}"])
    except ValueError as galat:
        st.session_state.galat_diri = str(galat)
        return
    t.pesan(f"{kolom.capitalize()} disimpan.")


def simpan(jenjang_baru: str, tingkat: int) -> None:
    """Saat naik semester atau kelas, tawarkan mengarsipkan yang tugasnya sudah selesai semua."""
    manajer.simpan_profil(jenjang_baru, tingkat)
    lewat = [m for m in aktif if not sisa[m]]
    if profil.masa and lewat:
        st.session_state.tawaran_arsip = (profil.masa, lewat)


@st.dialog("Rapikan daftarnya?")
def dialog_arsip(masa: str, daftar: list[str]) -> None:
    label = "".join(f'<span style="{gaya_warna(warna[m])}">{escape(m)}</span>' for m in daftar)
    st.html(
        f'<p class="tk-tanya">Arsipkan {len(daftar)} {sebutan} dari {masa}?</p>'
        '<p class="tk-ingat">Tidak ada lagi tugasnya yang belum selesai. Setelah diarsipkan, namanya tidak muncul lagi saat menambah '
        f'tugas, tetapi riwayatnya tetap ada.</p><div class="tk-label-matkul">{label}</div>'
    )
    biarkan, arsipkan = st.columns(2)
    if biarkan.button("Biarkan", width="stretch", key="biarkan"):
        st.rerun()
    if arsipkan.button("Arsipkan", type="primary", width="stretch", key="arsipkan-semua"):
        manajer.arsipkan_matkul(daftar, masa)
        t.pesan(f"{len(daftar)} {sebutan} masuk arsip.", "inventory_2")
        st.rerun()
    t._dialog_lengkap()


def daftarkan(nama: str | None = None) -> None:
    try:
        baru = manajer.daftarkan_matkul(st.session_state["matkul-baru"] if nama is None else nama)
    except ValueError as galat:
        st.session_state.galat_matkul = str(galat)
        return
    if nama is None:
        st.session_state["matkul-baru"] = ""
    t.pesan(f"{t.tebal(baru)} berhasil ditambahkan.")


def arsipkan(nama: str) -> None:
    manajer.arsipkan_matkul([nama], profil.masa)
    t.pesan(f"{t.tebal(nama)} masuk arsip.", "inventory_2")


def aktifkan(nama: str) -> None:
    manajer.aktifkan_matkul(nama)
    t.pesan(f"{t.tebal(nama)} aktif lagi.", "unarchive")


def hapus(nama: str) -> None:
    if manajer.hapus_matkul(nama):
        t.pesan(f"{t.tebal(nama)} berhasil dihapus.", "delete")


def baris(nama: str, diarsipkan: bool = False) -> None:
    if not jumlah[nama]:
        keterangan = "Belum ada tugas"
    elif sisa[nama]:
        keterangan = f"{sisa[nama]} belum selesai dari {jumlah[nama]} tugas"
    else:
        keterangan = f"{jumlah[nama]} tugas, selesai semua"
    with st.container(key=f"matkul-{'arsip-' * diarsipkan}{nama}", horizontal=True, vertical_alignment="center", gap="xsmall"):
        st.html(f'<div class="tk-mk" style="{gaya_warna(warna[nama])}"><b>{escape(nama)}</b><span>{keterangan}</span></div>')
        if diarsipkan:
            st.button("Aktifkan lagi", key=f"aktif-{nama}", on_click=aktifkan, args=(nama,))
            return
        if st.button("", icon=":material/edit:", help="Ubah nama dan warna", key=f"ubah-{nama}"):
            t.dialog_matkul(nama)
        if jumlah[nama]:
            st.button("", icon=":material/inventory_2:", help="Arsipkan", key=f"arsip-{nama}", on_click=arsipkan, args=(nama,))
        else:
            st.button("", icon=":material/delete:", help="Hapus", key=f"buang-{nama}", on_click=hapus, args=(nama,))


def tombol_mapel(daftar: list[str], kelompok: str = "") -> None:
    """Mata pelajaran siap klik yang belum ada di daftar."""
    if daftar:
        with st.container(key=f"mapel {kelompok}".strip(), horizontal=True, gap="xsmall"):
            for m in daftar:
                st.button(m, icon=":material/add:", key=f"mapel-{m}", on_click=daftarkan, args=(m,))


nama_akun, _ = t.nama_akun()
judul = nama_akun or ("Akunmu" if akun.sudah_masuk() else "Mode coba" if akun.sedang_coba() else "Profil")
keterangan = escape(profil.ringkas) if profil.diatur else ""
with st.container(key="papan-tulis"), st.container(horizontal=True, vertical_alignment="center"):
    st.html(f"<h1>{escape(judul)}</h1><p>{keterangan or f'Atur jenjang dan daftar {sebutan}mu di sini.'}</p>")
    st.html(
        '<div class="tk-angka">'
        + t.angka(len(aktif), f"{sebutan} aktif")
        + t.angka(sum(x.selesai for x in semua), "tugas selesai")
        + "</div>",
        width="content",
    )

kiri, kanan = st.columns([1, 1.9], gap="medium")
with kiri, st.container(key="profil-diri"):
    st.html("<h2>Tentang kamu</h2><p>Sebutan di semua halaman ikut menyesuaikan jenjangmu.</p>")
    st.text_input(
        "Nama", value=nama_akun, key="isi-nama", max_chars=MAKS_DATA_DIRI["nama"], placeholder="Nama panggilan",
        on_change=simpan_diri, args=("nama",),
    )  # fmt: skip
    st.segmented_control(
        "Jenjang", list(JENJANG), default=profil.jenjang, key="pilih-jenjang", required=True,
        on_change=ganti_jenjang, width="stretch",
    )  # fmt: skip
    if jenjang.contoh_jurusan:
        st.text_input(
            "Jurusan (opsional)", value=profil.jurusan, key="isi-jurusan", max_chars=MAKS_DATA_DIRI["jurusan"],
            placeholder=f"Contoh: {jenjang.contoh_jurusan}",
            on_change=simpan_diri, args=("jurusan",),
        )  # fmt: skip
    st.selectbox(
        jenjang.satuan,
        list(jenjang.tingkat),
        index=jenjang.tingkat.index(profil.tingkat) if profil.tingkat else None,
        format_func=lambda n: f"{jenjang.satuan} {n}",
        placeholder=f"Pilih {jenjang.satuan.lower()}",
        key=f"tingkat-{profil.jenjang}",
        on_change=ganti_tingkat,
    )
    if galat := st.session_state.pop("galat_diri", None):
        st.html(f'<p class="tk-galat-kertas" role="alert">{escape(galat)}</p>')

with kanan, st.container(key="profil-matkul"):
    st.html(f"<h2>{sebutan.capitalize()}</h2><p>Daftar ini muncul saat kamu menambah tugas.</p>")
    with st.form("tambah-matkul", border=False), st.container(horizontal=True, vertical_alignment="center"):
        st.text_input(
            "Nama", key="matkul-baru", placeholder=f"Tambah {sebutan}, contoh: {'Basis Data' if not jenjang.mapel else 'Matematika'}",
            label_visibility="collapsed",
        )  # fmt: skip
        st.form_submit_button("Tambah", icon=":material/add:", key="daftarkan", on_click=daftarkan)
    if galat := st.session_state.pop("galat_matkul", None):
        st.html(f'<p class="tk-galat-kertas" role="alert">{escape(galat)}</p>')
    sudah = {m.casefold() for m in aktif}
    pilihan = {k: [m for m in isi if m.casefold() not in sudah] for k, isi in jenjang.pilihan_mapel(profil.tingkat).items()}
    tombol_mapel(pilihan.pop(WAJIB, []))
    if any(pilihan.values()):
        with st.expander("Mata pelajaran lainnya", key=f"mapel-lain-{profil.jenjang}"):
            for kelompok, isi in pilihan.items():
                if isi:
                    st.html(f"<h3>{kelompok}</h3>")
                    tombol_mapel(isi, kelompok)
    with st.container(key="daftar-matkul", gap=None):
        for nama in aktif:
            baris(nama)
    if not aktif:
        st.html(f'<p class="tk-bayang">Belum ada {sebutan}. Tambahkan satu di atas.</p>')

    arsip = manajer.arsip_matkul()
    if arsip:
        with st.expander(f"Arsip ({sum(map(len, arsip.values()))})"):
            for masa, isi in arsip.items():
                if masa or len(arsip) > 1:
                    st.html(f"<h3>{masa or 'Lainnya'}</h3>")
                with st.container(key=f"daftar-arsip-{masa or 'lain'}", gap=None):
                    for nama in isi:
                        baris(nama, True)

if tawaran := st.session_state.pop("tawaran_arsip", None):
    dialog_arsip(*tawaran)
