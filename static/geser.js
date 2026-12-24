// Menggeser kartu antar kolom di Papan tugas. Kartu asli tidak dipindah di sini:
// yang mengikuti kursor hanya salinannya, lalu Python yang mengubah status tugas.
const AMBANG = 6
const TENANG = matchMedia('(prefers-reduced-motion: reduce)')

export default function ({ data, setTriggerValue }) {
  const papan = () => document.querySelector('.st-key-papan')
  const daftarKolom = () => data.status.map((_, i) => document.querySelector(`.st-key-kolom-${i}`))
  const bersih = () =>
    document.querySelectorAll('.tk-diangkat, .tk-tujuan').forEach((e) => e.classList.remove('tk-diangkat', 'tk-tujuan'))
  // Streamlit memanggil fungsi ini lagi setiap halaman dimuat ulang.
  document.tkLepasGeser?.()
  let geser = null
  bersih()

  const kolomDi = (x) =>
    daftarKolom().findIndex((k) => {
      const r = k?.getBoundingClientRect()
      return r && x >= r.left - 12 && x <= r.right + 12
    })

  function tekan(e) {
    if (e.button !== 0 || e.pointerType === 'touch' || e.target.closest('button, a, input')) return
    const kartu = e.target.closest('[class*="st-key-kartu-"]')
    if (!kartu || !papan()?.contains(kartu)) return
    const id = Number(kartu.className.match(/st-key-kartu-(\d+)/)?.[1])
    const r = kartu.getBoundingClientRect()
    const asal = daftarKolom().findIndex((k) => k?.contains(kartu))
    geser = { id, kartu, asal, tujuan: asal, dx: e.clientX - r.left, dy: e.clientY - r.top, x0: e.clientX, y0: e.clientY, r, miring: 0 }
  }

  function angkat() {
    const { kartu, r } = geser
    const salinan = kartu.cloneNode(true)
    salinan.classList.add('tk-salinan')
    salinan.style.width = `${r.width}px`
    salinan.style.height = `${r.height}px`
    document.querySelector('.stApp').append(salinan)
    kartu.classList.add('tk-diangkat')
    document.body.style.cursor = 'grabbing'
    geser.salinan = salinan
  }

  function gerak(e) {
    if (!geser) return
    if (!geser.salinan) {
      if (Math.hypot(e.clientX - geser.x0, e.clientY - geser.y0) < AMBANG) return
      angkat()
    }
    e.preventDefault()
    const laju = e.clientX - (geser.xLalu ?? e.clientX)
    geser.xLalu = e.clientX
    geser.miring += (Math.max(-12, Math.min(12, laju * 1.4)) - geser.miring) * 0.25
    const [x, y] = [e.clientX - geser.dx, e.clientY - geser.dy]
    const putar = TENANG.matches ? '' : ` rotateZ(${geser.miring * 0.35 + 1.5}deg) rotateY(${geser.miring}deg) scale(1.03)`
    geser.salinan.style.transform = `translate(${x}px, ${y}px) perspective(700px)${putar}`
    const tujuan = kolomDi(e.clientX)
    if (tujuan !== geser.tujuan) {
      geser.tujuan = tujuan
      daftarKolom().forEach((k, i) => k?.classList.toggle('tk-tujuan', i === tujuan && i !== geser.asal))
    }
  }

  function lepas(e, batal = false) {
    if (!geser) return
    const { salinan, kartu, id, asal, tujuan, r } = geser
    geser = null
    if (!salinan) return
    document.body.style.cursor = ''
    getSelection()?.removeAllRanges()
    const pindah = !batal && tujuan >= 0 && tujuan !== asal
    const kolom = pindah ? daftarKolom()[tujuan].getBoundingClientRect() : null
    const [x, y] = pindah ? [kolom.left, Math.max(kolom.top + 60, 80)] : [r.left, r.top]
    const lama = TENANG.matches ? 0 : 200
    salinan.animate(
      { transform: `translate(${x}px, ${y}px) perspective(700px)`, opacity: pindah ? 0.4 : 1 },
      { duration: lama, easing: 'cubic-bezier(.2,.8,.3,1)', fill: 'forwards' },
    )
    setTimeout(() => {
      salinan.remove()
      if (!pindah) kartu.classList.remove('tk-diangkat')
      setTimeout(bersih, pindah ? 1500 : 0)
    }, lama)
    if (pindah) setTriggerValue('pindah', { id, status: data.status[tujuan] })
  }

  const batal = (e) => (e.type === 'keydown' ? e.key === 'Escape' && lepas(e, true) : lepas(e, true))
  document.addEventListener('pointerdown', tekan)
  document.addEventListener('pointermove', gerak)
  document.addEventListener('pointerup', lepas)
  document.addEventListener('pointercancel', batal)
  document.addEventListener('keydown', batal)

  document.tkLepasGeser = () => {
    geser?.salinan?.remove()
    document.body.style.cursor = ''
    document.removeEventListener('pointerdown', tekan)
    document.removeEventListener('pointermove', gerak)
    document.removeEventListener('pointerup', lepas)
    document.removeEventListener('pointercancel', batal)
    document.removeEventListener('keydown', batal)
    document.tkLepasGeser = null
  }
  return document.tkLepasGeser
}
