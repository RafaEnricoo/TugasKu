import datetime
from html import escape

import streamlit as st

import tampilan as t
from konfigurasi import hari_ini
from warna import gaya_warna, tulisan

WARNA_KOSONG = "#2A5C4E"

manajer = t.ambil_manajer()
semua = manajer.semua()
aktif = [x for x in semua if not x.selesai]
kini = hari_ini()

nama = {x.id: f"{x.matkul}: {x.deskripsi}" for x in aktif}
awal = st.session_state.pop("fokus_ke", None)
if awal in nama:
    st.session_state.tugas_fokus = awal
elif aktif and st.session_state.get("tugas_fokus") not in nama:
    # Streamlit melupakan pilihan saat pindah halaman, jadi yang terakhir diingat sendiri.
    terakhir = st.session_state.get("fokus_terakhir")
    st.session_state.tugas_fokus = terakhir if terakhir in nama else aktif[0].id
st.session_state.fokus_terakhir = st.session_state.get("tugas_fokus")


def pilih_tugas() -> None:
    st.selectbox(
        "Tugas yang dikerjakan", list(nama), format_func=nama.get, key="tugas_fokus",
        label_visibility="collapsed", width=460,
    )  # fmt: skip


warna = t.warna_matkul()
if aktif:
    t.kepala("Fokus", "Satu tugas, satu timer, yang lain nanti dulu.", pilih_tugas)
    tugas = manajer.cari(st.session_state.tugas_fokus)
    isi_timer = {
        "id": tugas.id,
        "nama": nama[tugas.id],
        "matkul": tugas.matkul,
        "tugas": tugas.deskripsi,
        "warna": warna[tugas.matkul],
        "tulisan": tulisan(warna[tugas.matkul]),
    }
else:
    t.kepala("Fokus", "Satu tugas, satu timer, yang lain nanti dulu.")
    tugas = None
    isi_timer = {
        "kosong": True,
        "matkul": "Semua tugas selesai" if semua else "Belum ada tugas",
        "tugas": "Yuk, tambah satu tugas dulu, lalu kerjakan di sini.",
        "warna": WARNA_KOSONG,
        "tulisan": "#FFFFFF",
    }


def tuntaskan() -> None:
    """Tombol "Tugasnya selesai" di layar selesai. Tugasnya bisa saja sudah dihapus dari halaman lain."""
    hasil = st.session_state.timer.tuntas
    if hasil and manajer.cari(int(hasil["id"])):
        t.aksi_status(int(hasil["id"]), "Complete")


timer = t.komponen("fokus")(
    key="timer", data=isi_timer, on_usai_change=lambda: t.catat_fokus("timer"),
    on_tambah_change=lambda: None, on_tuntas_change=tuntaskan,
)  # fmt: skip
if timer.tambah:
    t.dialog_tambah()

hari = [kini - datetime.timedelta(days=n) for n in range(6, -1, -1)]
sesi = [s for s in manajer.sesi_fokus(hari[0]) if s.tanggal <= kini]
sesi_kini = [s for s in sesi if s.tanggal == kini]
deskripsi = {x.id: x.deskripsi for x in semua}


def daftar_sesi() -> str:
    if not sesi_kini:
        return '<p class="tk-hampa">Belum ada sesi. Sesi pertamamu akan muncul di sini.</p>'
    baris = "".join(
        f'<li style="{gaya_warna(warna.get(s.matkul, t.WARNA_LAIN))};--n:{n}"><span><b>{escape(s.matkul)}</b>'
        f"{escape(deskripsi.get(s.id_tugas, 'Tugas sudah dihapus'))}</span><em>{s.menit} menit</em></li>"
        for n, s in enumerate(reversed(sesi_kini))
    )
    return f'<ul class="tk-sesi">{baris}</ul>'


def grafik_pekan() -> str:
    menit = [sum(s.menit for s in sesi if s.tanggal == d) for d in hari]
    puncak = max(*menit, 1)
    batang = "".join(
        f'<li class="{"kini" if d == kini else ""}" style="--n:{n}"><b>{m or ""}</b><i style="height:{100 * m / puncak:.0f}%"></i>'
        f"<span>{t.HARI[d.weekday()][:3]}</span></li>"
        for n, (d, m) in enumerate(zip(hari, menit))
    )
    return f'<ol class="tk-pekan" aria-label="Menit belajar tujuh hari terakhir">{batang}</ol>'


langkah, kolom_hari, pekan = st.columns(3, gap="medium")
with langkah, st.container(key="fokus-langkah", height="stretch"):
    st.html("<h2>Yang harus dikerjakan</h2>")
    if tugas:
        t.rincian(tugas)
        st.button(
            "Tandai tugas selesai", icon=":material/check:", key=f"selesai-{tugas.id}",
            on_click=t.aksi_status, args=(tugas.id, "Complete"),
        )  # fmt: skip
    else:
        st.html('<p class="tk-hampa">Langkah kecil dari tugas yang kamu pilih akan muncul di sini, siap dicentang.</p>')
with kolom_hari, st.container(key="fokus-hari", height="stretch"):
    st.html(f"<h2>Hari ini<span>{sum(s.menit for s in sesi_kini)} menit</span></h2>{daftar_sesi()}")
with pekan, st.container(key="fokus-pekan", height="stretch"):
    st.html(f"<h2>7 hari terakhir<span>{sum(s.menit for s in sesi)} menit</span></h2>{grafik_pekan()}")
