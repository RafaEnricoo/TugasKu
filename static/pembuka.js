// Pembuka satu layar: logo ditulis besar di tengah, lalu mengecil ke tempatnya di halaman masuk
// sementara papan hijau menyusut menjadi panel kiri. Diputar sekali tiap halaman dimuat.
const TULIS = 1950 // logo selesai ditulis dan distabilo, ditambah jeda sebentar untuk dibaca
const PINDAH = 850
const LAJU = 'cubic-bezier(.72,0,.18,1)'
const akar = document.documentElement

export default async function () {
  if (document.tkPembuka) return
  document.tkPembuka = true
  const beres = () => akar.classList.add('tk-pembuka-selesai')
  const panel = document.querySelector('.st-key-pintu-masuk')
  const tujuan = panel?.querySelector('img')
  if (!tujuan || matchMedia('(prefers-reduced-motion: reduce)').matches) return beres()

  const layar = document.createElement('div')
  layar.className = 'tk-pembuka'
  layar.setAttribute('aria-hidden', 'true')
  layar.innerHTML = '<i></i><img alt="">'
  const [papan, logo] = layar.children
  document.body.append(layar)
  let lewati
  const dilewati = new Promise((lanjut) => (lewati = lanjut))
  layar.addEventListener('pointerdown', lewati)
  addEventListener('keydown', lewati, { once: true })
  const tunggu = (ms) => Promise.race([dilewati, new Promise((lanjut) => setTimeout(lanjut, ms))])

  try {
    const siap = new Promise((lanjut) => (logo.onload = logo.onerror = lanjut))
    logo.src = tujuan.src.replace('logo-terang', 'logo-masuk')
    await Promise.race([siap, new Promise((lanjut) => setTimeout(lanjut, 1500))])
    await tunggu(TULIS)

    const p = panel.getBoundingClientRect()
    const a = logo.getBoundingClientRect()
    const b = tujuan.getBoundingClientRect()
    tujuan.style.visibility = 'hidden'
    akar.classList.add('tk-pembuka-selesai')
    const opsi = { duration: PINDAH, easing: LAJU, fill: 'forwards' }
    const susut = `inset(0 ${Math.max(0, innerWidth - p.right)}px ${Math.max(0, innerHeight - p.bottom)}px 0)`
    papan.animate({ clipPath: ['inset(0 0 0 0)', susut] }, opsi)
    papan.animate({ opacity: [1, 0] }, { duration: 350, delay: PINDAH - 200, easing: 'ease-out', fill: 'forwards' })
    const pindah = `translate(${b.left - a.left}px, ${b.top - a.top}px) scale(${b.width / a.width})`
    await logo.animate({ transform: ['none', pindah] }, opsi).finished
    tujuan.style.visibility = ''
    logo.style.visibility = 'hidden'
    await new Promise((lanjut) => setTimeout(lanjut, 200))
  } finally {
    removeEventListener('keydown', lewati)
    tujuan.style.visibility = ''
    beres()
    layar.remove()
  }
}
