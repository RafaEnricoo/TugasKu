"""Jenjang sekolah: sebutan, tingkat, dan contoh yang menyesuaikan di semua halaman."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Jenjang:
    pelajaran: str  # sebutan untuk mata kuliah atau mata pelajaran
    satuan: str  # Semester atau Kelas
    tingkat: range
    contoh: tuple[str, ...]  # contoh kalimat untuk tulis cepat
    mapel: tuple[str, ...] = ()  # pilihan siap pakai, kosong untuk kuliah karena tiap jurusan berbeda


SEKOLAH = (
    "PR halaman 42 #Matematika senin !tinggi",
    "Ulangan bab 3 #Bahasa-Indonesia besok",
    "Kliping #Seni-Budaya 5 hari lagi",
)
UMUM = ("Matematika", "Bahasa Indonesia", "Bahasa Inggris", "Pendidikan Agama", "Pendidikan Pancasila", "PJOK", "Seni Budaya")

JENJANG = {
    "SD": Jenjang("mata pelajaran", "Kelas", range(1, 7), SEKOLAH, (*UMUM, "IPAS")),
    "SMP": Jenjang("mata pelajaran", "Kelas", range(7, 10), SEKOLAH, (*UMUM, "IPA", "IPS", "Informatika", "Prakarya")),
    "SMA/SMK": Jenjang(
        "mata pelajaran", "Kelas", range(10, 13), SEKOLAH,
        (*UMUM, "Fisika", "Kimia", "Biologi", "Sejarah", "Geografi", "Ekonomi", "Sosiologi", "Informatika"),
    ),
    "Kuliah": Jenjang(
        "mata kuliah", "Semester", range(1, 15),
        ("Laporan jobsheet 6 #PBO senin !tinggi", "Kuis bab 3 #Statistika besok", "Presentasi #Bahasa-Inggris 5 hari lagi"),
    ),
}  # fmt: skip
JENJANG_AWAL = "Kuliah"


@dataclass(frozen=True)
class Profil:
    jenjang: str = JENJANG_AWAL
    tingkat: int = 0  # 0 berarti belum diatur
    diatur: bool = False

    @property
    def isi(self) -> Jenjang:
        return JENJANG[self.jenjang]

    @property
    def masa(self) -> str:
        """Misalnya "Semester 3" atau "Kelas 8". Kosong jika tingkatnya belum diatur."""
        return f"{self.isi.satuan} {self.tingkat}" if self.tingkat else ""
