"""Kelas ManajerTugas: semua hal yang bisa dilakukan terhadap kumpulan tugas."""

import datetime
from collections import defaultdict

import pandas as pd

from database import Database
from konfigurasi import PRIORITAS, STATUS, STATUS_AWAL, STATUS_SELESAI, WARNA_LAIN, WARNA_MATKUL, hari_ini
from model import Langkah, SesiFokus, Tugas
from warna import sah

KOLOM = [
    "matkul", "deskripsi", "deadline", "prioritas", "status",
    "catatan", "tautan", "ulang", "id_penerus", "selesai_pada",
]  # fmt: skip
MAKS_MENIT_FOKUS = 180
MILIK_SENDIRI = "SELECT id FROM tugas WHERE pemilik = ?"


class ManajerTugas:
    """Menghubungkan objek Tugas dengan Database. Hanya tugas milik `pemilik` yang bisa dibaca dan diubah."""

    def __init__(self, database: Database, pemilik: str = ""):
        self._db = database
        self._pemilik = pemilik

    def tambah(self, tugas: Tugas) -> Tugas:
        if not tugas.selesai:
            tugas.selesai_pada = None
        elif tugas.selesai_pada is None:
            tugas.selesai_pada = hari_ini()
        tanda = ", ".join("?" * (len(KOLOM) + 1))
        kursor = self._db.jalankan(
            f"INSERT INTO tugas ({', '.join(KOLOM)}, pemilik) VALUES ({tanda})", (*self._nilai(tugas), self._pemilik)
        )
        tugas.id = kursor.lastrowid
        self._simpan_langkah(tugas)
        return tugas

    def ubah(self, tugas: Tugas) -> bool:
        lama = self.cari(tugas.id)
        if lama is None:
            return False
        tugas.id_penerus = lama.id_penerus
        if not tugas.selesai:
            tugas.selesai_pada = None
        else:
            tugas.selesai_pada = lama.selesai_pada if lama.selesai else hari_ini()
        if tugas.selesai and not lama.selesai:
            self._buat_penerus(tugas)
        elif lama.selesai and not tugas.selesai:
            self._tarik_penerus(tugas)
        isian = ", ".join(f"{k} = ?" for k in KOLOM)
        self._db.jalankan(
            f"UPDATE tugas SET {isian} WHERE id = ? AND pemilik = ?", (*self._nilai(tugas), tugas.id, self._pemilik)
        )
        if [(x.id, x.teks, x.selesai) for x in lama.langkah] != [(x.id, x.teks, x.selesai) for x in tugas.langkah]:
            self._simpan_langkah(tugas)
        return True

    def _buat_penerus(self, tugas: Tugas) -> None:
        """Tugas berulang yang selesai langsung punya tugas untuk putaran berikutnya."""
        if tugas.ulang and tugas.id_penerus is None:
            tugas.id_penerus = self.tambah(tugas.buat_penerus()).id

    def _tarik_penerus(self, tugas: Tugas) -> None:
        """Jika tugas dibuka lagi, putaran berikutnya dibatalkan selama belum dikerjakan."""
        penerus = self.cari(tugas.id_penerus) if tugas.id_penerus else None
        if penerus and penerus.status == STATUS_AWAL:
            self.hapus(penerus.id)
            tugas.id_penerus = None

    def _simpan_langkah(self, tugas: Tugas) -> None:
        self._db.jalankan_semua(
            [("DELETE FROM langkah WHERE id_tugas = ?", (tugas.id,))]
            + [
                ("INSERT INTO langkah (id_tugas, teks, selesai) VALUES (?, ?, ?)", (tugas.id, x.teks, int(x.selesai)))
                for x in tugas.langkah
            ]
        )

    def centang_langkah(self, id_langkah: int, selesai: bool) -> bool:
        kursor = self._db.jalankan(
            f"UPDATE langkah SET selesai = ? WHERE id = ? AND id_tugas IN ({MILIK_SENDIRI})",
            (int(selesai), id_langkah, self._pemilik),
        )
        return kursor.rowcount > 0

    def catat_fokus(self, id_tugas: int, menit: int, tanggal: datetime.date) -> bool:
        """Simpan waktu belajar. Tugas yang sudah dihapus atau durasi yang janggal ditolak."""
        tugas = self.cari(id_tugas)
        if tugas is None or not 1 <= menit <= MAKS_MENIT_FOKUS:
            return False
        self._db.jalankan(
            "INSERT INTO fokus (id_tugas, matkul, menit, tanggal, pemilik) VALUES (?, ?, ?, ?, ?)",
            (id_tugas, tugas.matkul, menit, tanggal.isoformat(), self._pemilik),
        )
        return True

    def sesi_fokus(self, sejak: datetime.date) -> list[SesiFokus]:
        baris = self._db.ambil(
            "SELECT * FROM fokus WHERE pemilik = ? AND tanggal >= ? ORDER BY tanggal, id",
            (self._pemilik, sejak.isoformat()),
        )
        return [
            SesiFokus(b["matkul"], b["menit"], datetime.date.fromisoformat(b["tanggal"]), b["id_tugas"]) for b in baris
        ]

    def menit_per_tugas(self) -> dict[int, int]:
        baris = self._db.ambil(
            "SELECT id_tugas, SUM(menit) AS jumlah FROM fokus "
            "WHERE pemilik = ? AND id_tugas IS NOT NULL GROUP BY id_tugas",
            (self._pemilik,),
        )
        return {b["id_tugas"]: b["jumlah"] for b in baris}

    def riwayat(self) -> list[Tugas]:
        """Tugas yang selesai, dari yang terbaru. Yang tanggal selesainya tidak tercatat di akhir."""
        selesai = [t for t in self.semua() if t.selesai]
        return sorted(selesai, key=lambda t: (t.selesai_pada or datetime.date.min, t.deadline, t.id), reverse=True)

    def ubah_status(self, id_tugas: int, status: str) -> bool:
        tugas = self.cari(id_tugas)
        if tugas is None:
            return False
        tugas.status = status
        return self.ubah(tugas)

    def tandai_selesai(self, id_tugas: int) -> bool:
        return self.ubah_status(id_tugas, STATUS_SELESAI)

    def hapus(self, id_tugas: int) -> bool:
        kursor = self._db.jalankan("DELETE FROM tugas WHERE id = ? AND pemilik = ?", (id_tugas, self._pemilik))
        return kursor.rowcount > 0

    def cari(self, id_tugas: int) -> Tugas | None:
        baris = self._db.ambil("SELECT * FROM tugas WHERE id = ? AND pemilik = ?", (id_tugas, self._pemilik))
        if not baris:
            return None
        langkah = self._db.ambil("SELECT * FROM langkah WHERE id_tugas = ? ORDER BY id", (id_tugas,))
        return self._ke_tugas(baris[0], langkah)

    def semua(self) -> list[Tugas]:
        """Semua tugas, dari deadline terdekat. Jika sama, yang paling mendesak lebih dulu."""
        langkah = defaultdict(list)
        sql = f"SELECT * FROM langkah WHERE id_tugas IN ({MILIK_SENDIRI}) ORDER BY id"
        for baris in self._db.ambil(sql, (self._pemilik,)):
            langkah[baris["id_tugas"]].append(baris)
        semua = self._db.ambil("SELECT * FROM tugas WHERE pemilik = ?", (self._pemilik,))
        tugas = [self._ke_tugas(baris, langkah[baris["id"]]) for baris in semua]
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
            if (not kata or kata in f"{t.matkul} {t.deskripsi} {t.catatan}".lower())
            and (not matkul or t.matkul in matkul)
            and (not prioritas or t.prioritas in prioritas)
        ]

    def daftar_matkul(self) -> list[str]:
        """Nama mata kuliah menurut urutan pertama kali dipakai."""
        baris = self._db.ambil(
            "SELECT matkul FROM tugas WHERE pemilik = ? GROUP BY matkul ORDER BY MIN(id)", (self._pemilik,)
        )
        return [b["matkul"] for b in baris]

    def warna_matkul(self) -> dict[str, str]:
        """Warna tiap mata kuliah. Sekali didapat, warnanya tersimpan dan tidak bergeser."""
        baris = self._db.ambil("SELECT nama, warna FROM matkul WHERE pemilik = ?", (self._pemilik,))
        tersimpan = {b["nama"]: b["warna"] for b in baris}
        daftar = self.daftar_matkul()
        for nama in daftar:
            if nama not in tersimpan:
                tersimpan[nama] = self._warna_bebas({tersimpan[m] for m in daftar if m in tersimpan})
                self.atur_warna(nama, tersimpan[nama])
        return {m: tersimpan[m] for m in daftar}

    @staticmethod
    def _warna_bebas(terpakai: set[str]) -> str:
        return next((w for w in WARNA_MATKUL if w not in terpakai), WARNA_LAIN)

    def warna_berikut(self, kecuali: str | None = None) -> str:
        """Warna yang akan didapat mata kuliah baru, atau `kecuali` jika warnanya dilepas."""
        return self._warna_bebas({w for m, w in self.warna_matkul().items() if m != kecuali})

    def atur_warna(self, matkul: str, warna: str) -> None:
        if not sah(warna):
            raise ValueError("Warna tidak dikenal.")
        self._db.jalankan(
            "INSERT INTO matkul (pemilik, nama, warna) VALUES (?, ?, ?) "
            "ON CONFLICT (pemilik, nama) DO UPDATE SET warna = excluded.warna",
            (self._pemilik, matkul, warna.upper()),
        )

    def lepas_warna(self, matkul: str) -> None:
        """Hapus warna pilihan, lalu mata kuliah itu mendapat warna otomatis."""
        self._db.jalankan("DELETE FROM matkul WHERE pemilik = ? AND nama = ?", (self._pemilik, matkul))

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
                    "Selesai pada": t.selesai_pada,
                    "Catatan": t.catatan,
                    "Tautan": t.tautan,
                }
                for t in self.semua()
            ],
            columns=["Mata kuliah", "Tugas", "Deadline", "Prioritas", "Status", "Selesai pada", "Catatan", "Tautan"],
        )

    @staticmethod
    def _nilai(tugas: Tugas) -> tuple:
        nilai = (getattr(tugas, k) for k in KOLOM)
        return tuple(n.isoformat() if isinstance(n, datetime.date) else n for n in nilai)

    @staticmethod
    def _ke_tugas(baris, langkah) -> Tugas:
        return Tugas(
            **{k: baris[k] for k in KOLOM},
            id_tugas=baris["id"],
            langkah=[Langkah(x["teks"], bool(x["selesai"]), x["id"]) for x in langkah],
        )
