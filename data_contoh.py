"""Data contoh. Tanggalnya mengikuti hari ini supaya tampilannya selalu relevan."""

import datetime

from manajer_tugas import ManajerTugas
from model import Tugas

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


def isi_data_contoh(manajer: ManajerTugas, hari_ini: datetime.date) -> int:
    for matkul, deskripsi, selisih, prioritas, status in CONTOH:
        deadline = hari_ini + datetime.timedelta(days=selisih)
        manajer.tambah(Tugas(matkul, deskripsi, deadline, prioritas, status))
    return len(CONTOH)
