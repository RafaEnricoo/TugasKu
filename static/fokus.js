// Timer belajar. Keadaannya disimpan di sessionStorage, jadi tetap berjalan
// saat halaman dimuat ulang atau pengguna membuka menu lain.
const KUNCI = 'tugasku-fokus'
const PILIHAN = [15, 25, 50]
const ISTIRAHAT = 5
const LANGKAH = 5
const GENTING = 10 // detik terakhir, stabilonya memerah
const MAKS = { fokus: 90, istirahat: 30 }
const KUNCI_LAMA = 'tugasku-lama-fokus' // pilihan terakhir diingat
const HABIS = 'tugasku-habis' // sesi yang baru selesai, menunggu pilihan berikutnya
const baca = () => JSON.parse(sessionStorage.getItem(KUNCI) || 'null')
const simpan = (s) => (s ? sessionStorage.setItem(KUNCI, JSON.stringify(s)) : sessionStorage.removeItem(KUNCI))
const bacaHabis = () => JSON.parse(sessionStorage.getItem(HABIS) || 'null')
const simpanHabis = (h) => (h ? sessionStorage.setItem(HABIS, JSON.stringify(h)) : sessionStorage.removeItem(HABIS))
const sisa = (s) => (s.berakhir ? Math.max(0, s.berakhir - Date.now()) : s.sisa)

let suara
function siapkanSuara() {
  if (!window.AudioContext) return // tanpa suara pun timernya tetap jalan
  suara ??= new AudioContext()
  suara.resume()
  document.tkBunyi = bunyikan // dipakai juga oleh penanda di bilah atas
}
function bunyikan() {
  if (!suara) return
  // Dua nada, diulang tiga kali supaya terdengar walau pengguna sedang menjauh.
  ;[660, 880, 660, 880, 660, 880].forEach((nada, i) => {
    const mulainya = suara.currentTime + Math.floor(i / 2) + (i % 2) * 0.22
    const [osilator, volume, t] = [suara.createOscillator(), suara.createGain(), mulainya]
    osilator.frequency.value = nada
    volume.gain.setValueAtTime(0.16, t)
    volume.gain.exponentialRampToValueAtTime(0.001, t + 0.5)
    osilator.connect(volume).connect(suara.destination)
    osilator.start(t)
    osilator.stop(t + 0.5)
  })
}

const TUTUP = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>'
const IKON = {
  main: '<path class="isi" d="M8 5.200v13.600L19 12z"/>',
  jeda: '<path class="isi" d="M7 5h3.600v14H7zM13.400 5H17v14h-3.600z"/>',
  henti: '<rect class="isi" x="6" y="6" width="12" height="12" rx="2"/>',
  centang: '<path d="M5 12.500l4.500 4.500L19 7.500"/>',
  cangkir: '<path d="M5 9h11v5a5 5 0 0 1-5 5h-1a5 5 0 0 1-5-5zM16 10h1.500a2.500 2.500 0 0 1 0 5H16M8.500 3v2.500M12.500 3v2.500"/>',
  silang: '<path d="M7 7l10 10M17 7L7 17"/>',
  tambah: '<path d="M12 5v14M5 12h14"/>',
}
const LAYAR = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/></svg>'

function kerangka() {
  const pilihan = PILIHAN.map((m) => `<button data-menit="${m}">${m} menit</button>`).join('')
  return `
    <div class="tk-timer-atas"><span class="tk-timer-matkul"></span><button class="layar tutup" title="Tutup" aria-label="Tutup">${TUTUP}</button><button class="layar penuh" title="Layar penuh" aria-label="Layar penuh">${LAYAR}</button></div>
    <p class="tk-timer-tugas" aria-live="polite"></p>
    <div class="tk-timer-tengah"><button class="ubah" data-ubah="-1" aria-label="Kurangi 5 menit">−</button>
    <div class="tk-timer-angka" role="timer"><div class="angka"></div><div class="stabilo" aria-hidden="true"><div class="angka"></div></div></div>
    <button class="ubah" data-ubah="1" aria-label="Tambah 5 menit">+</button></div>
    <div class="tk-timer-aksi">
      <div class="tk-timer-pilih" role="group" aria-label="Lama belajar">${pilihan}<button data-menit="${ISTIRAHAT}" data-istirahat>Istirahat</button></div>
      <button class="tuntas"></button><button class="akhiri"></button><button class="utama"></button>
    </div>`
}

export default function ({ data, parentElement, setTriggerValue }) {
  parentElement.tkBersih?.()
  let wadah = parentElement.querySelector('.tk-timer')
  if (!wadah) {
    wadah = document.createElement('div')
    wadah.className = 'tk-timer'
    wadah.innerHTML = kerangka()
    parentElement.append(wadah)
  }
  const cari = (q) => wadah.querySelector(q)
  const lamaTerakhir = () => {
    const m = Number(localStorage.getItem(KUNCI_LAMA))
    return m >= LANGKAH && m <= MAKS.fokus ? m : 25
  }
  // Memilih tugas lain berarti layar selesai sudah tidak diperlukan.
  const pilihan = String(data.id ?? '')
  if (wadah.dataset.tugas && wadah.dataset.tugas !== pilihan) simpanHabis(null)
  wadah.dataset.tugas = pilihan
  let menit = Number(wadah.dataset.menit) || lamaTerakhir()
  let rehat = wadah.dataset.rehat === 'ya'

  function atur(m, istirahat) {
    rehat = istirahat
    menit = Math.max(LANGKAH, Math.min(MAKS[rehat ? 'istirahat' : 'fokus'], m))
    wadah.dataset.menit = menit
    wadah.dataset.rehat = rehat ? 'ya' : ''
    if (!rehat) localStorage.setItem(KUNCI_LAMA, menit)
  }

  function catat(s, selesai) {
    const lama = Math.round((s.menit * 60000 - sisa(s)) / 60000)
    simpan(null)
    if (selesai) {
      document.tkBunyi?.()
      simpanHabis(s)
    }
    if (s.istirahat) atur(lamaTerakhir(), false) // sehabis istirahat, siap fokus lagi
    else setTriggerValue('usai', { id: s.id, menit: lama })
  }

  // Ditulis hanya saat berubah, supaya tombol tidak diganti di tengah klik.
  function label(q, ikon, teks) {
    const tombol = cari(q)
    if (tombol.dataset.isi === ikon + teks) return
    tombol.dataset.isi = ikon + teks
    tombol.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${IKON[ikon]}</svg><span>${teks}</span>`
  }

  // Angka digambar dua kali: terang di papan, dan gelap di atas sapuan stabilo.
  function gambarAngka(teks, bergerak) {
    for (const angka of wadah.querySelectorAll('.angka')) {
      // Hanya angka yang berubah yang diganti, supaya hanya angka itu yang bergerak.
      if (angka.children.length !== teks.length) angka.innerHTML = [...teks].map(() => '<span></span>').join('')
      ;[...teks].forEach((h, i) => {
        const e = angka.children[i]
        if (e.textContent === h) return
        const pertama = e.textContent === ''
        e.textContent = h
        e.className = h === ':' ? 'titik' : ''
        if (!pertama && bergerak) {
          void e.offsetWidth
          e.classList.add('ganti')
        }
      })
    }
  }

  function mulai(isi, lama, istirahat) {
    siapkanSuara()
    simpanHabis(null)
    simpan({ ...isi, menit: lama, istirahat, dilihat: false, berakhir: Date.now() + lama * 60000 })
  }

  function gambarHabis(h) {
    if (!h.dilihat && !document.hidden) simpanHabis({ ...h, dilihat: true })
    gambarAngka(h.istirahat ? 'Lanjut?' : 'Mantap!', false)
    wadah.style.setProperty('--maju', 1)
    wadah.style.setProperty('--w', h.istirahat ? '#2A5C4E' : h.warna)
    wadah.style.setProperty('--t', h.istirahat ? '#fff' : h.tulisan || '#fff')
    const isi = {
      '.tk-timer-matkul': h.istirahat ? 'Istirahat selesai' : h.matkul,
      '.tk-timer-tugas': h.istirahat ? 'Sudah segar lagi? Yuk, balik fokus.' : `${h.menit} menit fokus beres! Habis ini mau apa?`,
    }
    for (const [q, teks] of Object.entries(isi)) if (cari(q).textContent !== teks) cari(q).textContent = teks
    if (!h.istirahat) label('.utama', 'cangkir', `Istirahat ${ISTIRAHAT} menit`)
    else if (data.kosong) label('.utama', 'tambah', 'Tambah tugas')
    else label('.utama', 'main', 'Mulai fokus')
    if (h.istirahat) label('.akhiri', 'silang', 'Nanti dulu')
    else label('.akhiri', 'main', `Lanjut ${h.menit} menit`)
    label('.tuntas', 'centang', 'Tugasnya selesai')
    cari('.akhiri').hidden = false
    cari('.tuntas').hidden = h.istirahat
    cari('.tk-timer-pilih').hidden = true
    wadah.querySelectorAll('.ubah').forEach((b) => (b.style.visibility = 'hidden'))
  }

  function klikHabis(h, tombol) {
    if (tombol.classList.contains('utama') && h.istirahat && data.kosong) {
      simpanHabis(null)
      setTriggerValue('tambah', true)
    } else if (tombol.classList.contains('utama')) {
      if (!h.istirahat) mulai(h, ISTIRAHAT, true)
      else mulai(data, menit, false)
    } else if (tombol.classList.contains('akhiri') && !h.istirahat) {
      mulai(h, h.menit, false)
    } else {
      simpanHabis(null)
      if (tombol.classList.contains('tuntas')) setTriggerValue('tuntas', { id: h.id })
    }
  }

  function gambar() {
    let s = baca()
    if (s?.berakhir && sisa(s) === 0) {
      catat(s, true)
      s = null
    }
    const h = s ? null : bacaHabis()
    wadah.classList.toggle('habis', Boolean(h))
    cari('.tutup').hidden = !h
    if (h) {
      wadah.classList.remove('jalan', 'genting')
      return gambarHabis(h)
    }
    cari('.tuntas').hidden = true
    const total = s ? s.menit : menit
    const ms = s ? sisa(s) : total * 60000
    const detik = Math.ceil(ms / 1000)
    const jalan = Boolean(s?.berakhir)
    const istirahat = s ? s.istirahat : rehat
    gambarAngka(`${String(Math.floor(detik / 60)).padStart(2, '0')}:${String(detik % 60).padStart(2, '0')}`, jalan)
    wadah.style.setProperty('--maju', 1 - ms / (total * 60000))
    wadah.style.setProperty('--w', istirahat ? '#2A5C4E' : (s || data).warna)
    wadah.style.setProperty('--t', istirahat ? '#fff' : (s || data).tulisan || '#fff')
    cari('.tk-timer-matkul').textContent = istirahat ? 'Istirahat' : (s || data).matkul
    cari('.tk-timer-tugas').textContent = istirahat ? 'Jauh dari layar sebentar, minum, regangkan badan.' : (s || data).tugas
    wadah.classList.toggle('jalan', jalan)
    wadah.classList.toggle('genting', jalan && detik <= GENTING)
    if (jalan) label('.utama', 'jeda', 'Jeda')
    else if (s) label('.utama', 'main', 'Lanjutkan')
    else if (istirahat) label('.utama', 'cangkir', 'Mulai istirahat')
    else if (data.kosong) label('.utama', 'tambah', 'Tambah tugas')
    else label('.utama', 'main', 'Mulai fokus')
    label('.akhiri', 'henti', istirahat ? 'Akhiri' : 'Akhiri dan catat')
    cari('.akhiri').hidden = !s
    cari('.tk-timer-pilih').hidden = Boolean(s)
    wadah.querySelectorAll('[data-menit]').forEach((b) => {
      const cocok = 'istirahat' in b.dataset ? rehat : !rehat && Number(b.dataset.menit) === menit
      b.setAttribute('aria-pressed', cocok)
    })
    wadah.querySelectorAll('.ubah').forEach((b) => {
      b.style.visibility = s ? 'hidden' : ''
      b.disabled = b.dataset.ubah === '1' ? menit >= MAKS[rehat ? 'istirahat' : 'fokus'] : menit <= LANGKAH
    })
  }

  function klik(e) {
    const tombol = e.target.closest('button')
    if (!tombol) return
    const s = baca()
    const h = s ? null : bacaHabis()
    if (tombol.classList.contains('penuh')) {
      if (document.fullscreenElement) document.exitFullscreen()
      else wadah.requestFullscreen()
    } else if (h) {
      klikHabis(h, tombol)
    } else if (tombol.dataset.menit) {
      atur(Number(tombol.dataset.menit), 'istirahat' in tombol.dataset)
    } else if (tombol.dataset.ubah) {
      atur(menit + LANGKAH * Number(tombol.dataset.ubah), rehat)
    } else if (tombol.classList.contains('utama') && data.kosong && !s && !rehat) {
      setTriggerValue('tambah', true)
    } else if (tombol.classList.contains('utama')) {
      siapkanSuara()
      if (!s) mulai(data, menit, rehat)
      else if (s.berakhir) simpan({ ...s, sisa: sisa(s), berakhir: null })
      else simpan({ ...s, berakhir: Date.now() + s.sisa })
    } else if (s) catat(s, false)
    gambar()
  }

  wadah.addEventListener('click', klik)
  const detak = setInterval(gambar, 250)
  gambar()
  parentElement.tkBersih = () => {
    clearInterval(detak)
    wadah.removeEventListener('click', klik)
  }
  return parentElement.tkBersih
}
