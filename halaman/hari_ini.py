import datetime
from html import escape

import streamlit as st

import tampilan as t
from konfigurasi import hari_ini

HARI_TAMPIL = 14
MAKS_BLOK = 3

manajer = t.ambil_manajer()
semua = manajer.semua()
aktif = [x for x in semua if not x.selesai]
kini = hari_ini()

if not semua:
    t.kepala("Hari ini", t.tanggal_panjang(kini))
    t.kosong()
    st.stop()

warna = t.warna_matkul()
terlambat = [x for x in aktif if x.terlambat(kini)]
dekat = [x for x in aktif if 0 <= x.sisa_hari(kini) <= 1]
# Tugas yang baru diselesaikan tetap terlihat sebentar, jadi masih bisa dibuka lagi.
terlihat = [x for x in semua if not x.selesai or x.id == st.session_state.sorot]

if terlambat:
    kalimat = f"{len(terlambat)} tugas terlambat. Mulai dari {terlambat[0].matkul}."
elif dekat:
    kalimat = f"{len(dekat)} tugas untuk hari ini dan besok."
elif aktif:
    kalimat = f"Aman. Deadline terdekat {t.tanggal_panjang(aktif[0].deadline)}."
else:
    kalimat = "Semua tugas selesai."


def rentang_hari(awal: int, akhir: int) -> list:
    return [x for x in terlihat if awal <= x.sisa_hari(kini) <= akhir]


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


def kolom_hari(tanggal: datetime.date) -> str:
    isi = [x for x in aktif if x.deadline == tanggal]
    tampil = isi if len(isi) <= MAKS_BLOK else isi[: MAKS_BLOK - 1]
    blok = "".join(
        f'<i style="background:{warna[x.matkul]}">'
        f"<em>{escape(x.matkul)}</em></i>"
        for x in tampil
    )
    if len(isi) > len(tampil):
        blok += f'<i class="lagi"><em>+{len(isi) - len(tampil)} lagi</em></i>'
    kelas = "kini" if tanggal == kini else "libur" if tanggal.weekday() > 4 else ""
    urutan = (tanggal - kini).days
    rincian = "".join(f"<span><b>{escape(x.matkul)}</b>{escape(x.deskripsi)}</span>" for x in isi)
    rincian = f'<div class="tk-rincian">{rincian}</div>' if isi else ""
    return (
        f'<li class="{kelas}" style="--n:{urutan}"{" tabindex=0" if isi else ""}>{rincian}<div class="tk-isi-hari">{blok}</div><b>{tanggal.day}</b>'
        f"<span>{t.HARI[tanggal.weekday()][:3]}</span></li>"
    )


with st.container(key="papan-tulis"):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.html(f"<h1>{t.tanggal_panjang(kini)}</h1><p>{escape(kalimat)}</p>")
        st.html(kemajuan(), width=230)
    with st.form("tulis-cepat", border=False), st.container(horizontal=True, vertical_alignment="center"):
        st.text_input(
            "Tulis cepat",
            key="kalimat",
            placeholder="Tulis cepat, contoh: Laporan jobsheet 6 #PBO senin !tinggi",
            label_visibility="collapsed",
        )
        st.form_submit_button(
            "Tambah tugas", type="primary", icon=":material/add:", key="tambah", on_click=t.tulis_cepat
        )
    if galat := st.session_state.pop("galat_kalimat", None):
        st.html(f'<p class="tk-galat" role="alert">{escape(galat)}</p>')
    rentang = [kini + datetime.timedelta(days=i) for i in range(HARI_TAMPIL)]
    dipakai = [m for m in warna if any(x.matkul == m and x.deadline in rentang for x in aktif)]
    legenda = "".join(f'<li><i style="background:{warna[m]}"></i>{escape(m)}</li>' for m in dipakai)
    paling_banyak = max(sum(x.deadline == d for x in aktif) for d in rentang)
    baris = min(max(paling_banyak, 1), MAKS_BLOK)
    st.html(
        f'<ol class="tk-garis {"masuk" if st.session_state.masuk else ""}" style="--baris:{baris}" aria-label="Deadline 14 hari ke depan">{"".join(map(kolom_hari, rentang))}</ol>'
        f'<ul class="tk-legenda">{legenda}</ul>'
    )

if st.session_state.pop("buka_formulir", False):
    t.dialog_tambah()

papan = st.container(key="papan")
for kolom, (judul, isi, pesan_kosong) in zip(
    papan.columns(4, gap="medium"),
    [
        ("Terlambat", rentang_hari(-99999, -1), "Tidak ada yang terlambat."),
        ("Hari ini dan besok", rentang_hari(0, 1), "Tidak ada deadline sampai besok."),
        ("7 hari ke depan", rentang_hari(2, 7), "Tidak ada deadline lain sepekan ini."),
        ("Berikutnya", rentang_hari(8, 99999), "Belum ada tugas untuk nanti."),
    ],
):
    with kolom:
        st.html(f'<h2 class="tk-kolom">{judul}<span>{sum(not x.selesai for x in isi)}</span></h2>')
        if not isi:
            st.html(f'<p class="tk-hampa">{pesan_kosong}</p>')
        for tugas in isi:
            t.kartu(tugas, warna[tugas.matkul])
