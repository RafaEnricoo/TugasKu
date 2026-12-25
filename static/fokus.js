// Timer belajar. Keadaannya disimpan di sessionStorage, jadi tetap berjalan
// saat halaman dimuat ulang atau pengguna membuka menu lain.
const KUNCI = 'tugasku-fokus'
const PILIHAN = [15, 25, 50]
const ISTIRAHAT = 5
const LANGKAH = 5
const MAKS = { fokus: 90, istirahat: 30 }
const KUNCI_LAMA = 'tugasku-lama-fokus' // pilihan terakhir diingat
const baca = () => JSON.parse(sessionStorage.getItem(KUNCI) || 'null')
const simpan = (s) => (s ? sessionStorage.setItem(KUNCI, JSON.stringify(s)) : sessionStorage.removeItem(KUNCI))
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
  ;[660, 880].forEach((nada, i) => {
    const [osilator, volume, t] = [suara.createOscillator(), suara.createGain(), suara.currentTime + i * 0.22]
    osilator.frequency.value = nada
    volume.gain.setValueAtTime(0.16, t)
    volume.gain.exponentialRampToValueAtTime(0.001, t + 0.5)
    osilator.connect(volume).connect(suara.destination)
    osilator.start(t)
    osilator.stop(t + 0.5)
  })
}

const LAYAR = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5"/></svg>'

function kerangka() {
  const pilihan = PILIHAN.map((m) => `<button data-menit="${m}">${m} menit</button>`).join('')
  return `
    <div class="tk-timer-atas"><span class="tk-timer-matkul"></span><button class="layar" title="Layar penuh" aria-label="Layar penuh">${LAYAR}</button></div>
    <p class="tk-timer-tugas"></p>
    <div class="tk-timer-tengah"><button class="ubah" data-ubah="-1" aria-label="Kurangi 5 menit">−</button>
    <div class="tk-timer-angka" role="timer"><div class="angka"></div><div class="stabilo" aria-hidden="true"><div class="angka"></div></div></div>
    <button class="ubah" data-ubah="1" aria-label="Tambah 5 menit">+</button></div>
    <div class="tk-timer-aksi">
      <div class="tk-timer-pilih" role="group" aria-label="Lama belajar">${pilihan}<button data-menit="${ISTIRAHAT}" data-istirahat>Istirahat</button></div>
      <button class="akhiri"></button><button class="utama"></button>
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
    if (selesai) document.tkBunyi?.()
    if (s.istirahat) atur(lamaTerakhir(), false) // sehabis istirahat, siap fokus lagi
    else setTriggerValue('usai', { id: s.id, menit: lama })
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

  function gambar() {
    let s = baca()
    if (s?.berakhir && sisa(s) === 0) {
      catat(s, true)
      s = null
    }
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
    cari('.utama').textContent = !s ? (istirahat ? 'Mulai istirahat' : data.kosong ? 'Tambah tugas' : 'Mulai fokus') : jalan ? 'Jeda' : 'Lanjutkan'
    cari('.akhiri').textContent = istirahat ? 'Akhiri' : 'Akhiri dan catat'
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
    if (tombol.classList.contains('layar')) {
      if (document.fullscreenElement) document.exitFullscreen()
      else wadah.requestFullscreen()
    } else if (tombol.dataset.menit) {
      atur(Number(tombol.dataset.menit), 'istirahat' in tombol.dataset)
    } else if (tombol.dataset.ubah) {
      atur(menit + LANGKAH * Number(tombol.dataset.ubah), rehat)
    } else if (tombol.classList.contains('utama') && data.kosong && !s && !rehat) {
      setTriggerValue('tambah', true)
    } else if (tombol.classList.contains('utama')) {
      siapkanSuara()
      if (!s) simpan({ ...data, menit, istirahat: rehat, berakhir: Date.now() + menit * 60000 })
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
