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
        self._isi = None

    def segarkan(self) -> None:
        """Lupakan data yang sudah dibaca. Dipanggil di awal tiap pemuatan halaman dan setiap ada perubahan."""
        self._isi = None

    def _baca(self, nama: str) -> list:
        """Isi satu tabel milik pengguna ini. Semua tabel dibaca sekali jalan, lalu dipakai ulang."""
        if self._isi is None:
            milik = (self._pemilik,)
            hasil = self._db.ambil_semua(
                [
                    ("SELECT * FROM tugas WHERE pemilik = ?", milik),
                    (f"SELECT * FROM langkah WHERE id_tugas IN ({MILIK_SENDIRI}) ORDER BY id", milik),
                    ("SELECT * FROM fokus WHERE pemilik = ? ORDER BY tanggal, id", milik),
                    ("SELECT nama, warna FROM matkul WHERE pemilik = ?", milik),
                ]
            )
            self._isi = dict(zip(("tugas", "langkah", "fokus", "matkul"), hasil))
        return self._isi[nama]

    def _ubah_data(self, sql: str, nilai: tuple) -> int:
        self.segarkan()
        return self._db.jalankan(sql, nilai)

    def tambah(self, tugas: Tugas) -> Tugas:
        self.tambah_banyak([tugas])
        return tugas

    def tambah_banyak(self, daftar: list[Tugas]) -> None:
        for tugas in daftar:
            if not tugas.selesai:
                tugas.selesai_pada = None
            elif tugas.selesai_pada is None:
                tugas.selesai_pada = hari_ini()
        self.segarkan()
        tanda = ", ".join("?" * (len(KOLOM) + 1))
        id_baru = self._db.sisipkan(
            f"INSERT INTO tugas ({', '.join(KOLOM)}, pemilik) VALUES ({tanda})",
            [(*self._nilai(tugas), self._pemilik) for tugas in daftar],
        )
        for tugas, id_tugas in zip(daftar, id_baru):
            tugas.id = id_tugas
        langkah = [perintah for tugas in daftar for perintah in self._perintah_langkah(tugas)]
        if langkah:
            self._db.jalankan_semua(langkah)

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
        perintah = [
            (f"UPDATE tugas SET {isian} WHERE id = ? AND pemilik = ?", (*self._nilai(tugas), tugas.id, self._pemilik))
        ]
        if [(x.id, x.teks, x.selesai) for x in lama.langkah] != [(x.id, x.teks, x.selesai) for x in tugas.langkah]:
            perintah += [("DELETE FROM langkah WHERE id_tugas = ?", (tugas.id,)), *self._perintah_langkah(tugas)]
        self.segarkan()
        self._db.jalankan_semua(perintah)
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

    @staticmethod
    def _perintah_langkah(tugas: Tugas) -> list[tuple[str, tuple]]:
        return [
            ("INSERT INTO langkah (id_tugas, teks, selesai) VALUES (?, ?, ?)", (tugas.id, x.teks, int(x.selesai)))
            for x in tugas.langkah
        ]

    def centang_langkah(self, id_langkah: int, selesai: bool) -> bool:
        berubah = self._ubah_data(
            f"UPDATE langkah SET selesai = ? WHERE id = ? AND id_tugas IN ({MILIK_SENDIRI})",
            (int(selesai), id_langkah, self._pemilik),
        )
        return berubah > 0

    def catat_fokus(self, id_tugas: int, menit: int, tanggal: datetime.date) -> bool:
        """Simpan waktu belajar. Tugas yang sudah dihapus atau durasi yang janggal ditolak."""
        return self.catat_banyak_fokus([(id_tugas, menit, tanggal)]) == 1

    def catat_banyak_fokus(self, sesi: list[tuple[int, int, datetime.date]]) -> int:
        """Mengembalikan jumlah sesi yang tersimpan."""
        matkul = {tugas.id: tugas.matkul for tugas in self.semua()}
        perintah = [
            (
                "INSERT INTO fokus (id_tugas, matkul, menit, tanggal, pemilik) VALUES (?, ?, ?, ?, ?)",
                (id_tugas, matkul[id_tugas], menit, tanggal.isoformat(), self._pemilik),
            )
            for id_tugas, menit, tanggal in sesi
            if id_tugas in matkul and 1 <= menit <= MAKS_MENIT_FOKUS
        ]
        if perintah:
            self.segarkan()
            self._db.jalankan_semua(perintah)
        return len(perintah)

    def sesi_fokus(self, sejak: datetime.date) -> list[SesiFokus]:
        baris = [b for b in self._baca("fokus") if b["tanggal"] >= sejak.isoformat()]
        return [
            SesiFokus(b["matkul"], b["menit"], datetime.date.fromisoformat(b["tanggal"]), b["id_tugas"]) for b in baris
        ]

    def menit_per_tugas(self) -> dict[int, int]:
        menit = defaultdict(int)
        for baris in self._baca("fokus"):
            if baris["id_tugas"] is not None:
                menit[baris["id_tugas"]] += baris["menit"]
        return dict(menit)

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
        """Hapus tugas beserta catatan waktu belajarnya."""
        if self.cari(id_tugas) is None:
            return False
        milik = (id_tugas, self._pemilik)
        self.segarkan()
        self._db.jalankan_semua(
            [
                ("DELETE FROM fokus WHERE id_tugas = ? AND pemilik = ?", milik),
                ("DELETE FROM tugas WHERE id = ? AND pemilik = ?", milik),
            ]
        )
        return True

    def cari(self, id_tugas: int) -> Tugas | None:
        return next((t for t in self.semua() if t.id == id_tugas), None)

    def semua(self) -> list[Tugas]:
        """Semua tugas, dari deadline terdekat. Jika sama, yang paling mendesak lebih dulu."""
        langkah = defaultdict(list)
        for baris in self._baca("langkah"):
            langkah[baris["id_tugas"]].append(baris)
        tugas = [self._ke_tugas(baris, langkah[baris["id"]]) for baris in self._baca("tugas")]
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
        urut = sorted(self._baca("tugas"), key=lambda b: b["id"])
        return list(dict.fromkeys(b["matkul"] for b in urut))

    def warna_matkul(self) -> dict[str, str]:
        """Warna tiap mata kuliah. Sekali didapat, warnanya tersimpan dan tidak bergeser."""
        tersimpan = {b["nama"]: b["warna"] for b in self._baca("matkul")}
        daftar = self.daftar_matkul()
        baru = [nama for nama in daftar if nama not in tersimpan]
        for nama in baru:
            tersimpan[nama] = self._warna_bebas({tersimpan[m] for m in daftar if m in tersimpan})
        if baru:
            self.segarkan()
            self._db.jalankan_semua([self._perintah_warna(nama, tersimpan[nama]) for nama in baru])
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
        self._ubah_data(*self._perintah_warna(matkul, warna.upper()))

    def _perintah_warna(self, matkul: str, warna: str) -> tuple[str, tuple]:
        return (
            "INSERT INTO matkul (pemilik, nama, warna) VALUES (?, ?, ?) "
            "ON CONFLICT (pemilik, nama) DO UPDATE SET warna = excluded.warna",
            (self._pemilik, matkul, warna),
        )

    def lepas_warna(self, matkul: str) -> None:
        """Hapus warna pilihan, lalu mata kuliah itu mendapat warna otomatis."""
        self._ubah_data("DELETE FROM matkul WHERE pemilik = ? AND nama = ?", (self._pemilik, matkul))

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
