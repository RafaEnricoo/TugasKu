// Bilah atas: tab aktif yang meluncur, dan timer fokus yang terlihat dari halaman mana pun.
const KUNCI = 'tugasku-fokus'
const HABIS = 'tugasku-habis' // ditulis juga oleh fokus.js
const TENANG = matchMedia('(prefers-reduced-motion: reduce)')
const baca = () => JSON.parse(sessionStorage.getItem(KUNCI) || 'null')
const belumDilihat = () => {
  const h = JSON.parse(sessionStorage.getItem(HABIS) || 'null')
  return h && !h.dilihat ? h : null
}
const simpan = (s) => sessionStorage.setItem(KUNCI, JSON.stringify(s))
const sisa = (s) => (s.berakhir ? Math.max(0, s.berakhir - Date.now()) : s.sisa)

const GERAK = { duration: 420, easing: 'cubic-bezier(.32,.72,0,1)' }

// Dua baris tab memakai cara yang sama: di bilah atas (laptop), dan di baris kedua (tablet tegak dan HP).
// lekuk: lebar lengkung di kaki tab, sama dengan yang di gaya.css.
const BARIS = [
  {
    lekuk: 22,
    menu: '[data-testid="stTopNavLink"]',
    aktif: (m) => m.hasAttribute('aria-current'),
    rumah: () => document.querySelector('[data-testid="stHeader"]'),
  },
  {
    lekuk: 10,
    menu: '.st-key-menu-hp a',
    aktif: (m) => Boolean(m.closest('[class*="-kini"]')),
    // Streamlit membuat ulang menu ini di setiap halaman, jadi tabnya tinggal di luar menu.
    rumah: () => {
      const app = document.querySelector('.stApp')
      let e = app?.querySelector(':scope > .tk-hp')
      if (app && !e) {
        e = document.createElement('div')
        e.className = 'tk-hp'
        app.append(e)
      }
      return e
    },
  },
]

// Tab aktif adalah lapisan di atas menu, berisi salinan tulisan berwarna gelap. Lapisan itu
// dipotong di tepi kiri dan kanan tab, jadi warna tulisan berganti tepat saat tab melewatinya.
// Semua gerakan hanya memakai transform supaya tetap halus walau halaman sedang dimuat.
function pasangTab({ lekuk, menu: MENU, aktif, rumah }) {
  const kepala = rumah()
  if (!kepala) return () => {}
  let tab = kepala.querySelector('.tk-tab-aktif')
  if (!tab) {
    tab = document.createElement('div')
    tab.className = 'tk-tab-aktif'
    tab.setAttribute('aria-hidden', 'true')
    tab.innerHTML =
      '<i class="kiri"></i><i class="kanan"></i><div class="klip-kiri"><div class="klip-kanan"><div class="tulisan"></div></div></div>'
    tab.tk = { pilihan: -1, batas: 0 }
    kepala.append(tab)
  }
  const ingat = tab.tk // bertahan saat Streamlit memanggil ulang komponen ini
  const bagian = ['.kiri', '.kanan', '.klip-kiri', '.klip-kanan', '.tulisan'].map((q) => tab.querySelector(q))
  const menu = () => [...document.querySelectorAll(MENU)]
  const bulat = (x) => Math.round(x * devicePixelRatio) / devicePixelRatio

  function salinTulisan(semua) {
    const k = kepala.getBoundingClientRect()
    const letak = semua.map((m) => {
      const r = m.getBoundingClientRect()
      return `left:${r.left - k.left}px;width:${r.width}px`
    })
    const tanda = letak.join() + getComputedStyle(document.documentElement).getPropertyValue('--terlambat')
    const isi = bagian[4]
    if (isi.dataset.tanda === tanda) return
    isi.dataset.tanda = tanda
    isi.replaceChildren(
      ...semua.map((m, i) => {
        const salinan = m.cloneNode(true)
        for (const a of ['data-testid', 'href', 'data-aktif', 'aria-current']) salinan.removeAttribute(a)
        salinan.classList.add('tk-label')
        salinan.classList.toggle('awal', i === 0)
        salinan.tabIndex = -1
        salinan.style.cssText = letak[i]
        return salinan
      }),
    )
  }

  // Letak tiap bagian jika tab membentang dari l sampai r.
  function susun(l, r) {
    const w = kepala.clientWidth
    return [l - lekuk, r, l, r - l - w, w - r].map((x) => `translateX(${x}px)`)
  }

  function ke(semua, nomor) {
    const tujuan = semua[nomor]
    if (!tujuan?.offsetWidth || !kepala.clientWidth) return kepala.classList.remove('tk-siap')
    semua.forEach((m) => m.toggleAttribute('data-aktif', m === tujuan))
    salinTulisan(semua)
    const [t, k] = [tujuan.getBoundingClientRect(), kepala.getBoundingClientRect()]
    const [l, r] = [bulat(t.left - k.left), bulat(t.right - k.left)]
    const letak = `${l} ${r} ${kepala.clientWidth}`
    const siap = kepala.classList.contains('tk-siap')
    if (siap && tab.dataset.letak === letak) return
    // Meluncur hanya saat berpindah menu. Kalau cuma ukurannya yang berubah, langsung pindah.
    const luncur = siap && ingat.pilihan !== nomor && !TENANG.matches
    const awal = susun(bagian[0].getBoundingClientRect().left - k.left + lekuk, bagian[1].getBoundingClientRect().left - k.left)
    const akhir = susun(l, r)
    tab.dataset.letak = letak
    ingat.pilihan = nomor
    kepala.classList.add('tk-siap')
    bagian.forEach((b, i) => {
      b.getAnimations().forEach((a) => a.cancel())
      b.style.transform = akhir[i]
      if (luncur) b.animate([{ transform: awal[i] }, { transform: akhir[i] }], GERAK)
    })
  }

  // Selama halaman tujuan belum terbuka, menu yang diklik yang dianggap aktif.
  const samakan = () => {
    const semua = menu()
    if (!semua.length) return
    const kini = semua.findIndex(aktif)
    // Saat halaman berganti, menunya sempat kosong atau belum lengkap. Tab ditahan di tempatnya.
    if (performance.now() < ingat.batas && kini !== ingat.pilihan) {
      if (semua.length === bagian[4].childElementCount) ke(semua, ingat.pilihan)
      return
    }
    ingat.batas = 0
    ke(semua, kini)
  }
  const klik = (e) => {
    const tujuan = e.target.closest?.(MENU)
    if (!tujuan || e.ctrlKey || e.metaKey || e.shiftKey) return
    ingat.batas = performance.now() + 3000
    const semua = menu()
    ke(semua, semua.indexOf(tujuan))
  }
  const pantau = new MutationObserver(samakan)
  const bilah = kepala.querySelector('[data-testid="stToolbar"]')
  if (bilah) pantau.observe(bilah, { subtree: true, childList: true, attributes: true, attributeFilter: ['aria-current'] })
  const ukuran = new ResizeObserver(samakan)
  menu().forEach((m) => ukuran.observe(m))
  const jaga = setInterval(samakan, 400) // Safari tidak melapor saat angka merah di tab hilang
  document.addEventListener('click', klik, true)
  addEventListener('resize', samakan)
  samakan()
  return () => {
    pantau.disconnect()
    ukuran.disconnect()
    clearInterval(jaga)
    document.removeEventListener('click', klik, true)
    removeEventListener('resize', samakan)
  }
}

// Streamlit mencabut jendela seketika saat ditutup. Salinannya dipudarkan sebentar supaya tidak lenyap mendadak.
function haluskanTutup() {
  if (document.tkPengamat || matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const JENDELA = '[data-testid="stDialog"]'
  document.tkPengamat = new MutationObserver((catatan) => {
    for (const { removedNodes } of catatan) {
      for (const e of removedNodes) {
        const asli = e.nodeType !== 1 || e.classList.contains('tk-pergi') ? null : e.matches(JENDELA) ? e : e.querySelector(JENDELA)
        if (!asli?.querySelector('.tk-lengkap')) continue
        const salinan = asli.cloneNode(true)
        salinan.classList.add('tk-pergi')
        salinan.inert = true
        document.body.append(salinan)
        const lama = { duration: 170, easing: 'ease-in', fill: 'forwards' }
        salinan.firstElementChild.animate({ transform: ['none', 'translateY(10px) scale(.985)'] }, lama)
        salinan.animate({ opacity: [1, 0] }, lama)
        setTimeout(() => salinan.remove(), 170)
      }
    }
  })
  document.tkPengamat.observe(document.body, { childList: true, subtree: true })
}

export default function ({ parentElement, setTriggerValue }) {
  haluskanTutup()
  let wadah = parentElement.querySelector('.tk-penanda')
  if (!wadah) {
    wadah = document.createElement('div')
    wadah.className = 'tk-penanda'
    wadah.innerHTML = `
      <button class="tk-putar"><svg viewBox="0 0 24 24" aria-hidden="true">
        <path class="jeda" d="M7 5h3.500v14H7zM13.500 5H17v14h-3.500z"/><path class="main" d="M8.500 5v14l10.500-7z"/>
      </svg></button><button class="tk-sisa"></button>`
    wadah.hidden = true
    parentElement.append(wadah)
  }
  const [putar, waktu] = wadah.querySelectorAll('button')

  // Saat pengguna sedang di tab lain, judul tab ikut memberi tahu.
  function judulTab(h) {
    const JUDUL = 'Waktunya habis! | TugasKu'
    if (h && document.hidden) {
      if (document.title === JUDUL) return
      document.tkJudul = document.title
      document.title = JUDUL
    } else if (document.tkJudul) {
      if (document.title === JUDUL) document.title = document.tkJudul
      document.tkJudul = null
    }
  }

  function gambar() {
    const s = baca()
    const h = s ? null : belumDilihat()
    judulTab(h)
    // Di halaman Fokus, timer besarnya yang bekerja.
    wadah.hidden = !(s || h) || Boolean(document.querySelector('.tk-timer'))
    wadah.classList.toggle('habis', Boolean(h))
    putar.hidden = Boolean(h)
    if (wadah.hidden) return
    if (h) {
      wadah.classList.remove('jalan', 'genting')
      waktu.textContent = 'Waktu habis'
      waktu.title = h.istirahat ? 'Istirahat selesai' : h.nama
      waktu.setAttribute('aria-label', `Waktu habis, buka halaman Fokus: ${waktu.title}`)
      return
    }
    const ms = sisa(s)
    if (s.berakhir && ms === 0) {
      sessionStorage.removeItem(KUNCI)
      sessionStorage.setItem(HABIS, JSON.stringify(s))
      document.tkBunyi?.()
      if (!s.istirahat) setTriggerValue('usai', { id: s.id, menit: s.menit })
      return
    }
    const detik = Math.ceil(ms / 1000)
    waktu.textContent = `${Math.floor(detik / 60)}:${String(detik % 60).padStart(2, '0')}`
    waktu.title = s.istirahat ? 'Istirahat' : s.nama
    waktu.setAttribute('aria-label', `Buka halaman Fokus: ${waktu.title}`)
    putar.title = s.berakhir ? 'Jeda timer' : 'Lanjutkan timer'
    putar.setAttribute('aria-label', putar.title)
    wadah.classList.toggle('jalan', Boolean(s.berakhir))
    wadah.classList.toggle('genting', Boolean(s.berakhir) && detik <= 10)
    wadah.style.setProperty('--maju', `${100 - ms / (s.menit * 600)}%`)
  }

  putar.onclick = () => {
    const s = baca()
    if (!s) return
    simpan(s.berakhir ? { ...s, sisa: sisa(s), berakhir: null } : { ...s, berakhir: Date.now() + s.sisa })
    gambar()
  }
  waktu.onclick = () => setTriggerValue('buka', { id: (baca() || belumDilihat())?.id ?? null })

  // Streamlit memanggil fungsi ini lagi setiap halaman dimuat ulang, jadi yang lama dilepas dulu.
  document.tkLepasBilah?.()
  const lepasTab = BARIS.map(pasangTab)
  const detak = setInterval(gambar, 250)
  gambar()
  const lepas = () => {
    clearInterval(detak)
    lepasTab.forEach((f) => f())
  }
  document.tkLepasBilah = lepas
  return lepas
}
