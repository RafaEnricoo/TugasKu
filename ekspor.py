"""Membuat berkas kalender (.ics) yang bisa dibuka Google Calendar, Outlook, dan kalender HP."""

import datetime

from konfigurasi import PRIORITAS
from model import Tugas


def _teks(nilai: str) -> str:
    for asal, ganti in (("\\", "\\\\"), (";", "\\;"), (",", "\\,"), ("\r\n", "\\n"), ("\n", "\\n")):
        nilai = nilai.replace(asal, ganti)
    return nilai


def _lipat(baris: str) -> str:
    """Format iCalendar membatasi satu baris 75 byte. Sambungannya diawali spasi."""
    potongan, isi = [], ""
    for huruf in baris:
        if len((isi + huruf).encode()) > 73:
            potongan.append(isi)
            isi = ""
        isi += huruf
    return "\r\n ".join([*potongan, isi])


def buat_ics(daftar: list[Tugas], dibuat: datetime.datetime) -> str:
    """Tugas yang belum selesai menjadi acara sehari penuh dengan pengingat sehari sebelumnya."""
    baris = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//TugasKu//ID", "CALSCALE:GREGORIAN"]
    cap = dibuat.astimezone(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for t in daftar:
        if t.selesai:
            continue
        rincian = "\n".join(filter(None, [f"Prioritas: {PRIORITAS[t.prioritas]}", t.catatan, t.tautan]))
        baris += [
            "BEGIN:VEVENT",
            f"UID:tugas-{t.id}@tugasku",
            f"DTSTAMP:{cap}",
            f"DTSTART;VALUE=DATE:{t.deadline:%Y%m%d}",
            f"DTEND;VALUE=DATE:{t.deadline + datetime.timedelta(days=1):%Y%m%d}",
            f"SUMMARY:{_teks(f'{t.matkul}: {t.deskripsi}')}",
            f"DESCRIPTION:{_teks(rincian)}",
            "TRANSP:TRANSPARENT",
            "BEGIN:VALARM",
            "ACTION:DISPLAY",
            f"DESCRIPTION:{_teks(t.deskripsi)}",
            "TRIGGER:-P1D",
            "END:VALARM",
            "END:VEVENT",
        ]
    return "\r\n".join(map(_lipat, [*baris, "END:VCALENDAR"])) + "\r\n"
