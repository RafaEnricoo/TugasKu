// Timer belajar. Keadaannya disimpan di sessionStorage, jadi tetap berjalan
// saat halaman dimuat ulang atau pengguna membuka menu lain.
const KUNCI = 'tugasku-fokus'
const PILIHAN = [15, 25, 50]
const baca = () => JSON.parse(sessionStorage.getItem(KUNCI) || 'null')
const simpan = (s) => (s ? sessionStorage.setItem(KUNCI, JSON.stringify(s)) : sessionStorage.removeItem(KUNCI))
const sisa = (s) => (s.berakhir ? Math.max(0, s.berakhir - Date.now()) : s.sisa)

let suara
function siapkanSuara() {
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

export default function ({ data, parentElement, setTriggerValue }) {
  parentElement.tkBersih?.()
  let wadah = parentElement.querySelector('.tk-timer')
  if (!wadah) {
    wadah = document.createElement('div')
    wadah.className = 'tk-timer'
    wadah.innerHTML = `
      <p class="tk-timer-tugas"></p>
      <div class="tk-timer-angka" role="timer"></div>
      <div class="tk-timer-bar"><i></i></div>
      <div class="tk-timer-pilih" role="group" aria-label="Lama belajar">
        ${PILIHAN.map((m) => `<button data-menit="${m}">${m} menit</button>`).join('')}
      </div>
      <div class="tk-timer-aksi"><button class="utama"></button><button class="akhiri">Akhiri dan catat</button></div>`
    parentElement.append(wadah)
  }
  const cari = (q) => wadah.querySelector(q)
  let menit = Number(wadah.dataset.menit || 25)

  function catat(s, selesai) {
    const lama = Math.round((s.menit * 60000 - sisa(s)) / 60000)
    simpan(null)
    if (selesai) document.tkBunyi?.()
    setTriggerValue('usai', { id: s.id, menit: lama })
  }

  function gambar() {
    let s = baca()
    if (s?.berakhir && sisa(s) === 0) {
      catat(s, true)
      s = null
    }
    const ms = s ? sisa(s) : menit * 60000
    const detik = Math.ceil(ms / 1000)
    const teks = `${String(Math.floor(detik / 60)).padStart(2, '0')}:${String(detik % 60).padStart(2, '0')}`
    cari('.tk-timer-tugas').textContent = s ? s.nama : data.nama
    // Hanya angka yang berubah yang diganti, supaya hanya angka itu yang bergerak.
    const angka = cari('.tk-timer-angka')
    if (angka.children.length !== teks.length) angka.innerHTML = [...teks].map(() => '<span></span>').join('')
    ;[...teks].forEach((h, i) => {
      const e = angka.children[i]
      if (e.textContent === h) return
      const pertama = e.textContent === ''
      e.textContent = h
      e.className = h === ':' ? 'titik' : ''
      if (!pertama && s?.berakhir) {
        void e.offsetWidth
        e.classList.add('ganti')
      }
    })
    cari('.tk-timer-bar i').style.width = s ? `${100 - (100 * ms) / (s.menit * 60000)}%` : '0%'
    wadah.classList.toggle('jalan', Boolean(s?.berakhir))
    cari('.utama').textContent = !s ? 'Mulai fokus' : s.berakhir ? 'Jeda' : 'Lanjutkan'
    cari('.akhiri').hidden = !s
    cari('.tk-timer-pilih').hidden = Boolean(s)
    wadah.querySelectorAll('[data-menit]').forEach((b) => b.setAttribute('aria-pressed', Number(b.dataset.menit) === menit))
  }

  function klik(e) {
    const tombol = e.target.closest('button')
    if (!tombol) return
    const s = baca()
    if (tombol.dataset.menit) {
      menit = Number(tombol.dataset.menit)
      wadah.dataset.menit = menit
    } else if (tombol.className === 'utama') {
      siapkanSuara()
      if (!s) simpan({ id: data.id, nama: data.nama, menit, berakhir: Date.now() + menit * 60000 })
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
