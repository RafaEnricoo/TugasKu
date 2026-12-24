// Klik di Kalender: tugas membuka rinciannya, bagian kosong sebuah tanggal menambah tugas di hari itu.
export default function ({ setTriggerValue }) {
  // Streamlit memanggil fungsi ini lagi setiap halaman dimuat ulang.
  document.tkLepasKalender?.()
  function klik(e) {
    const tugas = e.target.closest('.tk-bulan [data-tugas]')
    const hari = e.target.closest('.tk-bulan [data-tanggal]')
    if (tugas) setTriggerValue('tugas', Number(tugas.dataset.tugas))
    else if (hari) setTriggerValue('tanggal', hari.dataset.tanggal)
  }
  document.addEventListener('click', klik)
  document.tkLepasKalender = () => {
    document.removeEventListener('click', klik)
    document.tkLepasKalender = null
  }
  return document.tkLepasKalender
}
