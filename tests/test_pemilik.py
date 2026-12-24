"""Data satu orang tidak boleh terlihat atau berubah lewat akun orang lain."""

import datetime

import pytest

from database import Database
from manajer_tugas import ManajerTugas
from model import Langkah, Tugas

KINI = datetime.date(2026, 12, 25)


@pytest.fixture
def berdua(tmp_path):
    db = Database(tmp_path / "bersama.db")
    return ManajerTugas(db, "ani"), ManajerTugas(db, "budi")


def test_tugas_orang_lain_tidak_terbaca(berdua):
    ani, budi = berdua
    tugas = ani.tambah(Tugas("Statistika", "Kuis", KINI, langkah=[Langkah("Baca bab 3")]))
    ani.catat_fokus(tugas.id, 25, KINI)
    assert [x.deskripsi for x in ani.semua()] == ["Kuis"]
    assert budi.semua() == budi.riwayat() == budi.saring("kuis") == budi.daftar_matkul() == []
    assert budi.cari(tugas.id) is None
    assert budi.sesi_fokus(KINI) == [] and budi.menit_per_tugas() == {}
    assert budi.tabel().empty


def test_tugas_orang_lain_tidak_bisa_diubah(berdua):
    ani, budi = berdua
    tugas = ani.tambah(Tugas("Statistika", "Kuis", KINI, langkah=[Langkah("Baca bab 3")]))
    langkah = ani.cari(tugas.id).langkah[0]
    curian = ani.cari(tugas.id)
    curian.deskripsi = "Diganti"
    assert not budi.ubah(curian)
    assert not budi.ubah_status(tugas.id, "Complete")
    assert not budi.centang_langkah(langkah.id, True)
    assert not budi.catat_fokus(tugas.id, 25, KINI)
    assert not budi.hapus(tugas.id)
    utuh = ani.cari(tugas.id)
    assert (utuh.deskripsi, utuh.status, utuh.langkah[0].selesai) == ("Kuis", "Pending", False)
