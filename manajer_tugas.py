"""Kelas ManajerTugas: semua hal yang bisa dilakukan terhadap kumpulan tugas."""

import datetime

import pandas as pd

from database import Database
from konfigurasi import PRIORITAS, STATUS, STATUS_SELESAI
from model import Tugas


class ManajerTugas:
    """Menghubungkan objek Tugas dengan Database."""

    def __init__(self, database: Database):
        self._db = database

    def tambah(self, tugas: Tugas) -> Tugas:
        kursor = self._db.jalankan(
            "INSERT INTO tugas (matkul, deskripsi, deadline, prioritas, status) VALUES (?, ?, ?, ?, ?)",
            self._nilai(tugas),
        )
        tugas.id = kursor.lastrowid
        return tugas

    def ubah(self, tugas: Tugas) -> bool:
        kursor = self._db.jalankan(
            "UPDATE tugas SET matkul = ?, deskripsi = ?, deadline = ?, prioritas = ?, status = ? WHERE id = ?",
            (*self._nilai(tugas), tugas.id),
        )
        return kursor.rowcount > 0

    def ubah_status(self, id_tugas: int, status: str) -> bool:
        tugas = self.cari(id_tugas)
        if tugas is None:
            return False
        tugas.status = status
        return self.ubah(tugas)

    def tandai_selesai(self, id_tugas: int) -> bool:
        return self.ubah_status(id_tugas, STATUS_SELESAI)

    def hapus(self, id_tugas: int) -> bool:
        return self._db.jalankan("DELETE FROM tugas WHERE id = ?", (id_tugas,)).rowcount > 0

    def cari(self, id_tugas: int) -> Tugas | None:
        baris = self._db.ambil("SELECT * FROM tugas WHERE id = ?", (id_tugas,))
        return self._ke_tugas(baris[0]) if baris else None

    def semua(self) -> list[Tugas]:
        """Semua tugas, dari deadline terdekat. Jika sama, yang paling mendesak lebih dulu."""
        tugas = [self._ke_tugas(baris) for baris in self._db.ambil("SELECT * FROM tugas")]
        urutan = list(PRIORITAS)
        return sorted(tugas, key=lambda t: (t.deadline, urutan.index(t.prioritas), t.id))

    def saring(
        self,
        kata: str = "",
        matkul: list[str] | None = None,
        prioritas: list[str] | None = None,
    ) -> list[Tugas]:
        kata = kata.strip().lower()
        return [
            t
            for t in self.semua()
            if (not kata or kata in f"{t.matkul} {t.deskripsi}".lower())
            and (not matkul or t.matkul in matkul)
            and (not prioritas or t.prioritas in prioritas)
        ]

    def daftar_matkul(self) -> list[str]:
        """Nama mata kuliah menurut urutan pertama kali dipakai."""
        baris = self._db.ambil("SELECT matkul FROM tugas GROUP BY matkul ORDER BY MIN(id)")
        return [b["matkul"] for b in baris]

    def tabel(self) -> pd.DataFrame:
        """Semua tugas sebagai DataFrame untuk grafik dan unduhan CSV."""
        return pd.DataFrame(
            [
                {
                    "Mata kuliah": t.matkul,
                    "Tugas": t.deskripsi,
                    "Deadline": t.deadline,
                    "Prioritas": PRIORITAS[t.prioritas],
                    "Status": STATUS[t.status],
                }
                for t in self.semua()
            ],
            columns=["Mata kuliah", "Tugas", "Deadline", "Prioritas", "Status"],
        )

    @staticmethod
    def _nilai(tugas: Tugas) -> tuple:
        return tugas.matkul, tugas.deskripsi, tugas.deadline.isoformat(), tugas.prioritas, tugas.status

    @staticmethod
    def _ke_tugas(baris) -> Tugas:
        return Tugas(
            baris["matkul"], baris["deskripsi"], baris["deadline"], baris["prioritas"], baris["status"], baris["id"]
        )
