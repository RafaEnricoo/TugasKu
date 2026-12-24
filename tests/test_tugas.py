import datetime
import sqlite3

import pytest

from data_contoh import CONTOH, isi_data_contoh
from database import Database
from konfigurasi import WARNA_MATKUL
from manajer_tugas import ManajerTugas
from model import Tugas
from warna import digelapkan, kontras, tulisan

KINI = datetime.date(2025, 7, 4)


def buat(**ganti):
    isi = {"matkul": "Statistika", "deskripsi": "Kuis", "deadline": KINI, "prioritas": "Medium", "status": "Pending"}
    return Tugas(**{**isi, **ganti})


def test_tugas_merapikan_isian():
    tugas = buat(matkul="  ", deskripsi="  Kuis  ", deadline="2025-07-10")
    assert (tugas.matkul, tugas.deskripsi) == ("Umum", "Kuis")
    assert tugas.deadline == datetime.date(2025, 7, 10)


@pytest.mark.parametrize(
    "salah", [{"deskripsi": "  "}, {"deadline": "10/07/2025"}, {"deadline": None}, {"prioritas": "Penting"}, {"status": "Beres"}]
)
def test_tugas_menolak_isian_salah(salah):
    with pytest.raises(ValueError):
        buat(**salah)


def test_terlambat_dan_status_berikutnya():
    kemarin = KINI - datetime.timedelta(days=1)
    assert buat(deadline=kemarin).terlambat(KINI)
    assert not buat(deadline=kemarin, status="Complete").terlambat(KINI)
    assert not buat().terlambat(KINI)
    assert buat().status_berikutnya == "In Progress"
    assert buat(status="Complete").status_berikutnya is None


def test_tambah_ubah_hapus(manajer):
    tugas = manajer.tambah(buat())
    tugas.deskripsi = "Kuis kedua"
    assert manajer.ubah(tugas)
    assert manajer.cari(tugas.id).deskripsi == "Kuis kedua"
    assert manajer.tandai_selesai(tugas.id)
    assert manajer.cari(tugas.id).selesai
    assert manajer.hapus(tugas.id)
    assert manajer.semua() == []


def test_id_yang_tidak_ada(manajer):
    assert manajer.cari(99) is None
    assert not manajer.hapus(99)
    assert not manajer.tandai_selesai(99)


def test_urutan_dan_saringan(manajer):
    manajer.tambah(buat(deskripsi="Rendah", prioritas="Low"))
    manajer.tambah(buat(deskripsi="Mendesak", prioritas="Urgent", matkul="Basis Data"))
    manajer.tambah(buat(deskripsi="Lebih awal", deadline=KINI - datetime.timedelta(days=1)))
    assert [t.deskripsi for t in manajer.semua()] == ["Lebih awal", "Mendesak", "Rendah"]
    assert [t.deskripsi for t in manajer.saring("basis")] == ["Mendesak"]
    assert [t.deskripsi for t in manajer.saring(matkul=["Statistika"], prioritas=["Low"])] == ["Rendah"]
    assert manajer.daftar_matkul() == ["Statistika", "Basis Data"]


def test_isian_berbahaya_disimpan_sebagai_teks(manajer):
    teks = "'); DROP TABLE tugas; --"
    tugas = manajer.tambah(buat(deskripsi=teks))
    assert manajer.cari(tugas.id).deskripsi == teks


def test_perintah_gagal_dibatalkan(manajer):
    with pytest.raises(sqlite3.IntegrityError):
        manajer._db.jalankan("INSERT INTO tugas (matkul) VALUES ('x')")
    assert manajer.semua() == []


def test_data_tetap_ada_setelah_dibuka_lagi(tmp_path):
    ManajerTugas(Database(tmp_path / "a.db")).tambah(buat())
    assert len(ManajerTugas(Database(tmp_path / "a.db")).semua()) == 1


def test_data_contoh_dan_tabel(manajer):
    assert isi_data_contoh(manajer, KINI) == len(CONTOH) == len(manajer.tabel())
    assert list(manajer.tabel().columns) == ["Mata kuliah", "Tugas", "Deadline", "Prioritas", "Status", "Selesai pada", "Catatan", "Tautan"]


def test_warna_matkul_tidak_bergeser(manajer):
    pertama = manajer.tambah(buat(matkul="Fisika"))
    manajer.tambah(buat(matkul="Kimia"))
    awal = manajer.warna_matkul()
    assert awal["Fisika"] != awal["Kimia"]
    manajer.hapus(pertama.id)
    assert manajer.warna_matkul() == {"Kimia": awal["Kimia"]}
    manajer.atur_warna("Kimia", "#C2307A")
    assert manajer.warna_matkul()["Kimia"] == "#C2307A"
    with pytest.raises(ValueError):
        manajer.atur_warna("Kimia", "red;}")
    manajer.atur_warna("Kimia", "#ffe08a")
    assert manajer.warna_matkul()["Kimia"] == "#FFE08A"
    manajer.lepas_warna("Kimia")
    assert manajer.warna_matkul()["Kimia"] in WARNA_MATKUL


@pytest.mark.parametrize("warna", [*WARNA_MATKUL, "#FFFFFF", "#000000", "#FFFF00", "#808080", "#FFE08A"])
def test_tulisan_selalu_terbaca(warna):
    batas = 4.5 if warna in WARNA_MATKUL else 3
    assert kontras(tulisan(warna), warna) >= batas
    assert warna not in WARNA_MATKUL or tulisan(warna) == "#FFFFFF"
    assert kontras(digelapkan(warna), "#FFFFFF") >= 4.5
