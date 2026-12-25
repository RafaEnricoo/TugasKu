import datetime
import sqlite3

import pytest

from database import Database
from ekspor import buat_ics
from manajer_tugas import ManajerTugas
from model import Langkah, Tugas
from tulis_cepat import PenguraiTugas

KINI = datetime.date(2025, 7, 4)  # Jumat
MATKUL = ["Statistika", "Pemrograman Berorientasi Objek", "Basis Data II"]


def urai(kalimat):
    return PenguraiTugas(MATKUL, KINI).urai(kalimat)


@pytest.mark.parametrize(
    ("kalimat", "deskripsi", "matkul", "deadline", "prioritas", "ulang"),
    [
        ("Laporan jobsheet 6 #PBO senin !tinggi", "Laporan jobsheet 6", MATKUL[1], (2025, 7, 7), "High", 0),
        ("Kuis #stat besok", "Kuis", "Statistika", (2025, 7, 5), "Medium", 0),
        ("Rangkuman minggu 3 #Statistika", "Rangkuman minggu 3", "Statistika", (2025, 7, 5), "Medium", 0),
        ("Esai #Fisika-Dasar 3 hari lagi", "Esai", "Fisika Dasar", (2025, 7, 7), "Medium", 0),
        ("Proyek akhir 12 jan", "Proyek akhir", "Umum", (2026, 1, 12), "Medium", 0),
        ("Presentasi 20/7 !Mendesak", "Presentasi", "Umum", (2025, 7, 20), "Urgent", 0),
        ("Jobsheet tiap minggu jumat", "Jobsheet", "Umum", (2025, 7, 11), "Medium", 1),
        ("Rapat setiap 2 minggu lusa", "Rapat", "Umum", (2025, 7, 6), "Medium", 2),
    ],
)
def test_tulis_cepat(kalimat, deskripsi, matkul, deadline, prioritas, ulang):
    t = urai(kalimat)
    assert (t.deskripsi, t.matkul, t.deadline, t.prioritas, t.ulang) == (
        deskripsi, matkul, datetime.date(*deadline), prioritas, ulang,
    )  # fmt: skip


@pytest.mark.parametrize("kalimat", ["#PBO besok", "Kuis 31/2", ""])
def test_tulis_cepat_menolak(kalimat):
    with pytest.raises(ValueError):
        urai(kalimat)


def test_langkah(manajer):
    tugas = manajer.tambah(Tugas("A", "B", KINI, langkah=[Langkah("satu"), Langkah("dua")]))
    pertama = manajer.cari(tugas.id).langkah[0]
    assert manajer.centang_langkah(pertama.id, True)
    assert manajer.cari(tugas.id).langkah_selesai == 1
    assert manajer.ubah_status(tugas.id, "In Progress")
    assert [(x.teks, x.selesai) for x in manajer.semua()[0].langkah] == [("satu", True), ("dua", False)]
    manajer.hapus(tugas.id)
    assert manajer._db.ambil_semua([("SELECT * FROM langkah", ())])[0] == []


def test_tugas_berulang(manajer):
    tugas = manajer.tambah(Tugas("A", "B", KINI, ulang=1, langkah=[Langkah("satu", True)]))
    manajer.tandai_selesai(tugas.id)
    manajer.tandai_selesai(tugas.id)
    lama, baru = manajer.semua()
    assert baru.deadline == KINI + datetime.timedelta(weeks=1)
    assert (baru.status, baru.ulang, baru.langkah_selesai) == ("Pending", 1, 0)
    manajer.ubah_status(lama.id, "In Progress")
    assert [t.id for t in manajer.semua()] == [lama.id]
    manajer.tandai_selesai(lama.id)
    penerus = manajer.semua()[1]
    manajer.ubah_status(penerus.id, "In Progress")
    manajer.ubah_status(lama.id, "Pending")
    manajer.tandai_selesai(lama.id)
    assert len(manajer.semua()) == 2


def test_tautan():
    assert Tugas("A", "B", KINI, tautan="drive.google.com/x").tautan == "https://drive.google.com/x"
    for salah in ("javascript://a.b/%0aalert(1)", "javascript:alert(1)", "bukan alamat"):
        with pytest.raises(ValueError):
            Tugas("A", "B", KINI, tautan=salah)


def test_fokus(manajer):
    tugas = manajer.tambah(Tugas("A", "B", KINI))
    assert manajer.catat_fokus(tugas.id, 25, KINI)
    assert not manajer.catat_fokus(tugas.id, 0, KINI)
    assert not manajer.catat_fokus(tugas.id, 9999, KINI)
    assert not manajer.catat_fokus(99, 25, KINI)
    manajer.hapus(tugas.id)
    assert manajer.sesi_fokus(KINI) == []
    assert manajer.sesi_fokus(KINI + datetime.timedelta(days=1)) == []


def test_ics():
    selesai = Tugas("A", "Beres", KINI, status="Complete", id_tugas=1)
    aktif = Tugas("A", "Bab 1, 2; lalu 3 " + "é" * 60, KINI, id_tugas=2, catatan="baris\nkedua")
    ics = buat_ics([selesai, aktif], datetime.datetime(2025, 7, 4, tzinfo=datetime.timezone.utc))
    assert ics.count("BEGIN:VEVENT") == 1 and "Beres" not in ics
    assert "DTSTART;VALUE=DATE:20250704" in ics and "DTEND;VALUE=DATE:20250705" in ics
    assert "Bab 1\\, 2\\; lalu 3" in ics.replace("\r\n ", "") and "baris\\nkedua" in ics
    assert all(len(b.encode()) <= 75 for b in ics.split("\r\n"))


def test_database_lama_dilengkapi(tmp_path):
    lokasi = tmp_path / "lama.db"
    with sqlite3.connect(lokasi) as db:
        db.execute(
            "CREATE TABLE tugas (id INTEGER PRIMARY KEY AUTOINCREMENT, matkul TEXT, deskripsi TEXT NOT NULL,"
            " deadline DATE NOT NULL, prioritas TEXT NOT NULL, status TEXT NOT NULL)"
        )
        db.execute("INSERT INTO tugas VALUES (7, 'A', 'Lama', '2025-07-04', 'High', 'Pending')")
    db.close()
    for _ in range(2):
        tugas = ManajerTugas(Database(lokasi)).semua()
    assert [(t.id, t.deskripsi, t.catatan, t.ulang, t.langkah) for t in tugas] == [(7, "Lama", "", 0, [])]


def test_riwayat(manajer, monkeypatch):
    monkeypatch.setattr("manajer_tugas.hari_ini", lambda: KINI)
    awal = manajer.tambah(Tugas("A", "Awal", KINI + datetime.timedelta(days=2)))
    telat = manajer.tambah(Tugas("A", "Telat", KINI - datetime.timedelta(days=1)))
    manajer.tambah(Tugas("A", "Belum", KINI))
    manajer.tandai_selesai(awal.id)
    manajer.tandai_selesai(telat.id)
    assert {t.deskripsi: t.selisih_selesai for t in manajer.riwayat()} == {"Awal": -2, "Telat": 1}
    # Mengubah tugas yang sudah selesai tidak menggeser tanggal selesainya.
    monkeypatch.setattr("manajer_tugas.hari_ini", lambda: KINI + datetime.timedelta(days=9))
    tugas = manajer.cari(awal.id)
    tugas.catatan = "x"
    manajer.ubah(tugas)
    assert manajer.cari(awal.id).selesai_pada == KINI
    manajer.ubah_status(awal.id, "In Progress")
    assert manajer.cari(awal.id).selesai_pada is None
    assert [t.deskripsi for t in manajer.riwayat()] == ["Telat"]


def test_riwayat_database_lama(manajer):
    tugas = manajer.tambah(Tugas("A", "Lama", KINI, status="Complete"))
    manajer._db.jalankan("UPDATE tugas SET selesai_pada = NULL")
    assert manajer.riwayat()[0].selisih_selesai is None
    manajer.ubah(manajer.cari(tugas.id))
    assert manajer.cari(tugas.id).selesai_pada is None


def test_hapus_tugas_membawa_catatan_belajarnya(manajer):
    satu, dua = (manajer.tambah(Tugas("Statistika", nama, KINI)) for nama in ("Satu", "Dua"))
    manajer.catat_fokus(satu.id, 25, KINI)
    manajer.catat_fokus(dua.id, 50, KINI)
    assert manajer.hapus(satu.id) and not manajer.hapus(satu.id)
    assert [x.menit for x in manajer.sesi_fokus(KINI)] == [50]
