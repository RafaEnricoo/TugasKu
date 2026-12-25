"""Jenjang dan daftar mata kuliah."""

import datetime

import pytest
from jenjang import JENJANG
from manajer_tugas import ManajerTugas
from model import Tugas

KINI = datetime.date(2026, 12, 25)


def test_jenjang(manajer):
    assert (manajer.profil().jenjang, manajer.profil().masa, manajer.profil().diatur) == ("Kuliah", "", False)
    manajer.simpan_profil("SMP", 8)
    assert (manajer.profil().masa, manajer.profil().isi.pelajaran) == ("Kelas 8", "mata pelajaran")
    assert list(manajer.tabel().columns)[0] == "Mata pelajaran"
    manajer.simpan_profil("Kuliah", 3)
    assert manajer.profil().masa == "Semester 3"
    for jenjang, tingkat in (("TK", 0), ("SMP", 3)):
        with pytest.raises(ValueError):
            manajer.simpan_profil(jenjang, tingkat)
    for isi in JENJANG.values():
        assert len(isi.contoh) == 3
        for tingkat in (0, *isi.tingkat):
            nama = sum(isi.pilihan_mapel(tingkat).values(), [])
            assert len(set(nama)) == len(nama) and bool(nama) == bool(isi.mapel)


def test_mapel_mengikuti_kelas():
    assert "IPAS" not in JENJANG["SD"].pilihan_mapel(2)["Wajib"]
    assert "IPAS" in JENJANG["SD"].pilihan_mapel(3)["Wajib"]
    assert "Fisika" in JENJANG["SMA"].pilihan_mapel(10)["Wajib"]
    assert "Fisika" in JENJANG["SMA"].pilihan_mapel(11)["Pilihan"]
    assert "Praktik Kerja Lapangan" in JENJANG["SMK"].pilihan_mapel(13)["Wajib"]


def test_daftar_dan_hapus(manajer):
    assert manajer.daftarkan_matkul("  Basis   Data ") == "Basis Data"
    for nama in ("basis data", " ", "x" * 61):
        with pytest.raises(ValueError):
            manajer.daftarkan_matkul(nama)
    manajer.tambah(Tugas("Statistika", "Kuis", KINI))
    assert manajer.daftar_matkul() == ["Statistika", "Basis Data"]
    assert len(set(manajer.warna_matkul().values())) == 2
    assert not manajer.hapus_matkul("Statistika")
    assert manajer.hapus_matkul("Basis Data")
    assert manajer.daftar_matkul() == ["Statistika"]


def test_ganti_nama(manajer):
    tugas = manajer.tambah(Tugas("PBO", "Laporan", KINI))
    manajer.tambah(Tugas("Statistika", "Kuis", KINI))
    manajer.catat_fokus(tugas.id, 25, KINI)
    warna = manajer.warna_matkul()["PBO"]
    with pytest.raises(ValueError):
        manajer.ganti_nama_matkul("PBO", "statistika")
    manajer.ganti_nama_matkul("PBO", "Pemrograman")
    assert manajer.cari(tugas.id).matkul == "Pemrograman"
    assert manajer.sesi_fokus(KINI)[0].matkul == "Pemrograman"
    assert manajer.warna_matkul()["Pemrograman"] == warna and "PBO" not in manajer.warna_matkul()
    assert manajer.ganti_nama_matkul("Pemrograman", "pemrograman") == "pemrograman"


def test_arsip(manajer):
    tugas = manajer.tambah(Tugas("Statistika", "Kuis", KINI))
    manajer.arsipkan_matkul(["Statistika"], "Semester 3")
    assert manajer.daftar_matkul() == [] and manajer.arsip_matkul() == {"Semester 3": ["Statistika"]}
    assert manajer.cari(tugas.id) and "Statistika" in manajer.warna_matkul()
    manajer.lepas_warna("Statistika")
    assert manajer.arsip_matkul()
    assert manajer.daftarkan_matkul("statistika") == "Statistika"
    assert manajer.daftar_matkul() == ["Statistika"] and not manajer.arsip_matkul()
    manajer.arsipkan_matkul(["Statistika"])
    manajer.tambah(Tugas("Statistika", "Kuis 2", KINI))
    assert manajer.daftar_matkul() == ["Statistika"]


def test_profil_terpisah_per_akun(database):
    ani, budi = (ManajerTugas(database, sub) for sub in ("111", "222"))
    ani.simpan_profil("SD", 4)
    ani.daftarkan_matkul("IPAS")
    budi.daftarkan_matkul("IPAS")
    ani.ganti_nama_matkul("IPAS", "Sains")
    assert not budi.profil().diatur and budi.daftar_matkul() == ["IPAS"]


def test_nama_dan_jurusan(manajer):
    manajer.simpan_data_diri("jurusan", "  Teknik   Komputer ")
    manajer.simpan_data_diri("nama", "Ani")
    manajer.simpan_profil("Kuliah", 5)
    assert (manajer.profil().nama, manajer.profil().ringkas) == ("Ani", "Teknik Komputer, Semester 5")
    manajer.simpan_profil("SD", 4)
    assert manajer.profil().ringkas == "SD, Kelas 4"
    manajer.simpan_data_diri("nama", "")
    assert manajer.profil().nama == ""
    with pytest.raises(ValueError):
        manajer.simpan_data_diri("nama", "x" * 41)
    with pytest.raises(KeyError):
        manajer.simpan_data_diri("pemilik", "222")
