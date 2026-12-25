"""Kelas Database: satu-satunya bagian yang berbicara langsung dengan SQLite.

Versi online-nya ada di database_online.py.
"""

import sqlite3
from contextlib import closing
from pathlib import Path

TABEL = [
    """
    CREATE TABLE IF NOT EXISTS tugas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        matkul TEXT,
        deskripsi TEXT NOT NULL,
        deadline DATE NOT NULL,
        prioritas TEXT NOT NULL,
        status TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS langkah (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        id_tugas INTEGER NOT NULL REFERENCES tugas(id) ON DELETE CASCADE,
        teks TEXT NOT NULL,
        selesai INTEGER NOT NULL DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS fokus (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        id_tugas INTEGER REFERENCES tugas(id) ON DELETE SET NULL,
        matkul TEXT NOT NULL,
        menit INTEGER NOT NULL,
        tanggal DATE NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS matkul (
        pemilik TEXT NOT NULL,
        nama TEXT NOT NULL,
        warna TEXT NOT NULL,
        PRIMARY KEY (pemilik, nama)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS profil (
        pemilik TEXT PRIMARY KEY,
        jenjang TEXT NOT NULL,
        tingkat INTEGER NOT NULL DEFAULT 0
    )
    """,
]

# Kolom yang ditambahkan belakangan. Database lama dilengkapi otomatis saat dibuka.
PEMILIK = "TEXT NOT NULL DEFAULT ''"
KOLOM_TAMBAHAN = {
    "tugas": {
        "catatan": "TEXT NOT NULL DEFAULT ''",
        "tautan": "TEXT NOT NULL DEFAULT ''",
        "ulang": "INTEGER NOT NULL DEFAULT 0",
        "selesai_pada": "DATE",
        "id_penerus": "INTEGER REFERENCES tugas(id) ON DELETE SET NULL",
        "pemilik": PEMILIK,
    },
    "fokus": {"pemilik": PEMILIK},
    "profil": {"nama": "TEXT NOT NULL DEFAULT ''", "jurusan": "TEXT NOT NULL DEFAULT ''"},
    "matkul": {
        # terdaftar: ditambahkan lewat Profil, jadi tetap ada walau belum punya tugas.
        "terdaftar": "INTEGER NOT NULL DEFAULT 0",
        "arsip": "INTEGER NOT NULL DEFAULT 0",
        # Kapan mata kuliah itu diambil, misalnya "Semester 3". Diisi saat diarsipkan.
        "masa": "TEXT NOT NULL DEFAULT ''",
    },
}


class Database:
    """Membuka koneksi per perintah, menyimpan perubahan, lalu menutupnya lagi."""

    def __init__(self, lokasi: str | Path):
        self.lokasi = str(lokasi)
        self._siapkan()

    def _siapkan(self) -> None:
        self.jalankan_semua([(sql, ()) for sql in TABEL])
        for tabel, kolom in KOLOM_TAMBAHAN.items():
            ada = {baris["name"] for baris in self.ambil_semua([(f"PRAGMA table_info({tabel})", ())])[0]}
            self.jalankan_semua(
                [(f"ALTER TABLE {tabel} ADD COLUMN {k} {jenis}", ()) for k, jenis in kolom.items() if k not in ada]
            )

    def _koneksi(self) -> sqlite3.Connection:
        koneksi = sqlite3.connect(self.lokasi, timeout=10)
        koneksi.row_factory = sqlite3.Row
        koneksi.execute("PRAGMA foreign_keys = ON")
        return koneksi

    def jalankan(self, sql: str, nilai: tuple = ()) -> int:
        """Untuk UPDATE dan DELETE. Mengembalikan jumlah baris yang berubah."""
        with closing(self._koneksi()) as koneksi, koneksi:
            return koneksi.execute(sql, nilai).rowcount

    def sisipkan(self, sql: str, daftar_nilai: list[tuple]) -> list[int]:
        """INSERT beberapa baris dalam satu transaksi. Mengembalikan id baru tiap baris."""
        with closing(self._koneksi()) as koneksi, koneksi:
            return [koneksi.execute(sql, nilai).lastrowid for nilai in daftar_nilai]

    def jalankan_semua(self, perintah: list[tuple[str, tuple]]) -> None:
        """Beberapa perintah dalam satu transaksi: semuanya berhasil atau semuanya batal."""
        with closing(self._koneksi()) as koneksi, koneksi:
            for sql, nilai in perintah:
                koneksi.execute(sql, nilai)

    def ambil_semua(self, perintah: list[tuple[str, tuple]]) -> list[list]:
        """Beberapa SELECT sekaligus. Hasilnya berurutan sesuai perintahnya."""
        with closing(self._koneksi()) as koneksi:
            return [koneksi.execute(sql, nilai).fetchall() for sql, nilai in perintah]
