"""Kelas Tugas: satu tugas kuliah beserta aturan yang melekat padanya."""

import datetime

from konfigurasi import PRIORITAS, PRIORITAS_AWAL, STATUS, STATUS_AWAL, STATUS_SELESAI


class Tugas:
    """Satu tugas kuliah. Data divalidasi saat diisi, jadi objek ini selalu sah."""

    def __init__(
        self,
        matkul: str,
        deskripsi: str,
        deadline: datetime.date | str,
        prioritas: str = PRIORITAS_AWAL,
        status: str = STATUS_AWAL,
        id_tugas: int | None = None,
    ):
        self.id = id_tugas
        self.matkul = (matkul or "").strip() or "Umum"
        self.deskripsi = deskripsi
        self.deadline = deadline
        self.prioritas = prioritas
        self.status = status

    @property
    def deskripsi(self) -> str:
        return self._deskripsi

    @deskripsi.setter
    def deskripsi(self, nilai: str) -> None:
        nilai = (nilai or "").strip()
        if not nilai:
            raise ValueError("Deskripsi tugas belum diisi.")
        self._deskripsi = nilai

    @property
    def deadline(self) -> datetime.date:
        return self._deadline

    @deadline.setter
    def deadline(self, nilai: datetime.date | str) -> None:
        if isinstance(nilai, str):
            try:
                nilai = datetime.date.fromisoformat(nilai)
            except ValueError:
                raise ValueError(f"Tanggal '{nilai}' tidak sesuai format TTTT-BB-HH.") from None
        elif isinstance(nilai, datetime.datetime):
            nilai = nilai.date()
        if not isinstance(nilai, datetime.date):
            raise ValueError("Deadline belum diisi.")
        self._deadline = nilai

    @property
    def prioritas(self) -> str:
        return self._prioritas

    @prioritas.setter
    def prioritas(self, nilai: str) -> None:
        if nilai not in PRIORITAS:
            raise ValueError(f"Prioritas '{nilai}' tidak dikenal.")
        self._prioritas = nilai

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, nilai: str) -> None:
        if nilai not in STATUS:
            raise ValueError(f"Status '{nilai}' tidak dikenal.")
        self._status = nilai

    @property
    def selesai(self) -> bool:
        return self.status == STATUS_SELESAI

    @property
    def status_berikutnya(self) -> str | None:
        """Status setelah status sekarang, atau None jika sudah selesai."""
        urutan = list(STATUS)
        posisi = urutan.index(self.status) + 1
        return urutan[posisi] if posisi < len(urutan) else None

    def sisa_hari(self, hari_ini: datetime.date) -> int:
        """Jumlah hari menuju deadline. Negatif berarti sudah lewat."""
        return (self.deadline - hari_ini).days

    def terlambat(self, hari_ini: datetime.date) -> bool:
        return not self.selesai and self.sisa_hari(hari_ini) < 0

    def __repr__(self) -> str:
        return f"Tugas({self.id}, {self.matkul!r}, {self.deskripsi!r}, {self.deadline}, {self.prioritas}, {self.status})"
