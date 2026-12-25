"""Jenjang sekolah: sebutan, tingkat, dan contoh yang menyesuaikan di semua halaman."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Jenjang:
    pelajaran: str  # sebutan untuk mata kuliah atau mata pelajaran
    satuan: str  # Semester atau Kelas
    tingkat: range
    contoh: tuple[str, ...]  # contoh kalimat untuk tulis cepat
    berjurusan: bool = False
    mapel: tuple[str, ...] = ()  # pilihan siap pakai, kosong untuk kuliah karena tiap jurusan berbeda


SEKOLAH = (
    "PR halaman 42 #Matematika senin !tinggi",
    "Ulangan bab 3 #Bahasa-Indonesia besok",
    "Kliping #Seni-Budaya 5 hari lagi",
)
UMUM = ("Matematika", "Bahasa Indonesia", "Bahasa Inggris", "Pendidikan Agama", "Pendidikan Pancasila", "PJOK", "Seni Budaya")

JENJANG = {
    "SD": Jenjang("mata pelajaran", "Kelas", range(1, 7), SEKOLAH, False, (*UMUM, "IPAS")),
    "SMP": Jenjang("mata pelajaran", "Kelas", range(7, 10), SEKOLAH, False, (*UMUM, "IPA", "IPS", "Informatika", "Prakarya")),
    "SMA/SMK": Jenjang(
        "mata pelajaran", "Kelas", range(10, 13), SEKOLAH, True,
        (*UMUM, "Fisika", "Kimia", "Biologi", "Sejarah", "Geografi", "Ekonomi", "Sosiologi", "Informatika"),
    ),
    "Kuliah": Jenjang(
        "mata kuliah", "Semester", range(1, 15),
        ("Laporan jobsheet 6 #PBO senin !tinggi", "Kuis bab 3 #Statistika besok", "Presentasi #Bahasa-Inggris 5 hari lagi"), True,
    ),
}  # fmt: skip
JENJANG_AWAL = "Kuliah"


@dataclass(frozen=True)
class Profil:
    jenjang: str = JENJANG_AWAL
    tingkat: int = 0  # 0 berarti belum diatur
    diatur: bool = False
    nama: str = ""  # kosong berarti memakai nama dari akun Google
    jurusan: str = ""

    @property
    def isi(self) -> Jenjang:
        return JENJANG[self.jenjang]

    @property
    def ringkas(self) -> str:
        """Satu baris di bawah nama: jurusan jika ada, jika tidak jenjangnya, lalu semester atau kelas."""
        utama = self.jurusan if self.isi.berjurusan and self.jurusan else self.jenjang
        return f"{utama}, {self.masa}" if self.masa else utama

    @property
    def masa(self) -> str:
        """Misalnya "Semester 3" atau "Kelas 8". Kosong jika tingkatnya belum diatur."""
        return f"{self.isi.satuan} {self.tingkat}" if self.tingkat else ""
