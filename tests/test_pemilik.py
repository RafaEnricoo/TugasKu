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


def test_akun_google_membuka_datanya_sendiri(tmp_path, monkeypatch):
    """Login ditiru: dua akun memakai satu database, masing-masing hanya melihat tugasnya."""
    import importlib

    import akun
    import konfigurasi
    from conftest import AKAR
    from streamlit.testing.v1 import AppTest

    monkeypatch.setenv("TUGASKU_DEMO", "")
    monkeypatch.setenv("TUGASKU_DB", str(tmp_path / "bersama.db"))
    importlib.reload(konfigurasi)
    import tampilan

    importlib.reload(tampilan)
    monkeypatch.setattr(akun, "login_aktif", lambda: True)

    def buka(sub):
        monkeypatch.setattr(akun.st, "user", _Pengguna(sub))
        return AppTest.from_file(str(AKAR / "main_app.py"), default_timeout=20).run()

    tamu = buka(None)
    assert not tamu.exception and "manajer" not in tamu.session_state
    assert any(b.key == "masuk-google" for b in tamu.button)
    ani = buka("111")
    assert not ani.exception
    ani.session_state["manajer"].tambah(Tugas("Statistika", "Kuis", KINI))
    budi = buka("222")
    assert not budi.exception and budi.session_state["manajer"].semua() == []
    assert [x.deskripsi for x in buka("111").session_state["manajer"].semua()] == ["Kuis"]


class _Pengguna(dict):
    def __init__(self, sub):
        super().__init__({"sub": sub, "name": "Uji", "email": "uji@contoh.id"} if sub else {})
        self.is_logged_in = sub is not None
