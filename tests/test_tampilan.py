"""Menjalankan aplikasi tanpa browser lewat AppTest."""

import datetime
import importlib

import pytest
from conftest import AKAR
from model import Tugas
from streamlit.testing.v1 import AppTest
from tampilan import nama_tebal

HALAMAN = ["halaman/hari_ini.py", "halaman/papan.py", "halaman/kalender.py", "halaman/fokus.py", "halaman/riwayat.py", "halaman/ringkasan.py", "halaman/profil.py"]


@pytest.fixture(params=["demo", "kosong"])
def aplikasi(request, tmp_path, monkeypatch):
    import konfigurasi

    monkeypatch.setenv("TUGASKU_DEMO", "1" if request.param == "demo" else "")
    monkeypatch.setenv("TUGASKU_DB", str(tmp_path / "uji.db"))
    importlib.reload(konfigurasi)
    import tampilan

    importlib.reload(tampilan)
    at = AppTest.from_file(str(AKAR / "main_app.py"), default_timeout=20).run()
    if request.param == "demo":
        at.button(key="masuk-coba").click().run()
    return request.param, at


def test_halaman_masuk(aplikasi):
    """Mode demo dimulai dari halaman masuk. Di komputer sendiri, aplikasinya langsung terbuka."""
    mode, at = aplikasi
    assert not at.exception
    if mode == "kosong":
        assert not any(b.key == "masuk-coba" for b in at.button)
        return
    assert len(at.session_state["manajer"].semua()) == 15
    at.button(key="keluar").click().run()
    assert "manajer" in at.session_state
    at.button(key="yakin-hapus").click().run()
    assert not at.exception
    assert "manajer" not in at.session_state
    at.button(key="masuk-google").click().run()
    assert any("belum diaktifkan" in x.proto.body for x in at.get("html"))
    assert "manajer" not in at.session_state


def test_semua_halaman_terbuka(aplikasi):
    _, at = aplikasi
    for halaman in HALAMAN:
        at.switch_page(halaman).run()
        assert not at.exception, halaman


def test_profil(aplikasi):
    _, at = aplikasi
    at.switch_page("halaman/profil.py").run()
    manajer = at.session_state["manajer"]
    awal = len(manajer.daftar_matkul())
    at.text_input(key="matkul-baru").set_value("Kalkulus")
    at.button(key="daftarkan").click().run()
    assert not at.exception and len(manajer.daftar_matkul()) == awal + 1
    at.button(key="buang-Kalkulus").click().run()
    assert not at.exception and len(manajer.daftar_matkul()) == awal
    manajer.simpan_profil("SMP", 8)
    at.run()
    at.button(key="mapel-Prakarya").click().run()
    assert not at.exception and "Prakarya" in manajer.daftar_matkul()
    for halaman in HALAMAN:
        at.switch_page(halaman).run()
        assert not at.exception
        assert not any("ata kuliah" in x.proto.body for x in at.get("html") if "<style" not in x.proto.body), halaman


def test_nama_di_notifikasi():
    kini = datetime.date(2026, 12, 25)
    assert nama_tebal(Tugas("X", "Kuis *bab* 1_a", kini)) == r"**Kuis \*bab\* 1\_a**"
    panjang = nama_tebal(Tugas("X", "kata " * 30, kini))
    assert panjang.endswith("…**") and len(panjang) <= 40


def test_tombol_selesai(aplikasi):
    mode, at = aplikasi
    if mode == "kosong":
        pytest.skip("Belum ada tugas")
    tombol = next(b for b in at.button if b.key and b.key.startswith("selesai-"))
    id_tugas = int(tombol.key.split("-")[1])
    tombol.click().run()
    assert not at.exception
    tugas = at.session_state["manajer"].cari(id_tugas)
    assert tugas.selesai
    assert at.toast[0].value == f"{nama_tebal(tugas)} dipindah ke Selesai."


def test_isi_data_contoh(aplikasi):
    mode, at = aplikasi
    if mode == "demo":
        pytest.skip("Sudah berisi")
    next(b for b in at.button if b.label == "Isi data contoh").click().run()
    assert not at.exception
    assert len(at.session_state["manajer"].semua()) == 15


def test_tugas_yang_baru_selesai_masih_bisa_dibuka_lagi(aplikasi):
    mode, at = aplikasi
    if mode == "kosong":
        pytest.skip("Belum ada tugas")
    tombol = next(b for b in at.button if b.key and b.key.startswith("selesai-"))
    id_tugas = tombol.key.split("-")[1]
    tombol.click().run()
    at.button(key=f"buka-{id_tugas}").click().run()
    assert not at.exception
    assert not at.session_state["manajer"].cari(int(id_tugas)).selesai


def test_tulis_cepat_dari_halaman(aplikasi):
    mode, at = aplikasi
    if mode == "kosong":
        at.button(key="contoh-1").click().run()
        assert at.text_input(key="kalimat").value == "Kuis bab 3 #Statistika besok"
    at.text_input(key="kalimat").set_value("Esai #Statistika lusa")
    at.button(key="tambah").click().run()
    assert not at.exception
    assert at.text_input(key="kalimat").value == ""
    assert any((x.deskripsi, x.matkul) == ("Esai", "Statistika") for x in at.session_state["manajer"].semua())
    at.text_input(key="kalimat").set_value("Esai 31/2")
    at.button(key="tambah").click().run()
    assert at.text_input(key="kalimat").value == "Esai 31/2"


def test_gaya_tidak_dibuang_streamlit():
    """st.html membuang seluruh <style> jika isinya memuat tanda kurang dari."""
    for berkas in ("gaya.css", "masuk.css"):
        assert "<" not in (AKAR / "static" / berkas).read_text(encoding="utf-8")


def test_riwayat_dan_ringkasan_saat_semua_selesai(aplikasi):
    mode, at = aplikasi
    if mode == "kosong":
        pytest.skip("Belum ada tugas")
    manajer = at.session_state["manajer"]
    for tugas in manajer.semua():
        manajer.ubah_status(tugas.id, "Complete")
    # Tugas berulang melahirkan tugas baru, jadi sisanya dihapus.
    for tugas in [x for x in manajer.semua() if not x.selesai]:
        manajer.hapus(tugas.id)
    for halaman, teks in (("halaman/riwayat.py", "Terakhir selesai"), ("halaman/ringkasan.py", "Yeay, semua tugas selesai!")):
        at.switch_page(halaman).run()
        assert not at.exception, halaman
        assert any(teks in x.proto.body for x in at.get("html")), halaman


@pytest.mark.parametrize("label", ["Selesai", "Edit"])
def test_rincian_dari_kalender(aplikasi, label):
    mode, at = aplikasi
    if mode == "kosong":
        pytest.skip("Belum ada tugas")

    def uji(id_tugas):
        import tampilan

        tampilan.dialog_rincian(id_tugas)

    manajer = at.session_state["manajer"]
    tugas = next(x for x in manajer.semua() if not x.selesai)
    dialog = AppTest.from_function(uji, args=(tugas.id,), default_timeout=20)
    dialog.session_state["manajer"] = manajer
    dialog.run()
    assert not dialog.exception
    next(b for b in dialog.button if b.label == label).click().run()
    if label == "Selesai":
        assert manajer.cari(tugas.id).selesai
    else:
        assert dialog.session_state["edit_dari_rincian"] == tugas.id
