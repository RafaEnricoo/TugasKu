import os
import secrets
import sys
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))


@pytest.fixture(autouse=True)
def jauh_dari_data_asli(monkeypatch, tmp_path):
    """Tes tidak boleh menyentuh database online yang asli, walaupun kuncinya ada di komputer ini."""
    import akun
    import coba

    monkeypatch.setattr(akun, "database_online", lambda: None)
    monkeypatch.setattr(akun, "login_aktif", lambda: False)
    monkeypatch.setattr(akun.st, "context", SimpleNamespace(cookies={}))  # AppTest tidak punya cookie
    monkeypatch.setattr(coba, "FOLDER", tmp_path / "coba")


def pytest_generate_tests(metafunc):
    """Tes data dijalankan di SQLite. Dengan TUGASKU_UJI_ONLINE=1, dijalankan juga di PostgreSQL."""
    if "database" in metafunc.fixturenames:
        jenis = ["sqlite", "online"] if os.environ.get("TUGASKU_UJI_ONLINE") == "1" else ["sqlite"]
        metafunc.parametrize("database", jenis, indirect=True)


@pytest.fixture(scope="session")
def skema_uji():
    """Database online di skema sementara, terpisah dari data asli. Dihapus setelah tes selesai."""
    from psycopg import sql

    from database_online import DatabaseOnline

    isi = tomllib.loads((AKAR / ".streamlit" / "secrets.toml").read_text(encoding="utf-8-sig"))["database"]
    nama = f"uji_{secrets.token_hex(4)}"

    class Uji(DatabaseOnline):
        def _siapkan(self):
            with self._kolam.connection() as koneksi:
                koneksi.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(nama)))
            super()._siapkan()

    db = Uji(isi["url"], isi["password"], nama)
    yield db
    with db._kolam.connection() as koneksi:
        koneksi.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(nama)))
    db.tutup()


@pytest.fixture
def database(request, tmp_path):
    from database import Database

    if request.param == "sqlite":
        return Database(tmp_path / "uji.db")
    db = request.getfixturevalue("skema_uji")
    db.jalankan_semua([(f"DELETE FROM {t}", ()) for t in ("fokus", "langkah", "tugas", "matkul", "profil")])
    return db


@pytest.fixture
def manajer(database):
    from manajer_tugas import ManajerTugas

    return ManajerTugas(database)
