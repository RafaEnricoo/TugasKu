"""Papan coba: database sementara milik satu browser, dihapus 24 jam setelah terakhir dibuka."""

import os
import re
import secrets
import tempfile
import time
from contextlib import suppress
from pathlib import Path

UMUR = 24 * 60 * 60  # detik
KUE = "tugasku_coba"  # nama cookie, sama dengan yang di static/ingat-coba.js
FOLDER = Path(tempfile.gettempdir()) / "tugasku-coba"


def kode_baru() -> str:
    return secrets.token_hex(16)


def lokasi(kode: str) -> Path:
    # Kodenya datang dari browser, jadi bentuknya dicek supaya tidak bisa menunjuk berkas lain.
    if not re.fullmatch(r"[0-9a-f]{32}", kode):
        raise ValueError("Kode papan coba tidak sah")
    FOLDER.mkdir(exist_ok=True)
    return FOLDER / f"{kode}.db"


def masih_ada(kode: str) -> bool:
    try:
        return time.time() - lokasi(kode).stat().st_mtime < UMUR
    except (ValueError, OSError):
        return False


def perpanjang(kode: str) -> None:
    with suppress(OSError):
        os.utime(lokasi(kode))


def hapus(kode: str) -> None:
    with suppress(OSError):
        lokasi(kode).unlink()


def bersihkan() -> None:
    """Hapus semua papan coba yang sudah lewat umurnya."""
    for berkas in FOLDER.glob("*.db"):
        with suppress(OSError):
            if time.time() - berkas.stat().st_mtime >= UMUR:
                berkas.unlink()
