// Mengingat papan coba di browser ini selama 24 jam sejak terakhir dibuka, supaya tidak hilang saat dimuat ulang.
// Isinya hanya kode acak. Kode kosong berarti lupakan.
export default function ({ data }) {
  const aman = location.protocol === 'https:' ? '; Secure' : ''
  document.cookie = `tugasku_coba=${data.kode}; Path=/; Max-Age=${data.kode ? data.detik : 0}; SameSite=Lax${aman}`
}
