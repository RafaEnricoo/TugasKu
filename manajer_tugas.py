"""Kelas ManajerTugas: semua hal yang bisa dilakukan terhadap kumpulan tugas."""

import datetime
from collections import defaultdict

import pandas as pd

from database import Database
from jenjang import JENJANG, Profil
from konfigurasi import PRIORITAS, STATUS, STATUS_AWAL, STATUS_SELESAI, WARNA_LAIN, WARNA_MATKUL, hari_ini
from model import Langkah, SesiFokus, Tugas
from warna import sah

KOLOM = [
    "matkul", "deskripsi", "deadline", "prioritas", "status",
    "catatan", "tautan", "ulang", "id_penerus", "selesai_pada",
]  # fmt: skip
MAKS_MENIT_FOKUS = 180
MAKS_NAMA_MATKUL = 60
MAKS_DATA_DIRI = {"nama": 40, "jurusan": 60}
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
                    ("SELECT * FROM matkul WHERE pemilik = ? ORDER BY nama", milik),
                    ("SELECT * FROM profil WHERE pemilik = ?", milik),
                ]
            )
            self._isi = dict(zip(("tugas", "langkah", "fokus", "matkul", "profil"), hasil))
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
        perintah = [p for tugas in daftar for p in self._perintah_langkah(tugas)]
        # Mata kuliah yang diarsipkan aktif lagi begitu dapat tugas baru.
        arsip = {b["nama"] for b in self._baca("matkul") if b["arsip"]}
        perintah += [self._perintah_arsip(nama, False) for nama in sorted(arsip & {t.matkul for t in daftar})]
        self.segarkan()
        if perintah:
            self._db.jalankan_semua(perintah)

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

    # ---------- profil dan mata kuliah ----------

    def profil(self) -> Profil:
        baris = self._baca("profil")
        if not baris or baris[0]["jenjang"] not in JENJANG:
            return Profil()
        isi = baris[0]
        return Profil(isi["jenjang"], isi["tingkat"], True, isi["nama"], isi["jurusan"])

    def simpan_profil(self, jenjang: str, tingkat: int = 0) -> None:
        if jenjang not in JENJANG or (tingkat and tingkat not in JENJANG[jenjang].tingkat):
            raise ValueError("Jenjang atau tingkatnya tidak dikenal.")
        self._ubah_data(
            "INSERT INTO profil (pemilik, jenjang, tingkat) VALUES (?, ?, ?) "
            "ON CONFLICT (pemilik) DO UPDATE SET jenjang = excluded.jenjang, tingkat = excluded.tingkat",
            (self._pemilik, jenjang, tingkat),
        )

    def simpan_data_diri(self, kolom: str, isi: str) -> None:
        """Nama atau jurusan. Keduanya boleh kosong."""
        isi = " ".join(isi.split())
        if len(isi) > MAKS_DATA_DIRI[kolom]:  # sekaligus memastikan nama kolomnya dikenal
            raise ValueError(f"Paling banyak {MAKS_DATA_DIRI[kolom]} huruf.")
        profil = self.profil()
        self._ubah_data(
            f"INSERT INTO profil (pemilik, jenjang, tingkat, {kolom}) VALUES (?, ?, ?, ?) "
            f"ON CONFLICT (pemilik) DO UPDATE SET {kolom} = excluded.{kolom}",
            (self._pemilik, profil.jenjang, profil.tingkat, isi),
        )

    def _matkul_bertugas(self) -> list[str]:
        """Nama mata kuliah yang punya tugas, menurut urutan pertama kali dipakai."""
        urut = sorted(self._baca("tugas"), key=lambda b: b["id"])
        return list(dict.fromkeys(b["matkul"] for b in urut))

    def daftar_matkul(self) -> list[str]:
        """Mata kuliah yang sedang diambil: yang punya tugas, lalu yang baru didaftarkan di Profil."""
        arsip = {b["nama"] for b in self._baca("matkul") if b["arsip"]}
        terdaftar = [b["nama"] for b in self._baca("matkul") if b["terdaftar"]]
        return [m for m in dict.fromkeys([*self._matkul_bertugas(), *terdaftar]) if m not in arsip]

    def arsip_matkul(self) -> dict[str, list[str]]:
        """Mata kuliah yang sudah lewat, dikelompokkan menurut masanya."""
        hasil = defaultdict(list)
        for b in self._baca("matkul"):
            if b["arsip"]:
                hasil[b["masa"]].append(b["nama"])
        return dict(hasil)

    def daftarkan_matkul(self, nama: str) -> str:
        """Menambah mata kuliah yang belum punya tugas. Yang ada di arsip diaktifkan lagi."""
        nama = self._nama_sah(nama)
        for lama in (m for isi in self.arsip_matkul().values() for m in isi):
            if lama.casefold() == nama.casefold():
                self.aktifkan_matkul(lama)
                return lama
        self._tolak_kembar(nama)
        self._ubah_data(
            "INSERT INTO matkul (pemilik, nama, warna, terdaftar) VALUES (?, ?, ?, 1) "
            "ON CONFLICT (pemilik, nama) DO UPDATE SET terdaftar = 1",
            (self._pemilik, nama, self.warna_berikut()),
        )
        return nama

    @staticmethod
    def _nama_sah(nama: str) -> str:
        nama = " ".join(nama.split())
        if not nama:
            raise ValueError("Namanya belum diisi.")
        if len(nama) > MAKS_NAMA_MATKUL:
            raise ValueError(f"Namanya terlalu panjang, paling banyak {MAKS_NAMA_MATKUL} huruf.")
        return nama

    def _tolak_kembar(self, nama: str, kecuali: str = "") -> None:
        if any(m.casefold() == nama.casefold() for m in self.warna_matkul() if m != kecuali):
            raise ValueError(f"{nama} sudah ada.")

    def ganti_nama_matkul(self, lama: str, baru: str) -> str:
        """Nama baru berlaku juga untuk tugas dan catatan belajar yang sudah ada."""
        baru = self._nama_sah(baru)
        if baru == lama:
            return lama
        self._tolak_kembar(baru, kecuali=lama)
        nilai = (baru, self._pemilik, lama)
        self.segarkan()
        self._db.jalankan_semua(
            [
                # Sisa warna dari nama yang sudah tidak dipakai, supaya namanya bisa dipakai lagi.
                ("DELETE FROM matkul WHERE pemilik = ? AND nama = ?", (self._pemilik, baru)),
                ("UPDATE matkul SET nama = ? WHERE pemilik = ? AND nama = ?", nilai),
                ("UPDATE tugas SET matkul = ? WHERE pemilik = ? AND matkul = ?", nilai),
                ("UPDATE fokus SET matkul = ? WHERE pemilik = ? AND matkul = ?", nilai),
            ]
        )
        return baru

    def _perintah_arsip(self, nama: str, arsip: bool, masa: str = "") -> tuple[str, tuple]:
        return (
            "UPDATE matkul SET arsip = ?, masa = ?, terdaftar = 1 WHERE pemilik = ? AND nama = ?",
            (int(arsip), masa, self._pemilik, nama),
        )

    def arsipkan_matkul(self, daftar: list[str], masa: str = "") -> None:
        """Tidak muncul lagi saat menambah tugas. Tugas dan riwayatnya tetap ada."""
        self.warna_matkul()  # memastikan semuanya sudah tercatat di tabel matkul
        self.segarkan()
        self._db.jalankan_semua([self._perintah_arsip(nama, True, masa) for nama in daftar])

    def aktifkan_matkul(self, nama: str) -> None:
        self._ubah_data(*self._perintah_arsip(nama, False))

    def hapus_matkul(self, nama: str) -> bool:
        """Hanya untuk yang tidak punya tugas, supaya tidak ada tugas yang kehilangan mata kuliahnya."""
        if nama in self._matkul_bertugas():
            return False
        return self._ubah_data("DELETE FROM matkul WHERE pemilik = ? AND nama = ?", (self._pemilik, nama)) > 0

    def warna_matkul(self) -> dict[str, str]:
        """Warna tiap mata kuliah, termasuk yang diarsipkan. Sekali didapat, warnanya tidak bergeser."""
        tersimpan = {b["nama"]: b["warna"] for b in self._baca("matkul")}
        tercatat = [b["nama"] for b in self._baca("matkul") if b["terdaftar"] or b["arsip"]]
        daftar = list(dict.fromkeys([*self._matkul_bertugas(), *tercatat]))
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
        """Ganti warna pilihan dengan warna otomatis."""
        self.atur_warna(matkul, self.warna_berikut(kecuali=matkul))

    def tabel(self) -> pd.DataFrame:
        """Semua tugas sebagai DataFrame untuk grafik dan unduhan CSV."""
        kolom = self.profil().isi.pelajaran.capitalize()
        return pd.DataFrame(
            [
                {
                    kolom: t.matkul,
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
            columns=[kolom, "Tugas", "Deadline", "Prioritas", "Status", "Selesai pada", "Catatan", "Tautan"],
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
