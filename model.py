"""Kelas data: Tugas beserta langkah-langkahnya, dan SesiFokus."""

import datetime
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from konfigurasi import PRIORITAS, PRIORITAS_AWAL, STATUS, STATUS_AWAL, STATUS_SELESAI, ULANG


@dataclass
class Langkah:
    """Bagian kecil dari sebuah tugas."""

    teks: str
    selesai: bool = False
    id: int | None = None


@dataclass
class SesiFokus:
    """Waktu belajar yang tercatat dari timer."""

    matkul: str
    menit: int
    tanggal: datetime.date
    id_tugas: int | None = field(default=None)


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
        catatan: str = "",
        tautan: str = "",
        ulang: int = 0,
        langkah: list[Langkah] | None = None,
        id_penerus: int | None = None,
        selesai_pada: datetime.date | str | None = None,
    ):
        self.id = id_tugas
        self.matkul = (matkul or "").strip() or "Umum"
        self.deskripsi = deskripsi
        self.deadline = deadline
        self.prioritas = prioritas
        self.status = status
        self.catatan = (catatan or "").strip()
        self.tautan = tautan
        self.ulang = ulang
        self.langkah = langkah or []
        self.id_penerus = id_penerus
        if isinstance(selesai_pada, str):
            selesai_pada = datetime.date.fromisoformat(selesai_pada)
        self.selesai_pada = selesai_pada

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
    def tautan(self) -> str:
        return self._tautan

    @tautan.setter
    def tautan(self, nilai: str) -> None:
        nilai = (nilai or "").strip()
        if nilai and "://" not in nilai:
            nilai = f"https://{nilai}"
        if nilai:
            bagian = urlsplit(nilai)
            if bagian.scheme not in ("http", "https") or "." not in bagian.netloc or " " in nilai:
                raise ValueError("Tautan harus berupa alamat web, misalnya https://drive.google.com.")
        self._tautan = nilai

    @property
    def ulang(self) -> int:
        """Jarak pengulangan dalam minggu. Nol berarti tidak berulang."""
        return self._ulang

    @ulang.setter
    def ulang(self, nilai: int) -> None:
        if nilai not in ULANG:
            raise ValueError("Pilihan pengulangan tidak dikenal.")
        self._ulang = nilai

    @property
    def selisih_selesai(self) -> int | None:
        """Hari antara deadline dan tanggal selesai. Negatif berarti lebih awal."""
        return (self.selesai_pada - self.deadline).days if self.selesai_pada else None

    @property
    def langkah_selesai(self) -> int:
        return sum(x.selesai for x in self.langkah)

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

    def buat_penerus(self) -> "Tugas":
        """Tugas yang sama untuk putaran berikutnya, dengan langkah yang belum dicentang."""
        return Tugas(
            self.matkul,
            self.deskripsi,
            self.deadline + datetime.timedelta(weeks=self.ulang),
            self.prioritas,
            STATUS_AWAL,
            catatan=self.catatan,
            tautan=self.tautan,
            ulang=self.ulang,
            langkah=[Langkah(x.teks) for x in self.langkah],
        )

    def __repr__(self) -> str:
        return f"Tugas({self.id}, {self.matkul!r}, {self.deskripsi!r}, {self.deadline}, {self.prioritas}, {self.status})"
