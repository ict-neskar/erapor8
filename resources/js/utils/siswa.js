// Pembantu tampilan portal peserta didik (dan halaman tanggapan wali kelas).
export const galatPortal = e => Object.values(e?.data?.errors ?? {})[0]?.[0]
  || e?.data?.message || 'Data tidak dapat dimuat. Periksa jaringan lalu coba lagi.'

const ROMAWI = { 10: 'X', 11: 'XI', 12: 'XII', 13: 'XIII' }

/** Baris semester dari API → "XI Ganjil" */
export const labelKelas = s => `${ROMAWI[s.tingkat] ?? s.kelas} ${s.ganjil ? 'Ganjil' : 'Genap'}`
export const tahunAjaran = s => s.nama_semester.split(' ')[0]
export const desimal = n => n == null ? '–' : n.toLocaleString('id-ID', { minimumFractionDigits: 1, maximumFractionDigits: 1 })

/** Nama di e-Rapor huruf besar semua. */
export const namaRapi = nama => (nama ?? '').toLowerCase().replace(/(^|[\s.\-])\p{L}/gu, h => h.toUpperCase())
export const inisial = nama => (nama ?? '').split(/\s+/).filter(Boolean).slice(0, 2).map(k => k[0]).join('')

/** Foto HP sering di atas batas 5 MB: kecilkan di perangkat bila bisa, kalau tidak kirim apa adanya. */
export const kecilkanFoto = async berkas => {
  if (berkas.size < 1_500_000) return berkas
  try {
    const gambar = await createImageBitmap(berkas)
    const skala = Math.min(1, 2400 / Math.max(gambar.width, gambar.height))
    const kanvas = document.createElement('canvas')
    kanvas.width = Math.round(gambar.width * skala)
    kanvas.height = Math.round(gambar.height * skala)
    kanvas.getContext('2d').drawImage(gambar, 0, 0, kanvas.width, kanvas.height)
    return await new Promise(selesai => kanvas.toBlob(b => selesai(b ?? berkas), 'image/jpeg', 0.85))
  } catch {
    return berkas
  }
}
