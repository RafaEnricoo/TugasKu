// Pemilih warna mata kuliah: kotak warna, bidang untuk warna bebas, dan contoh label yang ikut berubah.
// Nilainya dikirim bersama form. Kosong berarti otomatis.

const terang = (hex) => {
  const [r, g, b] = [1, 3, 5]
    .map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map((k) => (k <= 0.04045 ? k / 12.92 : ((k + 0.055) / 1.055) ** 2.4))
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}
const kontrasPutih = (hex) => 1.05 / (terang(hex) + 0.05)

const keHex = (rgb) => `#${rgb.map((k) => Math.round(k).toString(16).padStart(2, '0')).join('')}`.toUpperCase()
const keRgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16))

// Bidang warna: x adalah jenis warna, y dari muda ke gelap. Lajur paling kanan abu-abu.
// Campuran putih dan hitamnya sama dengan gradien .bidang di gaya.css.
const BATAS_ABU = 0.94
function dasar(x) {
  if (x > BATAS_ABU) return [128, 128, 128]
  const h = (x / BATAS_ABU) * 360
  return [0, 8, 4].map((n) => {
    const k = (n + h / 30) % 12
    return 255 * (0.53 - 0.4 * Math.max(-1, Math.min(k - 3, 9 - k, 1)))
  })
}
function warnaDi(x, y) {
  const ke = y < 0.5 ? 255 : 0
  const kadar = y < 0.5 ? (1 - 2 * y) * 0.85 : (2 * y - 1) * 0.8
  return keHex(dasar(x).map((k) => k + (ke - k) * kadar))
}
function letak(hex) {
  const tuju = keRgb(hex)
  let hasil = [0, 0.5]
  let jarak = Infinity
  for (let i = 0; i <= 100; i++) {
    for (let j = 0; j <= 40; j++) {
      const d = keRgb(warnaDi(i / 100, j / 40)).reduce((n, k, c) => n + (k - tuju[c]) ** 2, 0)
      if (d < jarak) [jarak, hasil] = [d, [i / 100, j / 40]]
    }
  }
  return hasil
}
const RONA = Array.from({ length: 25 }, (_, i) => `${keHex(dasar((i / 24) * BATAS_ABU))} ${((i / 24) * BATAS_ABU * 100).toFixed(2)}%`)
RONA.push(`#808080 ${BATAS_ABU * 100}%`, '#808080 100%')
const jepit = (n) => Math.min(1, Math.max(0, n))

export default function ({ data, parentElement, setStateValue }) {
  let akar = parentElement.querySelector('.tk-warna')
  if (!akar) {
    akar = document.createElement('div')
    akar.className = 'tk-warna'
    akar.innerHTML = `
      <div class="atas"><span id="tk-warna-label">Warna</span><b class="contoh"></b>
        <button type="button" class="otomatis">Otomatis</button></div>
      <div class="kotak" role="group" aria-labelledby="tk-warna-label"></div>
      <div class="bidang" role="slider" tabindex="0" aria-label="Warna lain, geser dengan tombol panah"><i></i></div>`
    for (const [hex, nama] of Object.entries(data.palet)) {
      const b = document.createElement('button')
      b.type = 'button'
      b.dataset.warna = hex
      b.title = nama
      b.setAttribute('aria-label', nama)
      b.style.setProperty('--w', hex)
      akar.querySelector('.kotak').append(b)
    }
    akar.style.setProperty('--rona', RONA.join(','))
    akar.pilihan = data.awal
    akar.disentuh = false
    parentElement.append(akar)
  }
  const cari = (s) => akar.querySelector(s)
  const bidang = cari('.bidang')
  const isian = document.querySelector('.st-key-isi-matkul')

  // Mata kuliah yang sudah punya warna tetap memakai warnanya, yang baru mendapat warna bebas berikutnya.
  const otomatis = (matkul) => (matkul !== data.matkul && data.terpakai[matkul]) || data.berikut
  const matkulKini = () => isian?.querySelector('input')?.value?.trim() || isian?.querySelector('[data-baseweb="select"] [value]')?.textContent?.trim() || ''

  function gambar() {
    const matkul = matkulKini()
    const pindah = !data.tetap && data.matkul && matkul && matkul !== data.matkul && !akar.disentuh
    const pilihan = pindah ? '' : akar.pilihan
    const warna = pilihan || otomatis(matkul)
    akar.style.setProperty('--w', warna)
    akar.style.setProperty('--t', kontrasPutih(warna) >= 3 ? '#fff' : '#14231E')
    cari('.contoh').textContent = matkul || data.sebutan
    akar.querySelectorAll('[data-warna]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.warna === pilihan))
    cari('.otomatis').setAttribute('aria-pressed', !pilihan)
    bidang.classList.toggle('dipakai', Boolean(pilihan) && !(pilihan in data.palet))
    bidang.setAttribute('aria-valuetext', warna)
    if (akar.letakUntuk !== warna) [akar.letak, akar.letakUntuk] = [letak(warna), warna]
    bidang.style.setProperty('--x', akar.letak[0])
    bidang.style.setProperty('--y', akar.letak[1])
  }

  function pilih(warna) {
    akar.pilihan = warna
    akar.disentuh = true
    gambar()
  }

  akar.onclick = (e) => {
    const b = e.target.closest('button')
    if (!b) return
    pilih(b.dataset.warna || '')
    setStateValue('warna', akar.pilihan)
  }
  const kirim = () => setStateValue('warna', akar.pilihan)
  function pindah(x, y) {
    const warna = warnaDi(x, y)
    akar.letak = [x, y]
    akar.letakUntuk = warna
    pilih(warna)
  }
  const ikuti = (e) => {
    const r = bidang.getBoundingClientRect()
    pindah(jepit((e.clientX - r.left) / r.width), jepit((e.clientY - r.top) / r.height))
  }
  bidang.onpointerdown = (e) => {
    bidang.setPointerCapture(e.pointerId)
    ikuti(e)
  }
  bidang.onpointermove = (e) => bidang.hasPointerCapture(e.pointerId) && ikuti(e)
  bidang.onlostpointercapture = kirim
  bidang.onkeydown = (e) => {
    const arah = { ArrowLeft: [-0.02, 0], ArrowRight: [0.02, 0], ArrowUp: [0, -0.05], ArrowDown: [0, 0.05] }[e.key]
    if (!arah) return
    e.preventDefault()
    pindah(jepit(akar.letak[0] + arah[0]), jepit(akar.letak[1] + arah[1]))
    kirim()
  }

  const pengamat = new MutationObserver(gambar)
  if (isian) pengamat.observe(isian, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['value'] })
  isian?.addEventListener('input', gambar)
  gambar()
  return () => {
    pengamat.disconnect()
    isian?.removeEventListener('input', gambar)
  }
}
