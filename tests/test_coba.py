"""Papan coba bertahan setelah dimuat ulang, lalu dihapus setelah 24 jam."""

import importlib
import os
import time

import akun
import coba
import konfigurasi
import pytest
from conftest import AKAR
from streamlit.testing.v1 import AppTest


def tuakan(kode, detik):
    lama = time.time() - detik
    os.utime(coba.lokasi(kode), (lama, lama))


def test_dihapus_setelah_24_jam():
    lama, baru = coba.kode_baru(), coba.kode_baru()
    for kode in (lama, baru):
        coba.lokasi(kode).touch()
    tuakan(lama, coba.UMUR + 60)
    tuakan(baru, coba.UMUR - 60)
    assert not coba.masih_ada(lama) and coba.masih_ada(baru)
    coba.bersihkan()
    assert [x.stem for x in coba.FOLDER.iterdir()] == [baru]


@pytest.mark.parametrize("kode", ["", "../../todolist", "a" * 31, "A" * 32, "a" * 32 + "\n"])
def test_kode_dari_browser_dicek(kode):
    assert not coba.masih_ada(kode)
    with pytest.raises(ValueError):
        coba.lokasi(kode)


def test_dibuka_lagi_setelah_dimuat_ulang(monkeypatch):
    monkeypatch.setenv("TUGASKU_DEMO", "1")
    importlib.reload(konfigurasi)
    kue = {}

    class Konteks:
        cookies = kue

    monkeypatch.setattr(akun.st, "context", Konteks)

    def buka():
        at = AppTest.from_file(str(AKAR / "main_app.py"), default_timeout=20).run()
        assert not at.exception
        return at

    at = buka()
    at.button(key="masuk-coba").click().run()
    kue[coba.KUE] = at.session_state["coba"]
    manajer = at.session_state["manajer"]
    manajer.hapus(manajer.semua()[0].id)

    lagi = buka()
    assert len(lagi.session_state["manajer"].semua()) == 14
    lagi.button(key="keluar").click().run()
    lagi.button(key="yakin-hapus").click().run()
    assert not lagi.exception and "manajer" not in lagi.session_state
    assert "manajer" not in buka().session_state
