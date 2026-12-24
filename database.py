"""Kelas Database: satu-satunya bagian yang berbicara langsung dengan SQLite."""

import sqlite3
from contextlib import closing
from pathlib import Path

TABEL_TUGAS = """
CREATE TABLE IF NOT EXISTS tugas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    matkul TEXT,
    deskripsi TEXT NOT NULL,
    deadline DATE NOT NULL,
    prioritas TEXT NOT NULL,
    status TEXT NOT NULL
)
"""


class Database:
    """Membuka koneksi per perintah, menyimpan perubahan, lalu menutupnya lagi."""

    def __init__(self, lokasi: str | Path):
        self.lokasi = str(lokasi)
        self.jalankan(TABEL_TUGAS)

    def _koneksi(self) -> sqlite3.Connection:
        koneksi = sqlite3.connect(self.lokasi, timeout=10)
        koneksi.row_factory = sqlite3.Row
        return koneksi

    def jalankan(self, sql: str, nilai: tuple = ()) -> sqlite3.Cursor:
        """Untuk INSERT, UPDATE, dan DELETE. Dibatalkan otomatis jika gagal."""
        with closing(self._koneksi()) as koneksi, koneksi:
            return koneksi.execute(sql, nilai)

    def ambil(self, sql: str, nilai: tuple = ()) -> list[sqlite3.Row]:
        """Untuk SELECT."""
        with closing(self._koneksi()) as koneksi:
            return koneksi.execute(sql, nilai).fetchall()
