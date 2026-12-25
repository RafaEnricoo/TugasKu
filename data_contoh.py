"""Data contoh. Tanggalnya mengikuti hari ini supaya tampilannya selalu relevan."""

import datetime

from manajer_tugas import ManajerTugas
from model import Langkah, Tugas

# mata kuliah, deskripsi, selisih hari dari hari ini, prioritas, status
CONTOH = [
    ("Statistika", "Pivot dan dashboard di Excel", -12, "High", "Complete"),
    ("Kecerdasan Buatan", "Laporan jobsheet 5, membersihkan data dengan Pandas", -9, "Medium", "Complete"),
    ("Jaringan Komputer I", "Latihan 12 soal subnetting", -6, "Low", "Complete"),
    ("Pemrograman Berorientasi Objek", "Laporan jobsheet 5, polimorfisme", -5, "Medium", "Complete"),
    ("Sistem Tertanam", "Laporan jobsheet 7, sensor sederhana", -3, "Medium", "Complete"),
    ("Jaringan Komputer I", "Laporan instalasi Active Directory", -2, "High", "In Progress"),
    ("Basis Data II", "Revisi model database MongoDB", 0, "Urgent", "Need Approval"),
    ("Statistika", "Kuis regresi linear", 1, "High", "Pending"),
    ("Pemrograman Berorientasi Objek", "Diagram kelas aplikasi to-do list", 2, "Medium", "In Progress"),
    ("Sistem Tertanam", "Rakit sensor dan servo tempat sampah", 4, "High", "In Progress"),
    ("Kecerdasan Buatan", "Latih model klasifikasi pertama", 4, "Medium", "Pending"),
    ("Bahasa Inggris", "Presentasi produk teknologi", 6, "Medium", "Pending"),
    ("Basis Data II", "Laporan akhir dan video demo", 9, "Urgent", "Pending"),
    ("Statistika", "Rangkuman uji hipotesis", 11, "Low", "Pending"),
    ("Jaringan Komputer I", "Konfigurasi VLAN dua switch", 13, "Medium", "Pending"),
]

# deskripsi -> berapa hari setelah deadline diselesaikan, negatif berarti lebih awal
SELISIH_SELESAI = {
    "Pivot dan dashboard di Excel": -1,
    "Laporan jobsheet 5, membersihkan data dengan Pandas": 0,
    "Latihan 12 soal subnetting": -2,
    "Laporan jobsheet 5, polimorfisme": 1,
    "Laporan jobsheet 7, sensor sederhana": -1,
}
# deskripsi -> isian tambahan
TAMBAHAN = {
    "Laporan instalasi Active Directory": {
        "langkah": [("Pasang Windows Server", True), ("Buat domain", True), ("Tulis pembahasan", False)],
    },
    "Diagram kelas aplikasi to-do list": {
        "langkah": [
            ("Daftar kelas dan atribut", True),
            ("Hubungan antar kelas", True),
            ("Gambar diagram", False),
            ("Masukkan ke laporan", False),
        ],
        "catatan": "Pakai notasi UML. Kelas induk digambar paling atas.",
    },
    "Rakit sensor dan servo tempat sampah": {
        "langkah": [("Uji sensor ultrasonik", True), ("Pasang servo", False), ("Rapikan kabel", False)],
    },
    "Presentasi produk teknologi": {"catatan": "Durasi 7 menit, tanpa membaca teks."},
    "Kuis regresi linear": {"ulang": 1},
}
# deskripsi, berapa hari yang lalu, menit
SESI = [
    ("Laporan jobsheet 7, sensor sederhana", 5, 25),
    ("Laporan instalasi Active Directory", 5, 50),
    ("Rakit sensor dan servo tempat sampah", 4, 25),
    ("Laporan instalasi Active Directory", 3, 75),
    ("Diagram kelas aplikasi to-do list", 1, 50),
    ("Diagram kelas aplikasi to-do list", 0, 25),
    ("Laporan jobsheet 5, polimorfisme", 8, 50),
    ("Latihan 12 soal subnetting", 9, 25),
    ("Laporan jobsheet 5, membersihkan data dengan Pandas", 10, 50),
    ("Laporan jobsheet 5, membersihkan data dengan Pandas", 11, 25),
    ("Pivot dan dashboard di Excel", 14, 75),
    ("Pivot dan dashboard di Excel", 15, 25),
    ("Revisi model database MongoDB", 17, 50),
    ("Presentasi produk teknologi", 19, 25),
]


def isi_data_contoh(manajer: ManajerTugas, hari_ini: datetime.date) -> int:
    tugas = {}
    for matkul, deskripsi, selisih, prioritas, status in CONTOH:
        deadline = hari_ini + datetime.timedelta(days=selisih)
        isian = dict(TAMBAHAN.get(deskripsi, {}))
        isian["langkah"] = [Langkah(*x) for x in isian.get("langkah", [])]
        if deskripsi in SELISIH_SELESAI:
            isian["selesai_pada"] = deadline + datetime.timedelta(days=SELISIH_SELESAI[deskripsi])
        tugas[deskripsi] = Tugas(matkul, deskripsi, deadline, prioritas, status, **isian)
    manajer.tambah_banyak(list(tugas.values()))
    manajer.catat_banyak_fokus(
        [(tugas[deskripsi].id, menit, hari_ini - datetime.timedelta(days=lalu)) for deskripsi, lalu, menit in SESI]
    )
    return len(CONTOH)
