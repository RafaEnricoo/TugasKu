"""Hitungan warna mata kuliah, supaya tulisannya tetap terbaca di warna apa pun."""

import re

PUTIH, GELAP = "#FFFFFF", "#14231E"


def sah(warna: str) -> bool:
    return re.fullmatch(r"#[0-9A-Fa-f]{6}", warna) is not None


def _terang(warna: str) -> float:
    """Tingkat terang relatif menurut WCAG, dari 0 (hitam) sampai 1 (putih)."""
    kanal = (int(warna[i : i + 2], 16) / 255 for i in (1, 3, 5))
    r, g, b = (k / 12.92 if k <= 0.04045 else ((k + 0.055) / 1.055) ** 2.4 for k in kanal)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def kontras(a: str, b: str) -> float:
    terang, gelap = sorted((_terang(a), _terang(b)), reverse=True)
    return (terang + 0.05) / (gelap + 0.05)


def tulisan(warna: str) -> str:
    """Warna tulisan di atas `warna`: putih selama terbaca, selain itu yang kontrasnya lebih tinggi."""
    if kontras(PUTIH, warna) >= 4.5:
        return PUTIH
    return max(PUTIH, GELAP, key=lambda t: kontras(t, warna))


def digelapkan(warna: str) -> str:
    """Versi yang cukup gelap untuk dipakai sebagai tulisan di atas kertas putih."""
    while kontras(warna, PUTIH) < 4.6:
        warna = "#" + "".join(f"{int(int(warna[i : i + 2], 16) * 0.94):02X}" for i in (1, 3, 5))
    return warna


def gaya_warna(warna: str) -> str:
    """Isi atribut style. --w: warnanya, --t: tulisan di atasnya, --g: warna itu sebagai tulisan."""
    return f"--w:{warna};--t:{tulisan(warna)};--g:{digelapkan(warna)}"
