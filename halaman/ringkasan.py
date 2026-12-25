import datetime
from collections import Counter
from html import escape

import streamlit as st

import tampilan as t
from konfigurasi import PRIORITAS, STATUS, STATUS_SELESAI, hari_ini
from warna import gaya_warna

PEKAN = datetime.timedelta(weeks=1)

manajer = t.ambil_manajer()
semua = manajer.semua()
kini = hari_ini()


def senin(tanggal: datetime.date) -> datetime.date:
    return tanggal - datetime.timedelta(days=tanggal.weekday())


def judul(teks: str, keterangan: str) -> str:
    return f"<h2>{teks}</h2><p>{keterangan}</p>"


warna = t.warna_matkul()
senin_ini = senin(kini)
aktif = [x for x in semua if not x.selesai]
terlambat = sum(x.terlambat(kini) for x in aktif)
sepekan = sum(0 <= x.sisa_hari(kini) <= 7 for x in aktif)
sesi = [s for s in manajer.sesi_fokus(senin_ini - 3 * PEKAN) if s.tanggal <= kini]

per_minggu = Counter(max(senin(x.deadline), senin_ini) for x in aktif)
if not semua:
    kalimat = "Grafiknya masih kosong, nih! Catat tugas dulu, nanti terisi sendiri."
elif per_minggu:
    padat = min(per_minggu, key=lambda d: (-per_minggu[d], d))
    kapan = "minggu ini" if padat == senin_ini else f"minggu {t.tanggal_pendek(padat)}"
    kalimat = f"Paling padat {kapan}: {per_minggu[padat]} tugas harus selesai."
else:
    kalimat = "Yeay, semua tugas selesai!"


def tahap() -> str:
    """Satu bar untuk semua tugas, dibagi menurut statusnya."""
    jumlah = Counter(x.status for x in semua)
    urutan = [(nama, jumlah[kode]) for kode, nama in reversed(STATUS.items())]
    bar = "".join(f'<i style="flex:{n}" class="t{k}"></i>' for k, (_, n) in enumerate(urutan) if n)
    daftar = "".join(f'<li><i class="t{k}"></i><b>{n}</b>{nama}</li>' for k, (nama, n) in enumerate(urutan))
    return f'<div class="tk-tahap" aria-hidden="true">{bar}</div><ul class="tk-tahap-daftar">{daftar}</ul>'


def bentuk(jenis: str, ukuran: list[int], teks: str) -> str:
    """Garis putus-putus berbentuk grafiknya, dipakai selama belum ada tugas."""
    garis = "".join(f'<i style="--u:{u}%"></i>' for u in ukuran)
    return f'<div class="tk-bentuk {jenis}" aria-hidden="true">{garis}</div><p class="tk-hampa">{teks}</p>'


def beban() -> str:
    """Deadline per minggu, dari tiga minggu lalu sampai empat minggu lagi."""
    minggu = [senin_ini + n * PEKAN for n in range(-3, 5)]
    isi = {d: [x for x in semua if senin(x.deadline) == d] for d in minggu}
    while len(minggu) > 5 and not isi[minggu[0]]:
        minggu.pop(0)
    while len(minggu) > 5 and not isi[minggu[-1]]:
        minggu.pop()
    puncak = max(1, *(len(isi[d]) for d in minggu))

    def kolom(n: int, d: datetime.date) -> str:
        usai = sum(x.selesai for x in isi[d])
        sisa = len(isi[d]) - usai
        bagian = f'<i class="sisa" style="flex:{sisa}"></i>' * bool(sisa) + f'<i style="flex:{usai}"></i>' * bool(usai)
        return (
            f'<li class="{"kini" if d == senin_ini else ""}" style="--n:{n}"{" tabindex=0" if isi[d] else ""}>'
            f'{t.daftar_rincian(isi[d])}<div class="ruang"><b>{len(isi[d]) or ""}</b>'
            f'<div class="batang" style="height:{100 * len(isi[d]) / puncak:.1f}%">{bagian}</div></div>'
            f"<span>{'Minggu ini' if d == senin_ini else t.tanggal_pendek(d)}</span></li>"
        )

    return (
        '<ul class="tk-kunci"><li><i class="sisa"></i>Belum selesai</li><li><i></i>Selesai</li></ul>'
        f'<ol class="tk-minggu">{"".join(kolom(n, d) for n, d in enumerate(minggu))}</ol>'
    )


def per_matkul() -> str:
    menit = Counter()
    for s in sesi:
        menit[s.matkul] += s.menit
    jumlah = Counter(x.matkul for x in semua)
    usai = Counter(x.matkul for x in semua if x.selesai)
    paling = max(jumlah.values())
    baris = ""
    for n, m in enumerate(sorted(jumlah, key=lambda m: (usai[m] - jumlah[m], m))):
        sisa = jumlah[m] - usai[m]
        bagian = f'<i style="flex:{usai[m]}"></i>' * bool(usai[m]) + f'<i class="sisa" style="flex:{sisa}"></i>' * bool(sisa)
        baris += (
            f'<li style="{gaya_warna(warna[m])};--n:{n}"><b>{escape(m)}</b>'
            f'<div><div class="batang" style="width:{100 * jumlah[m] / paling:.1f}%">{bagian}</div></div>'
            f"<span>{usai[m]} dari {jumlah[m]}</span><span>{f'{menit[m]} menit' if menit[m] else '–'}</span></li>"
        )
    kepala = f"<li><b>{t.sebutan().capitalize()}</b><div></div><span>Selesai</span><span>Belajar</span></li>"
    return f'<ul class="tk-matkul">{kepala}{baris}</ul>'


def kebiasaan() -> str:
    """Menit belajar per hari selama empat minggu, makin lama makin pekat."""
    menit = Counter()
    for s in sesi:
        menit[s.tanggal] += s.menit
    puncak = max(menit.values(), default=1)
    kotak = "<b></b>" + "".join(f"<b>{h[:3]}</b>" for h in t.HARI)
    for n in range(-3, 1):
        awal = senin_ini + n * PEKAN
        kotak += f"<b>{'Minggu ini' if n == 0 else t.tanggal_pendek(awal)}</b>"
        for i in range(7):
            d = awal + datetime.timedelta(days=i)
            bagian = menit[d] / puncak
            kelas = " ".join(["pekat"] * (bagian > 0.5) + ["kini"] * (d == kini) + ["nanti"] * (d > kini))
            kotak += (
                f'<i class="{kelas}" style="--p:{round(12 + 88 * bagian) if menit[d] else 0}%;--n:{i + n + 3}" '
                f'title="{t.tanggal_panjang(d)}: {menit[d]} menit">{menit[d] or ""}</i>'
            )
    return f'<div class="tk-kebiasaan">{kotak}</div>'


def silang() -> str:
    jumlah = Counter((x.prioritas, x.status) for x in semua)
    puncak = max(jumlah.values(), default=1)
    baris = ""
    for p, nama in PRIORITAS.items():
        sel = "".join(
            f'<td style="--p:{round(8 + 34 * jumlah[p, s] / puncak) if jumlah[p, s] else 0}%">{jumlah[p, s] or "–"}</td>'
            for s in STATUS
        )
        baris += f"<tr><th scope=row>{nama}</th>{sel}<td>{sum(jumlah[p, s] for s in STATUS)}</td></tr>"
    kepala = "".join(f"<th scope=col>{nama.removesuffix(' persetujuan')}</th>" for nama in STATUS.values())
    return f'<table class="tk-silang"><thead><tr><td></td>{kepala}<th scope=col>Total</th></tr></thead><tbody>{baris}</tbody></table>'


sepekan_lalu = kini - datetime.timedelta(days=6)
with st.container(key="papan-tulis"):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.html(f"<h1>Ringkasan</h1><p>{kalimat}</p>")
        st.html(
            '<div class="tk-angka">'
            + t.angka(sepekan, "deadline 7 hari ke depan")
            + t.angka(terlambat, "tugas terlambat", kelas="lewat" if terlambat else "")
            + t.angka(sum(s.menit for s in sesi if s.tanggal >= sepekan_lalu), "menit belajar 7 hari terakhir")
            + "</div>",
            width="content",
        )
    st.html(tahap())

kiri, kanan = st.columns(2, gap="medium")
with kiri, st.container(key="grafik-minggu", height="stretch"):
    st.html(judul("Beban per minggu", "Jumlah deadline, dihitung mulai Senin") + (beban() if semua else bentuk("tegak", [35, 60, 90, 50, 25], "Kelihatan minggu mana yang paling padat.")))
with kanan, st.container(key="grafik-matkul", height="stretch"):
    st.html(judul(f"Per {t.sebutan()}", "Sisa terbanyak di atas, waktu belajar 4 minggu terakhir") + (per_matkul() if semua else bentuk("datar", [90, 65, 45, 25], f"Kelihatan {t.sebutan()} mana yang sisanya paling banyak.")))

kiri, kanan = st.columns(2, gap="medium")
with kiri, st.container(key="grafik-fokus", height="stretch"):
    st.html(judul("Kebiasaan belajar", "Menit dari timer Fokus, 4 minggu terakhir"))
    if sesi:
        st.html(kebiasaan())
    else:
        st.html('<p class="tk-hampa">Belum ada sesi. Nyalakan timer di halaman Fokus.</p>')
with kanan, st.container(key="grafik-silang", height="stretch"):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.html(judul("Status dan prioritas", "Jumlah tugas"))
        if semua:
            st.download_button(
                "Unduh CSV",
                manajer.tabel().to_csv(index=False).encode("utf-8-sig"),
                file_name=f"tugasku-{kini.isoformat()}.csv",
                mime="text/csv",
                icon=":material/download:",
            )
    st.html(silang())
