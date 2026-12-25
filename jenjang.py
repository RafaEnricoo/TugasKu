"""Jenjang sekolah: sebutan, tingkat, dan contoh yang menyesuaikan di semua halaman."""

from dataclasses import dataclass


# Kelompok, kelas pertama, kelas terakhir, lalu nama mata pelajarannya.
Mapel = tuple[str, int, int, tuple[str, ...]]


@dataclass(frozen=True)
class Jenjang:
    pelajaran: str  # sebutan untuk mata kuliah atau mata pelajaran
    satuan: str  # Semester atau Kelas
    tingkat: range
    contoh: tuple[str, ...]  # contoh kalimat untuk tulis cepat
    contoh_jurusan: str = ""  # kosong berarti jenjang ini tidak punya jurusan
    mapel: tuple[Mapel, ...] = ()  # kosong untuk kuliah karena tiap jurusan berbeda

    def pilihan_mapel(self, tingkat: int = 0) -> dict[str, list[str]]:
        """Mata pelajaran per kelompok untuk satu kelas, atau untuk semua kelas jika tingkatnya 0."""
        hasil: dict[str, list[str]] = {}
        sudah: set[str] = set()
        for kelompok, awal, akhir, nama in self.mapel:
            if tingkat and not awal <= tingkat <= akhir:
                continue
            hasil.setdefault(kelompok, []).extend(n for n in nama if n not in sudah)
            sudah.update(nama)
        return {k: isi for k, isi in hasil.items() if isi}


# Susunannya mengikuti tabel per kelas di Lampiran II Permendikdasmen Nomor 13 Tahun 2025.
# Beberapa nama dipendekkan seperti yang biasa dipakai di sekolah, misalnya PJOK dan IPAS.
# Peraturan itu tidak merinci muatan lokal, jadi bahasa daerah di bawah hanya contoh yang umum.
WAJIB, PILIHAN, SENI, LOKAL = "Wajib", "Pilihan", "Seni dan prakarya", "Muatan lokal"
DASAR = ("Pendidikan Agama", "Pendidikan Pancasila", "Bahasa Indonesia", "Matematika")
KODING = "Koding dan Kecerdasan Artifisial"
CABANG_SENI = ("Seni Budaya", "Seni Musik", "Seni Rupa", "Seni Teater", "Seni Tari")
CABANG_PRAKARYA = ("Prakarya", "Prakarya Budi Daya", "Prakarya Kerajinan", "Prakarya Rekayasa", "Prakarya Pengolahan")
BAHASA_DAERAH = ("Bahasa Jawa", "Bahasa Sunda", "Bahasa Madura", "Bahasa Bali")

MAPEL_SD = (
    (WAJIB, 1, 6, (*DASAR, "PJOK")),
    (WAJIB, 3, 6, ("IPAS", "Bahasa Inggris")),
    (PILIHAN, 5, 6, (KODING,)),
    (SENI, 1, 6, CABANG_SENI),
    (LOKAL, 1, 6, BAHASA_DAERAH),
)
MAPEL_SMP = (
    (WAJIB, 7, 9, (*DASAR, "IPA", "IPS", "Bahasa Inggris", "PJOK", "Informatika")),
    (PILIHAN, 7, 9, (KODING,)),
    (SENI, 7, 9, (*CABANG_SENI, *CABANG_PRAKARYA)),
    (LOKAL, 7, 9, BAHASA_DAERAH),
)
MAPEL_SMA = (
    (WAJIB, 10, 12, (*DASAR, "Bahasa Inggris", "PJOK", "Sejarah")),
    (WAJIB, 10, 10, ("Fisika", "Kimia", "Biologi", "Sosiologi", "Ekonomi", "Geografi", "Informatika")),
    (PILIHAN, 11, 12, (
        "Matematika Tingkat Lanjut", "Fisika", "Kimia", "Biologi", "Geografi", "Sejarah Tingkat Lanjut", "Sosiologi", "Ekonomi",
        "Antropologi", "Bahasa Indonesia Tingkat Lanjut", "Bahasa Inggris Tingkat Lanjut", "Bahasa Arab", "Bahasa Jepang",
        "Bahasa Jerman", "Bahasa Korea", "Bahasa Mandarin", "Bahasa Prancis", "Informatika", "Prakarya dan Kewirausahaan",
    )),
    (PILIHAN, 10, 12, (KODING,)),
    (SENI, 10, 12, CABANG_SENI),
    (SENI, 10, 10, CABANG_PRAKARYA),
    (LOKAL, 10, 12, BAHASA_DAERAH),
)  # fmt: skip
MAPEL_SMK = (
    (WAJIB, 10, 12, DASAR),
    (WAJIB, 13, 13, ("Matematika",)),
    (WAJIB, 10, 13, ("Bahasa Inggris",)),
    (WAJIB, 10, 11, ("PJOK", "Sejarah")),
    (WAJIB, 10, 10, ("Informatika", "Projek IPAS", "Dasar-Dasar Program Keahlian")),
    (WAJIB, 11, 12, ("Konsentrasi Keahlian", "Kreativitas, Inovasi, dan Kewirausahaan")),
    (WAJIB, 12, 13, ("Praktik Kerja Lapangan",)),
    (PILIHAN, 10, 12, (KODING,)),
    (SENI, 10, 10, CABANG_SENI),
    (LOKAL, 10, 12, BAHASA_DAERAH),
)

SEKOLAH = (
    "PR halaman 42 #Matematika senin !tinggi",
    "Ulangan bab 3 #Bahasa-Indonesia besok",
    "Kliping #Seni-Budaya 5 hari lagi",
)
KULIAH = ("Laporan jobsheet 6 #PBO senin !tinggi", "Kuis bab 3 #Statistika besok", "Presentasi #Bahasa-Inggris 5 hari lagi")

JENJANG = {
    "SD": Jenjang("mata pelajaran", "Kelas", range(1, 7), SEKOLAH, mapel=MAPEL_SD),
    "SMP": Jenjang("mata pelajaran", "Kelas", range(7, 10), SEKOLAH, mapel=MAPEL_SMP),
    "SMA": Jenjang("mata pelajaran", "Kelas", range(10, 13), SEKOLAH, "IPA atau IPS", MAPEL_SMA),
    "SMK": Jenjang("mata pelajaran", "Kelas", range(10, 14), SEKOLAH, "Teknik Komputer dan Jaringan", MAPEL_SMK),
    "Kuliah": Jenjang("mata kuliah", "Semester", range(1, 15), KULIAH, "Teknik Informatika"),
}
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
        utama = self.jurusan if self.isi.contoh_jurusan and self.jurusan else self.jenjang
        return f"{utama}, {self.masa}" if self.masa else utama

    @property
    def masa(self) -> str:
        """Misalnya "Semester 3" atau "Kelas 8". Kosong jika tingkatnya belum diatur."""
        return f"{self.isi.satuan} {self.tingkat}" if self.tingkat else ""
