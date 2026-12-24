"""Mengubah satu kalimat menjadi Tugas.

Contoh: "Laporan jobsheet 6 #PBO senin !tinggi"
"""

import datetime
import re

from konfigurasi import PRIORITAS, PRIORITAS_AWAL
from model import Tugas

HARI = ["senin", "selasa", "rabu", "kamis", "jumat", "sabtu", "minggu"]
BULAN = ["jan", "feb", "mar", "apr", "mei", "jun", "jul", "agu", "sep", "okt", "nov", "des"]
DEKAT = {"hari ini": 0, "besok": 1, "lusa": 2, "minggu depan": 7}
KATA_PRIORITAS = {teks.lower(): nilai for nilai, teks in PRIORITAS.items()}


class PenguraiTugas:
    """Mengenali mata kuliah (#), prioritas (!), pengulangan, dan tanggal dalam sebuah kalimat."""

    def __init__(self, daftar_matkul: list[str], hari_ini: datetime.date):
        self.daftar_matkul = daftar_matkul
        self.hari_ini = hari_ini

    def urai(self, kalimat: str) -> Tugas:
        """Tanpa tanggal, deadline-nya besok. Memunculkan ValueError jika nama tugasnya kosong."""
        self._sisa = f" {kalimat.strip()} "
        matkul = self._ambil(r"#([\w-]+)")
        prioritas = self._ambil(rf"!({'|'.join(KATA_PRIORITAS)})\b")
        ulang = self._ambil(r"\b(?:tiap|setiap) (2 )?minggu\b", grup=0)
        deadline = self._tanggal() or self.hari_ini + datetime.timedelta(days=1)
        return Tugas(
            self._cocokkan_matkul(matkul) if matkul else "",
            re.sub(r"\s+", " ", self._sisa).strip(" ,"),
            deadline,
            KATA_PRIORITAS[prioritas.lower()] if prioritas else PRIORITAS_AWAL,
            ulang=0 if not ulang else 2 if "2" in ulang else 1,
        )

    def _ambil(self, pola: str, grup: int = 1) -> str | None:
        """Cari pola, keluarkan dari kalimat, lalu kembalikan isinya."""
        cocok = re.search(pola, self._sisa, re.IGNORECASE)
        if not cocok:
            return None
        self._sisa = self._sisa[: cocok.start()] + " " + self._sisa[cocok.end() :]
        return cocok[grup]

    def _cocokkan_matkul(self, kata: str) -> str:
        """#PBO atau #pemro dicocokkan ke mata kuliah yang sudah ada. Jika tidak ada, dibuat baru."""
        nama = kata.replace("-", " ")
        kunci = nama.lower()
        for matkul in self.daftar_matkul:
            if matkul.lower() == kunci:
                return matkul
        for matkul in self.daftar_matkul:
            singkatan = "".join(k[0] for k in matkul.split()).lower()
            if singkatan == kunci or (len(kunci) >= 3 and matkul.lower().startswith(kunci)):
                return matkul
        return nama if nama.isupper() else nama[:1].upper() + nama[1:]

    def _tanggal(self) -> datetime.date | None:
        kini = self.hari_ini
        if kata := self._ambil(rf"\b({'|'.join(DEKAT)})\b"):
            return kini + datetime.timedelta(days=DEKAT[kata.lower()])
        if jumlah := self._ambil(r"\b(\d{1,3}) hari lagi\b"):
            return kini + datetime.timedelta(days=int(jumlah))
        if teks := self._ambil(r"\b\d{1,2}/\d{1,2}(?:/\d{4})?\b", grup=0):
            return self._susun(*map(int, teks.split("/")))
        if teks := self._ambil(rf"\b\d{{1,2}} (?:{'|'.join(BULAN)})[a-z]*(?: \d{{4}})?\b", grup=0):
            hari, bulan, *tahun = teks.split()
            return self._susun(int(hari), BULAN.index(bulan[:3].lower()) + 1, *map(int, tahun))
        # "minggu 3" biasanya pertemuan ke-3, bukan hari Minggu.
        if nama := self._ambil(rf"\b({'|'.join(HARI)})\b(?!\s*(?:ke-?)?\s*\d)"):
            jarak = (HARI.index(nama.lower()) - kini.weekday()) % 7 or 7
            return kini + datetime.timedelta(days=jarak)
        return None

    def _susun(self, hari: int, bulan: int, tahun: int | None = None) -> datetime.date:
        try:
            tanggal = datetime.date(tahun or self.hari_ini.year, bulan, hari)
            if tahun is None and tanggal < self.hari_ini:
                tanggal = tanggal.replace(year=tanggal.year + 1)
        except ValueError:
            raise ValueError(f"Tanggal {hari}/{bulan} tidak ada di kalender.") from None
        return tanggal
