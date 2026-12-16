const { chromium } = require('playwright-core')
const B = process.env.UJI_URL
const SANDI = process.env.UJI_SANDI
;(async () => {
  const browser = await chromium.launch({ channel: 'msedge', headless: true })
  for (const [u, sem] of [['tu'], ['waka'], ['admin'], ['guru'], ['bekas', '20212']]) {
    const ctx = await browser.newContext({ viewport: { width: 1400, height: 900 } })
    const page = await ctx.newPage()
    const errors = []
    page.on('pageerror', e => errors.push(e.message))
    await page.goto(B + '/login', { waitUntil: 'networkidle' })
    await page.locator('input').first().fill(u + '@uji.test')
    await page.locator('input[type=password]').fill(SANDI)
    if (sem) await page.route('**/api/auth/login', r => r.continue({ postData: JSON.stringify({ ...JSON.parse(r.request().postData()), semester_id: sem }) }))
    const sel = page.locator('.v-select').first()
    if (!sem && await sel.count()) {
      const mau = '2022/2023 Ganjil'
      if (!(await sel.innerText()).includes(mau)) { await sel.click(); await page.getByRole('option', { name: mau }).click() }
    }
    await page.locator('button[type=submit]').click()
    await page.waitForURL(url => !url.pathname.startsWith('/login'), { timeout: 30000 })
    await page.waitForLoadState('networkidle')
    await page.waitForTimeout(1500)
    const nav = await page.locator('.layout-vertical-nav').innerText()
    console.log(u, '| menu Cetak Rapor:', nav.includes('Cetak Rapor Kelas'), '| menu Transkrip:', nav.includes('Transkrip Nilai'), '| judul Rapor:', /\bRAPOR\b/i.test(nav))
    if (u === 'bekas') {
      console.log('    beranda: pesan khusus Admin/TU =', await page.getByText('Ringkasan sekolah hanya tersedia').count(), '| nama sekolah tampil =', await page.locator('.layout-page-content').getByText('SMK Uji A').count())
    } else {
      for (const path of ['/transkrip-nilai', '/transkrip-nilai/kelas-xii']) {
        await page.goto(B + path, { waitUntil: 'networkidle' })
        let info = new URL(page.url()).pathname
        if (info === path) {
          await page.locator('.v-input', { has: page.locator('input') }).nth(1).click()
          await page.getByRole('option', { name: 'XII A' }).click()
          await page.getByText('Siswa A').first().waitFor({ timeout: 20000 })
          const n = async t => await page.getByText(t).count()
          info += ` | pengaturan:${await n('Pengaturan Transkrip')} impor:${await n('Isi Nilai via Excel')} zip:${await n('PDF Semua Siswa (ZIP)')} excelKelas:${await n('Excel Satu Kelas')} kolom:[${(await page.locator('thead th').allInnerTexts()).join(',')}] tombolEdit:${await page.locator('tbody .tabler-edit').count()} pdf:${await page.locator(`tbody a[href^="/cetak/transkrip-nilai/"]`).count()} excel:${await page.locator(`tbody a[href^="/downloads/transkrip-nilai-siswa/"]`).count()}`
        }
        console.log('   ', path, '->', info)
      }
    }
    if (errors.length) console.log('    error JS:', errors.slice(0, 3))
    await ctx.close()
  }
  await browser.close()
})()
