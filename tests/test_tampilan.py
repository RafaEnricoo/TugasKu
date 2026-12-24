"""Menjalankan aplikasi tanpa browser lewat AppTest."""

import importlib

import pytest
from conftest import AKAR
from streamlit.testing.v1 import AppTest

HALAMAN = ["halaman/hari_ini.py", "halaman/papan.py", "halaman/kalender.py", "halaman/ringkasan.py"]


@pytest.fixture(params=["demo", "kosong"])
def aplikasi(request, tmp_path, monkeypatch):
    import konfigurasi

    monkeypatch.setenv("TUGASKU_DEMO", "1" if request.param == "demo" else "")
    monkeypatch.setenv("TUGASKU_DB", str(tmp_path / "uji.db"))
    importlib.reload(konfigurasi)
    import tampilan

    importlib.reload(tampilan)
    return request.param, AppTest.from_file(str(AKAR / "main_app.py"), default_timeout=20).run()


def test_semua_halaman_terbuka(aplikasi):
    _, at = aplikasi
    for halaman in HALAMAN:
        at.switch_page(halaman).run()
        assert not at.exception, halaman


def test_tombol_selesai(aplikasi):
    mode, at = aplikasi
    if mode == "kosong":
        pytest.skip("Belum ada tugas")
    tombol = next(b for b in at.button if b.key and b.key.startswith("selesai-"))
    id_tugas = int(tombol.key.split("-")[1])
    tombol.click().run()
    assert not at.exception
    assert at.session_state["manajer"].cari(id_tugas).selesai
    assert at.toast[0].value == "Tugas dipindah ke Selesai."


def test_isi_data_contoh(aplikasi):
    mode, at = aplikasi
    if mode == "demo":
        pytest.skip("Sudah berisi")
    next(b for b in at.button if b.label == "Isi data contoh").click().run()
    assert not at.exception
    assert len(at.session_state["manajer"].semua()) == 15
