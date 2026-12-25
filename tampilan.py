"""Bagian tampilan yang dipakai bersama oleh semua halaman."""

import datetime
import re
from collections.abc import Callable
from html import escape

import streamlit as st

import akun
import coba
from data_contoh import isi_data_contoh
from database import Database
from konfigurasi import (
    DIREKTORI,
    LOKASI_DB,
    PRIORITAS,
    PRIORITAS_AWAL,
    STATUS,
    STATUS_AWAL,
    STATUS_SELESAI,
    ULANG,
    WARNA_LAIN,
    WARNA_MATKUL,
    hari_ini,
)
from manajer_tugas import ManajerTugas
from model import Langkah, Tugas
from tulis_cepat import PenguraiTugas
from warna import gaya_warna

HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
BULAN = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]  # fmt: skip

MAKS_NAMA = 36  # huruf nama tugas di notifikasi
MAKS_BLOK = 3  # blok per hari di deretan hari

# Tulisan tombol untuk memindahkan tugas ke status berikutnya.
LANJUT = {"In Progress": "Kerjakan", "Need Approval": "Ajukan"}


def pasang_gaya() -> None:
    st.html(DIREKTORI / "static" / "gaya.css")


def ambil_manajer() -> ManajerTugas:
    """Satu manajer per sesi. Pada mode coba, databasenya satu per browser."""
    if "manajer" not in st.session_state:
        if akun.sedang_coba():
            lokasi = coba.lokasi(st.session_state.coba)
        else:
            lokasi = LOKASI_DB
        baru = akun.sedang_coba() and not lokasi.exists()
        online = akun.sudah_masuk() and not akun.sedang_coba() and akun.database_online()
        st.session_state.manajer = ManajerTugas(online or Database(lokasi), akun.pemilik())
        if baru:
            isi_data_contoh(st.session_state.manajer, hari_ini())
    return st.session_state.manajer


def ingat_coba() -> None:
    """Titipkan kode papan coba ke browser, atau hapus kodenya jika papan coba sudah ditutup."""
    kode = st.session_state.get("coba", "")
    if kode:
        coba.perpanjang(kode)
    komponen("ingat-coba")(key="ingat-coba", data={"kode": kode, "detik": coba.UMUR})


# ---------- teks ----------


def tanggal_pendek(tanggal: datetime.date) -> str:
    return f"{tanggal.day} {BULAN[tanggal.month - 1][:3]}"


def tanggal_panjang(tanggal: datetime.date) -> str:
    return f"{HARI[tanggal.weekday()]}, {tanggal.day} {BULAN[tanggal.month - 1]}"


def teks_deadline(tugas: Tugas) -> tuple[str, str]:
    """Teks deadline dan kelas CSS-nya."""
    sisa = tugas.sisa_hari(hari_ini())
    if tugas.selesai:
        return tanggal_pendek(tugas.deadline), "usai"
    if sisa < 0:
        return f"Terlambat {-sisa} hari", "lewat"
    if sisa == 0:
        return "Hari ini", "dekat"
    if sisa == 1:
        return "Besok", "dekat"
    if sisa < 7:
        return f"{HARI[tugas.deadline.weekday()]}, {sisa} hari lagi", ""
    return f"{tanggal_pendek(tugas.deadline)}, {sisa} hari lagi", ""


def warna_matkul() -> dict[str, str]:
    """Warna tetap untuk tiap mata kuliah, tidak berubah saat daftar disaring."""
    return ambil_manajer().warna_matkul()


def sebutan() -> str:
    """Mata kuliah atau mata pelajaran, sesuai jenjang di Profil."""
    return ambil_manajer().profil().isi.pelajaran


# ---------- pesan ----------


def pesan(teks: str, ikon: str = "check") -> None:
    """Simpan pesan supaya tetap muncul setelah halaman dimuat ulang."""
    st.session_state.pesan = (teks, ikon)


def nama_tebal(tugas: Tugas) -> str:
    """Nama tugas untuk notifikasi: dipendekkan, dan tanda bacanya tidak dibaca sebagai format teks."""
    return tebal(tugas.deskripsi)


def tebal(teks: str) -> str:
    nama = " ".join(teks.split())
    if len(nama) > MAKS_NAMA:
        nama = nama[: MAKS_NAMA - 1].rstrip(" ,.;:") + "…"
    return "**" + re.sub(r"([!-/:-@\[-`{-~])", r"\\\1", nama) + "**"


def tampilkan_pesan() -> None:
    if isi := st.session_state.pop("pesan", None):
        teks, ikon = isi
        st.toast(teks, icon=f":material/{ikon}:")


# ---------- animasi ----------


def siapkan_animasi(halaman: str) -> None:
    """Tentukan animasi untuk pemuatan ini saja, supaya tidak berulang di setiap klik.

    masuk: halaman baru dibuka. sorot: ID tugas yang baru saja diubah.
    """
    st.session_state.masuk = st.session_state.get("halaman") != halaman
    st.session_state.halaman = halaman
    # Browser memuat ulang logo di tiap pindah halaman, jadi versi yang bergerak hanya dipakai di Hari ini.
    logo = "logo-gerak.svg" if halaman == "Hari ini" else "logo-terang.svg"
    st.logo(DIREKTORI / "static" / logo, size="large")
    st.session_state.sorot = st.session_state.pop("sorot_berikutnya", None)
    if st.session_state.masuk:
        st.html(DIREKTORI / "static" / "masuk.css")


def sorot(id_tugas: int) -> None:
    st.session_state.sorot_berikutnya = id_tugas


# ---------- aksi ----------


def aksi_status(id_tugas: int, status: str) -> None:
    manajer = ambil_manajer()
    if manajer.ubah_status(id_tugas, status):
        sorot(id_tugas)
        pesan(f"{nama_tebal(manajer.cari(id_tugas))} dipindah ke {STATUS[status]}.")


def tulis_cepat() -> None:
    """Menambah tugas dari satu kalimat. Kalau kosong, formulir lengkap yang dibuka."""
    kalimat = st.session_state.kalimat.strip()
    if not kalimat:
        st.session_state.buka_formulir = True
        return
    manajer = ambil_manajer()
    try:
        tugas = manajer.tambah(PenguraiTugas(manajer.daftar_matkul(), hari_ini()).urai(kalimat))
    except ValueError as galat:
        st.session_state.galat_kalimat = str(galat)
        return
    st.session_state.kalimat = ""
    sorot(tugas.id)
    pesan(f"{nama_tebal(tugas)} berhasil ditambahkan, deadline {tanggal_pendek(tugas.deadline)}.")


def isi_contoh() -> None:
    jumlah = isi_data_contoh(ambil_manajer(), hari_ini())
    pesan(f"{jumlah} tugas contoh ditambahkan.")


def _susun_langkah(teks: str, lama: list[Langkah]) -> list[Langkah]:
    """Satu baris menjadi satu langkah. Centang pada langkah yang tidak berubah dipertahankan."""
    selesai = {x.teks for x in lama if x.selesai}
    return [Langkah(baris, baris in selesai) for baris in map(str.strip, teks.splitlines()) if baris]


def pilih_warna(matkul: str | None, warna_lama: str | None, kunci: str, nama_bebas: bool = False) -> str:
    """Pemilih warna di dalam formulir. Hasilnya kosong jika otomatis.

    nama_bebas: warnanya tetap walau nama mata kuliahnya diketik ulang.
    """
    with st.container(key="pilih-warna"):
        return komponen("pilih-warna")(
            key=kunci,
            data={
                "palet": WARNA_MATKUL,
                "terpakai": warna_matkul(),
                "berikut": ambil_manajer().warna_berikut(matkul),
                "matkul": matkul or "",
                "awal": warna_lama or "",
                "sebutan": sebutan().capitalize(),
                "tetap": nama_bebas,
            },
            default={"warna": warna_lama or ""},
            on_warna_change=lambda: None,
        ).warna


def _formulir(tugas: Tugas | None, tanggal: datetime.date | None = None) -> None:
    manajer = ambil_manajer()
    daftar = manajer.daftar_matkul()
    if tugas and tugas.matkul not in daftar:
        daftar.append(tugas.matkul)  # mata kuliahnya sudah diarsipkan
    with st.form("formulir_tugas", border=False):
        matkul = st.selectbox(
            sebutan().capitalize(),
            daftar,
            index=daftar.index(tugas.matkul) if tugas else None,
            placeholder="Pilih atau ketik nama baru",
            key="isi-matkul",
            accept_new_options=True,
        )
        warna_lama = warna_matkul().get(tugas.matkul) if tugas else None
        warna = pilih_warna(tugas.matkul if tugas else None, warna_lama, f"warna-{tugas.id if tugas else 'baru'}")
        deskripsi = st.text_input(
            "Tugas", value=tugas.deskripsi if tugas else "", placeholder=f"Contoh: {ambil_manajer().profil().isi.contoh[0].split(' #')[0]}"
        )
        kiri, kanan = st.columns(2)
        deadline = kiri.date_input("Deadline", value=tugas.deadline if tugas else tanggal or hari_ini(), format="DD/MM/YYYY")
        status = kanan.selectbox(
            "Status",
            list(STATUS),
            index=list(STATUS).index(tugas.status if tugas else STATUS_AWAL),
            format_func=STATUS.get,
        )
        prioritas = st.segmented_control(
            "Prioritas",
            list(PRIORITAS),
            default=tugas.prioritas if tugas else PRIORITAS_AWAL,
            format_func=PRIORITAS.get,
            width="stretch",
            required=True,
        )
        with st.expander("Langkah, catatan, dan pengulangan"):
            langkah = st.text_area(
                "Langkah",
                value="\n".join(x.teks for x in tugas.langkah) if tugas else "",
                placeholder="Satu langkah per baris",
                height=110,
            )
            catatan = st.text_area("Catatan", value=tugas.catatan if tugas else "", height=80)
            tautan = st.text_input(
                "Tautan", value=tugas.tautan if tugas else "", placeholder="Contoh: drive.google.com/..."
            )
            ulang = st.segmented_control(
                "Ulangi setelah selesai",
                list(ULANG),
                default=tugas.ulang if tugas else 0,
                format_func=ULANG.get,
                width="stretch",
                required=True,
            )
        if st.form_submit_button("Simpan tugas", type="primary", width="stretch"):
            try:
                baru = Tugas(
                    matkul, deskripsi, deadline, prioritas, status, tugas.id if tugas else None,
                    catatan=catatan, tautan=tautan, ulang=ulang,
                    langkah=_susun_langkah(langkah, tugas.langkah if tugas else []),
                )  # fmt: skip
            except ValueError as galat:
                st.error(str(galat))
                return
            if tugas:
                manajer.ubah(baru)
                pesan(f"Perubahan {nama_tebal(baru)} disimpan.")
            else:
                manajer.tambah(baru)
                pesan(f"{nama_tebal(baru)} berhasil ditambahkan.")
            # Warna berlaku untuk semua tugas di mata kuliah itu.
            pindah_matkul = tugas and baru.matkul != tugas.matkul
            if not warna and tugas and not pindah_matkul:
                manajer.lepas_warna(baru.matkul)
            elif warna and not (pindah_matkul and warna == warna_lama):
                manajer.atur_warna(baru.matkul, warna)
            sorot(baru.id)
            st.rerun()


def _dialog_lengkap() -> None:
    """Penanda di akhir dialog. Jendelanya baru ditampilkan setelah penanda ini ada, supaya tingginya tidak meloncat."""
    st.html('<i class="tk-lengkap"></i>')


@st.dialog("Tambah tugas")
def dialog_tambah(tanggal: datetime.date | None = None) -> None:
    _formulir(None, tanggal)
    _dialog_lengkap()


@st.dialog("Ubah nama dan warna")
def dialog_matkul(nama: str) -> None:
    manajer = ambil_manajer()
    lama = warna_matkul()[nama]
    with st.form("formulir_matkul", border=False):
        with st.container(key="isi-matkul"):
            baru = st.text_input("Nama", value=nama, key=f"nama-{nama}")
        warna = pilih_warna(nama, lama, f"warna-matkul-{nama}", nama_bebas=True)
        st.html('<p class="tk-ingat">Berlaku juga untuk semua tugas yang sudah ada.</p>')
        if st.form_submit_button("Simpan", type="primary", width="stretch"):
            try:
                baru = manajer.ganti_nama_matkul(nama, baru)
            except ValueError as galat:
                st.error(str(galat))
                return
            if not warna:
                manajer.lepas_warna(baru)
            elif warna != lama:
                manajer.atur_warna(baru, warna)
            pesan(f"{tebal(baru)} disimpan.")
            st.rerun()
    _dialog_lengkap()


@st.dialog("Edit tugas")
def dialog_edit(tugas: Tugas) -> None:
    _formulir(tugas)
    _dialog_lengkap()


@st.dialog("Rincian tugas", on_dismiss="rerun")
def dialog_rincian(id_tugas: int) -> None:
    tugas = ambil_manajer().cari(id_tugas)
    if tugas is None:
        return
    deadline, kelas = teks_deadline(tugas)
    st.html(
        f'<div class="tk-kepala-rincian" style="{gaya_warna(warna_matkul()[tugas.matkul])}"><b>{escape(tugas.matkul)}</b>'
        f"<h3>{escape(tugas.deskripsi)}</h3>"
        f'<p><span class="tk-tgl {kelas}">{deadline}</span>{STATUS[tugas.status]}, prioritas {PRIORITAS[tugas.prioritas].lower()}</p></div>'
    )
    rincian(tugas)
    with st.container(horizontal=True, key="aksi-rincian"):
        if tugas.selesai:
            tujuan, label, ikon = "In Progress", "Buka lagi", ":material/undo:"
        else:
            tujuan, label, ikon = STATUS_SELESAI, "Selesai", ":material/check:"
        if st.button(label, icon=ikon, width="stretch"):
            aksi_status(tugas.id, tujuan)
            st.rerun()
        if st.button("Edit", icon=":material/edit:", width="stretch"):
            st.session_state.edit_dari_rincian = tugas.id
            st.rerun()
    if not tugas.selesai and st.button("Kerjakan dengan timer", icon=":material/timer:", type="primary", width="stretch"):
        st.session_state.fokus_ke = tugas.id
        st.switch_page("halaman/fokus.py")
    _dialog_lengkap()


def lanjut_edit() -> None:
    """Buka formulir edit setelah tombol Edit di rincian ditekan. Streamlit hanya bisa membuka satu dialog sekaligus."""
    tugas = ambil_manajer().cari(st.session_state.pop("edit_dari_rincian", None) or 0)
    if tugas:
        dialog_edit(tugas)


@st.dialog("Hapus tugas ini?")
def dialog_hapus(tugas: Tugas) -> None:
    belajar = ambil_manajer().menit_per_tugas().get(tugas.id)
    ingat = f"Catatan belajarnya, {belajar} menit, ikut terhapus." if belajar else ""
    ingat = f"{ingat} Tugas yang sudah dihapus tidak bisa dikembalikan.".strip()
    st.html(
        f'<div class="tk-dihapus" style="{gaya_warna(warna_matkul()[tugas.matkul])}"><b>{escape(tugas.matkul)}</b>'
        f"<p>{escape(tugas.deskripsi)}</p><span>{teks_deadline(tugas)[0]}</span></div>"
        f'<p class="tk-ingat">{ingat}</p>'
    )
    batal, hapus = st.columns(2)
    if batal.button("Batal", width="stretch"):
        st.rerun()
    if hapus.button("Hapus tugas", icon=":material/delete:", type="primary", width="stretch", key="yakin-hapus"):
        ambil_manajer().hapus(tugas.id)
        pesan(f"{nama_tebal(tugas)} berhasil dihapus.", "delete")
        st.rerun()
    _dialog_lengkap()


@st.dialog("Keluar dari TugasKu")
def dialog_keluar() -> None:
    coba_saja = akun.sedang_coba()
    if coba_saja:
        st.html(
            '<p class="tk-tanya">Hapus papan coba ini?</p>'
            '<p class="tk-ingat">Tugas yang kamu tulis di sini ikut terhapus dan tidak bisa dikembalikan.</p>'
        )
    else:
        st.html(
            '<p class="tk-tanya">Yakin mau keluar?</p>'
            '<p class="tk-ingat">Tugasmu tetap tersimpan. Masuk lagi dengan akun Google yang sama untuk membukanya.</p>'
        )
    batal, keluar = st.columns(2)
    if batal.button("Batal", width="stretch", key="batal-keluar"):
        st.rerun()
    if coba_saja:
        yakin = keluar.button("Hapus dan keluar", icon=":material/delete:", type="primary", width="stretch", key="yakin-hapus")
    else:
        yakin = keluar.button("Keluar", icon=":material/logout:", type="primary", width="stretch", key="yakin-keluar")
    if yakin:
        akun.keluar()
        if coba_saja:
            st.rerun()
    _dialog_lengkap()


# ---------- komponen ----------


def catat_fokus(kunci: str) -> None:
    """Dipanggil timer, baik dari halaman Fokus maupun dari bilah atas."""
    hasil = st.session_state[kunci].usai
    if not hasil:
        return
    manajer = ambil_manajer()
    if manajer.catat_fokus(int(hasil["id"]), int(hasil["menit"]), hari_ini()):
        pesan(f"{hasil['menit']} menit untuk {nama_tebal(manajer.cari(int(hasil['id'])))} dicatat.", "timer")
    else:
        pesan("Belum sampai satu menit, jadi tidak dicatat.", "timer_off")


def nama_akun() -> tuple[str, str]:
    """Nama yang diisi di Profil atau nama akun Google, dan huruf depannya. Kosong jika keduanya tidak ada."""
    nama = ambil_manajer().profil().nama or (akun.sudah_masuk() and st.user.get("name")) or ""
    return nama, nama[:1].upper() if nama[:1].isalnum() else ""


def _tutup_akun() -> None:
    st.session_state.akun = False


def _kartu(judul: str, keterangan: str, berhuruf: bool) -> str:
    """Kartu pelajar atau kartu mahasiswa di menu akun."""
    profil = ambil_manajer().profil()
    mahasiswa = profil.jenjang == "Kuliah"
    data = [
        ("Jenjang", "" if mahasiswa else profil.jenjang),
        (profil.isi.satuan, str(profil.tingkat or "")),
        ("Jurusan", profil.jurusan if profil.isi.contoh_jurusan else ""),
    ]
    kolom = "".join(f"<div><dt>{nama}</dt><dd>{escape(isi)}</dd></div>" for nama, isi in data if isi)
    return (
        f'<div class="tk-kartu-akun"><h2>Kartu {"mahasiswa" if mahasiswa else "pelajar"}</h2>'
        f'<div class="isi"><i class="{"huruf" if berhuruf else ""}" aria-hidden="true"></i>'
        f"<div><b>{escape(judul)}</b><p>{escape(keterangan)}</p></div></div>"
        + (f"<dl>{kolom}</dl>" if profil.diatur and kolom else "")
        + "</div>"
    )


def menu_akun() -> None:
    """Avatar di ujung bilah atas: huruf depan nama jika sudah login, siluet jika tidak."""
    nama, huruf = nama_akun()
    if huruf:
        st.html(f"<style>:root{{--inisial:'{huruf}'}}</style>")
    kunci = "akun-huruf" if huruf else "akun-tamu"
    keluar = False
    with st.container(key=kunci, width="content"), st.popover("Akun", key="akun", on_change="rerun"):
        if akun.sudah_masuk():
            judul, ket = nama or "Akunmu", st.user.get("email") or ""
        elif akun.sedang_coba():
            judul, ket = nama or "Mode coba", "Tugas di sini dihapus 24 jam setelah terakhir dibuka."
        else:
            judul, ket = nama or "TugasKu", "Tugasmu tersimpan di komputer ini."
        st.html(_kartu(judul, ket, bool(huruf)))
        with st.container(key="aksi-akun", horizontal=True, gap="xsmall"):
            ke_profil = st.button("Profil", icon=":material/person:", key="ke-profil", on_click=_tutup_akun, width="stretch")
            if akun.sudah_masuk() or akun.sedang_coba():
                keluar = st.button("Keluar", icon=":material/logout:", key="keluar", on_click=_tutup_akun, width="stretch")
    if ke_profil:
        st.switch_page("halaman/profil.py")
    if keluar:
        dialog_keluar()


def bilah_atas(menu: list, halaman) -> None:
    """Isi kanan bilah atas: timer yang sedang berjalan dan tombol tambah. Di HP ada menu bawah."""
    terlambat = sum(x.terlambat(hari_ini()) for x in ambil_manajer().semua())
    if terlambat:
        # Angka tugas terlambat menempel di menu Hari ini.
        st.html(f"<style>:root{{--terlambat:'{terlambat}'}}</style>")
    with st.container(key="bilah", horizontal=True, vertical_alignment="center", width="content"):
        hasil = komponen("penanda")(
            key="penanda", on_usai_change=lambda: catat_fokus("penanda"), on_buka_change=lambda: None, width="content"
        )
        if st.button("Tambah tugas", icon=":material/add:", key="tambah-atas", type="primary"):
            dialog_tambah()
        menu_akun()
    with st.container(key="menu-hp", horizontal=True):
        for i, h in enumerate(menu):
            with st.container(key=f"hp-{i}-{'kini' if h.title == halaman.title else 'lain'}"):
                st.page_link(h, label=h.title.replace(" tugas", ""), icon=h.icon)
    if hasil.buka:
        st.session_state.fokus_ke = hasil.buka["id"]
        st.switch_page("halaman/fokus.py")


def kepala(judul: str, keterangan: str = "", tombol_lain: Callable[[], None] | None = None) -> None:
    """Judul halaman, dengan tombol lain bila ada di kanannya."""
    with st.container(horizontal=True, vertical_alignment="center", key="kepala"):
        st.html(f"<h1>{escape(judul)}</h1><p>{escape(keterangan)}</p>")
        if tombol_lain:
            tombol_lain()


def komponen(nama: str) -> Callable:
    """Komponen dari static/<nama>.js."""
    js = (DIREKTORI / "static" / f"{nama}.js").read_text(encoding="utf-8")
    return st.components.v2.component(f"tugasku_{nama}", js=js, isolate_styles=False)


def bar(nama: str, persen: int) -> None:
    """Bar kemajuan. Elemennya selalu sama dan hanya nilainya yang diganti, jadi bar meluncur dari posisi terakhir."""
    st.html(f"<style>:root{{--isi-{nama}:{persen}%}}</style>")
    st.html(f'<div class="tk-bar" aria-hidden="true"><i style="--isi:var(--isi-{nama})"></i></div>')


def rincian(tugas: Tugas) -> None:
    """Langkah yang bisa dicentang, catatan, dan tautan."""
    manajer = ambil_manajer()

    def centang(id_langkah: int, kunci: str) -> None:
        manajer.centang_langkah(id_langkah, st.session_state[kunci])

    if tugas.langkah:
        persen = round(100 * tugas.langkah_selesai / len(tugas.langkah))
        with st.container(gap=None, key="kemajuan-langkah"):
            st.html(
                f'<p class="tk-langkah"><b>Langkah</b><span>{tugas.langkah_selesai} dari {len(tugas.langkah)}</span></p>'
            )
            bar(f"tugas-{tugas.id}", persen)
        with st.container(gap="xsmall", key="daftar-langkah"):
            for x in tugas.langkah:
                kunci = f"langkah-{x.id}"
                st.session_state.setdefault(kunci, x.selesai)
                teks = "".join(f"\\{h}" if h in "\\`*_{}[]()#+-.!|<>~:$" else h for h in x.teks)
                st.checkbox(teks, key=kunci, on_change=centang, args=(x.id, kunci))
    if tugas.catatan:
        st.html(f'<p class="tk-langkah"><b>Catatan</b></p><p class="tk-catatan">{escape(tugas.catatan)}</p>')
    if tugas.tautan:
        st.link_button("Buka tautan", tugas.tautan, icon=":material/open_in_new:")
    if tugas.ulang:
        st.caption(f"Berulang {ULANG[tugas.ulang].lower()}. Tugas berikutnya dibuat saat yang ini selesai.")
    if not (tugas.langkah or tugas.catatan or tugas.tautan):
        st.caption("Belum ada langkah atau catatan. Tambahkan lewat tombol Edit.")


def geser_kartu() -> None:
    """Mengaktifkan geser kartu dengan mouse. Tombol di kartu tetap bisa dipakai."""

    def pindah() -> None:
        hasil = st.session_state["geser-kartu"].pindah
        if hasil and hasil.get("status") in STATUS:
            aksi_status(int(hasil["id"]), hasil["status"])

    komponen("geser")(key="geser-kartu", data={"status": list(STATUS)}, height=1, on_pindah_change=pindah)


def angka(nilai: int, teks: str, satuan: str = "", kelas: str = "") -> str:
    """Angka besar yang menghitung naik saat halaman dibuka."""
    hitung = f'<i class="tk-hitung" style="--ke:{nilai}" aria-hidden="true"></i>' if st.session_state.masuk else nilai
    return f'<div class="{kelas}"><b aria-label="{nilai}{satuan}">{hitung}{satuan}</b>{teks}</div>'


def daftar_rincian(tugas: list[Tugas]) -> str:
    """Kotak kecil yang muncul saat kursor berada di atas sebuah hari atau minggu."""
    isi = "".join(f"<span><b>{escape(x.matkul)}</b>{escape(x.deskripsi)}</span>" for x in tugas[:6])
    if len(tugas) > 6:
        isi += f"<span>dan {len(tugas) - 6} lagi</span>"
    return f'<div class="tk-rincian">{isi}</div>' if tugas else ""


def garis_hari(per_hari: dict[datetime.date, list[Tugas]], warna: dict[str, str], label: str) -> str:
    """Deretan hari dengan blok berwarna untuk tiap tugas."""
    kini = hari_ini()

    def kolom(urutan: int, tanggal: datetime.date, isi: list[Tugas]) -> str:
        tampil = isi if len(isi) <= MAKS_BLOK else isi[: MAKS_BLOK - 1]
        blok = "".join(f'<i style="{gaya_warna(warna[x.matkul])}"><em>{escape(x.matkul)}</em></i>' for x in tampil)
        if len(isi) > len(tampil):
            blok += f'<i class="lagi"><em>+{len(isi) - len(tampil)} lagi</em></i>'
        kelas = "kini" if tanggal == kini else "libur" if tanggal.weekday() > 4 else ""
        return (
            f'<li class="{kelas}" style="--n:{urutan}"{" tabindex=0" if isi else ""}>{daftar_rincian(isi)}'
            f'<div class="tk-isi-hari">{blok}</div><b>{tanggal.day}</b><span>{HARI[tanggal.weekday()][:3]}</span></li>'
        )

    baris = min(max(1, *(len(x) for x in per_hari.values())), MAKS_BLOK)
    dipakai = {x.matkul for isi in per_hari.values() for x in isi}
    legenda = "".join(f'<li><i style="{gaya_warna(w)}"></i>{escape(m)}</li>' for m, w in warna.items() if m in dipakai)
    hari = "".join(kolom(n, d, isi) for n, (d, isi) in enumerate(per_hari.items()))
    masuk = " masuk" if st.session_state.masuk else ""
    return (
        f'<ol class="tk-garis{masuk}" style="--baris:{baris}" aria-label="{label}">{hari}</ol>'
        f'<ul class="tk-legenda">{legenda}</ul>'
    )


def _label_rincian(tugas: Tugas) -> str:
    """Ringkasan isi tambahan pada kartu. Kosong jika tugasnya sederhana."""
    bagian = [f"{tugas.langkah_selesai}/{len(tugas.langkah)} langkah"] if tugas.langkah else []
    bagian += ["catatan"] if tugas.catatan else []
    bagian += ["tautan"] if tugas.tautan else []
    bagian += [ULANG[tugas.ulang].lower()] if tugas.ulang else []
    return ", ".join(bagian).capitalize()


def kartu(tugas: Tugas, warna: str) -> None:
    """Satu tugas beserta tombolnya."""
    teks, kelas = teks_deadline(tugas)
    gaya = "tk-usai" if tugas.selesai else ""
    if st.session_state.sorot == tugas.id:
        gaya += " beres" if tugas.selesai else " sorot"
    with st.container(key=f"kartu-{tugas.id}", gap="small"):
        st.html(
            f'<div class="tk-tab" style="{gaya_warna(warna)}">{escape(tugas.matkul)}</div>'
            f'<p class="tk-isi {gaya}"><span>{escape(tugas.deskripsi)}</span></p>'
            f'<p class="tk-info"><span class="tk-tgl {kelas}">{teks}</span>'
            f'<span class="tk-pri {tugas.prioritas.lower()}">{PRIORITAS[tugas.prioritas]}</span></p>'
        )
        if label := _label_rincian(tugas):
            ikon = "checklist" if tugas.langkah else "repeat" if tugas.ulang else "notes"
            if st.button(label, icon=f":material/{ikon}:", key=f"rinci-{tugas.id}", type="tertiary"):
                dialog_rincian(tugas.id)
        with st.container(horizontal=True, gap="xsmall", vertical_alignment="center"):
            if tugas.selesai:
                st.button(
                    "Buka lagi", icon=":material/undo:", key=f"buka-{tugas.id}",
                    on_click=aksi_status, args=(tugas.id, "In Progress"),
                )  # fmt: skip
            else:
                st.button(
                    "Selesai", icon=":material/check:", key=f"selesai-{tugas.id}",
                    on_click=aksi_status, args=(tugas.id, "Complete"),
                )  # fmt: skip
                lanjut = tugas.status_berikutnya
                if lanjut != "Complete":
                    st.button(
                        LANJUT[lanjut], key=f"lanjut-{tugas.id}",
                        help=f"Pindah ke {STATUS[lanjut]}",
                        on_click=aksi_status, args=(tugas.id, lanjut),
                    )  # fmt: skip
            if st.button("", icon=":material/edit:", key=f"edit-{tugas.id}", help="Edit tugas"):
                dialog_edit(tugas)
            if st.button("", icon=":material/delete:", key=f"hapus-{tugas.id}", help="Hapus tugas"):
                dialog_hapus(tugas)
