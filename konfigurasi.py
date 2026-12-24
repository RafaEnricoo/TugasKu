"""Pengaturan dan daftar pilihan yang dipakai di seluruh aplikasi."""

import datetime
import os
from pathlib import Path

DIREKTORI = Path(__file__).resolve().parent
LOKASI_DB = Path(os.environ.get("TUGASKU_DB", DIREKTORI / "todolist.db"))

# Mode demo: tiap pengunjung mendapat database sementara berisi data contoh.
MODE_DEMO = os.environ.get("TUGASKU_DEMO", "") == "1"

# Nilai yang disimpan di database -> teks yang tampil di layar.
STATUS = {
    "Pending": "Belum mulai",
    "In Progress": "Dikerjakan",
    "Need Approval": "Menunggu persetujuan",
    "Complete": "Selesai",
}
PRIORITAS = {
    "Urgent": "Mendesak",
    "High": "Tinggi",
    "Medium": "Sedang",
    "Low": "Rendah",
}
# Jarak pengulangan dalam minggu -> teks yang tampil di layar.
ULANG = {0: "Tidak", 1: "Tiap minggu", 2: "Tiap 2 minggu"}
# Warna mata kuliah. Setelah semuanya terpakai, mata kuliah berikutnya memakai abu-abu kecuali dipilih sendiri.
WARNA_MATKUL = {
    "#2563EB": "Biru",
    "#CC4C04": "Jingga",
    "#7C3AED": "Ungu",
    "#05847B": "Toska",
    "#E11B79": "Merah muda",
    "#4D8405": "Hijau limau",
    "#DC1F3C": "Merah",
    "#047BBC": "Biru langit",
    "#B43BD6": "Magenta",
    "#15803D": "Hijau daun",
    "#64748B": "Abu kebiruan",
    "#92400E": "Cokelat",
}
WARNA_LAIN = "#5E6E67"
STATUS_AWAL = "Pending"
STATUS_SELESAI = "Complete"
PRIORITAS_AWAL = "Medium"

WIB = datetime.timezone(datetime.timedelta(hours=7))


def hari_ini() -> datetime.date:
    """Tanggal hari ini menurut WIB, walaupun server memakai zona waktu lain."""
    return datetime.datetime.now(WIB).date()
