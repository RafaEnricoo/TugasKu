// Pemilih warna mata kuliah: kotak warna, pita untuk warna bebas, dan contoh label yang ikut berubah.
// Nilainya dikirim bersama form. Kosong berarti otomatis.

const terang = (hex) => {
  const [r, g, b] = [1, 3, 5]
    .map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map((k) => (k <= 0.04045 ? k / 12.92 : ((k + 0.055) / 1.055) ** 2.4))
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}
const kontrasPutih = (hex) => 1.05 / (terang(hex) + 0.05)

function hslKeHex(h, s, l) {
  const f = (n) => {
    const k = (n + h / 30) % 12
    const w = l - s * Math.min(l, 1 - l) * Math.max(-1, Math.min(k - 3, 9 - k, 1))
    return Math.round(w * 255).toString(16).padStart(2, '0')
  }
  return `#${f(0)}${f(8)}${f(4)}`.toUpperCase()
}

// Warna paling cerah di rona itu yang masih cocok dengan tulisan putih.
function dariRona(rona) {
  let l = 0.62
  let hex = hslKeHex(rona, 0.85, l)
  while (kontrasPutih(hex) < 4.5) hex = hslKeHex(rona, 0.85, (l -= 0.005))
  return hex
}

function ronaDari(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
  const maks = Math.max(r, g, b)
  const beda = maks - Math.min(r, g, b)
  if (!beda) return 0
  const h = maks === r ? ((g - b) / beda) % 6 : maks === g ? (b - r) / beda + 2 : (r - g) / beda + 4
  return Math.round((h * 60 + 360) % 360)
}

const PITA = Array.from({ length: 37 }, (_, i) => dariRona(i * 10 % 360)).join(',')

export default function ({ data, parentElement, setStateValue }) {
  let akar = parentElement.querySelector('.tk-warna')
  if (!akar) {
    akar = document.createElement('div')
    akar.className = 'tk-warna'
    akar.innerHTML = `
      <div class="atas"><span id="tk-warna-label">Warna mata kuliah</span><b class="contoh"></b></div>
      <div class="kotak" role="group" aria-labelledby="tk-warna-label"></div>
      <div class="bawah"><input type="range" min="0" max="359" aria-label="Geser untuk warna lain">
        <button type="button" class="otomatis">Otomatis</button></div>`
    for (const [hex, nama] of Object.entries(data.palet)) {
      const b = document.createElement('button')
      b.type = 'button'
      b.dataset.warna = hex
      b.title = nama
      b.setAttribute('aria-label', nama)
      b.style.setProperty('--w', hex)
      akar.querySelector('.kotak').append(b)
    }
    akar.style.setProperty('--pita', PITA)
    akar.pilihan = data.awal
    akar.disentuh = false
    parentElement.append(akar)
  }
  const cari = (s) => akar.querySelector(s)
  const pita = cari('input')
  const isian = document.querySelector('.st-key-isi-matkul')

  // Mata kuliah yang sudah punya warna tetap memakai warnanya, yang baru mendapat warna bebas berikutnya.
  const otomatis = (matkul) => (matkul !== data.matkul && data.terpakai[matkul]) || data.berikut
  const matkulKini = () => isian?.querySelector('input')?.value?.trim() || isian?.querySelector('[data-baseweb="select"] [value]')?.textContent?.trim() || ''

  function gambar() {
    const matkul = matkulKini()
    const pindah = data.matkul && matkul && matkul !== data.matkul && !akar.disentuh
    const pilihan = pindah ? '' : akar.pilihan
    const warna = pilihan || otomatis(matkul)
    akar.style.setProperty('--w', warna)
    cari('.contoh').textContent = matkul || 'Mata kuliah'
    akar.querySelectorAll('[data-warna]').forEach((b) => b.setAttribute('aria-pressed', b.dataset.warna === pilihan))
    cari('.otomatis').setAttribute('aria-pressed', !pilihan)
    pita.classList.toggle('dipakai', Boolean(pilihan) && !(pilihan in data.palet))
    if (document.activeElement !== pita || !akar.menggeser) pita.value = ronaDari(warna)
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
  pita.oninput = () => {
    akar.menggeser = true
    pilih(dariRona(Number(pita.value)))
  }
  pita.onchange = () => {
    akar.menggeser = false
    setStateValue('warna', akar.pilihan)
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
