// Tautan cetak bertanda tangan: server memeriksa hak akun lalu memberi tautan PDF yang berlaku ±5 menit
// (POST /api/cetak/tautan). Tautan biasa tidak membawa header Authorization, jadi rute /cetak/rapor-* dan
// /cetak/sertifikat hanya bisa dibuka lewat tautan ini.
import { $api } from '@/utils/api'

export const tautanCetak = async (jenis, parameter) => {
  const res = await $api('/cetak/tautan', { method: 'POST', body: { jenis, ...parameter } })
  return res.url
}

export const pesanGalat = error =>
  error?.data?.message || 'Rapor tidak dapat dibuka. Coba lagi, atau masuk ulang bila sesi habis.'

// Buka PDF di tab baru. Tab dibuka lebih dulu (sinkron dengan klik) supaya tidak diblokir popup blocker.
// Mengembalikan teks galat, atau null bila berhasil.
export const bukaCetak = async (jenis, parameter) => {
  const jendela = window.open('', '_blank')
  try {
    const url = await tautanCetak(jenis, parameter)
    if (jendela) jendela.location.href = url
    else window.open(url, '_blank')
    return null
  } catch (error) {
    jendela?.close()
    return pesanGalat(error)
  }
}

// Buka alamat biasa (dokumen yang belum memakai tautan bertanda tangan).
export const bukaUrl = url => {
  window.open(url, '_blank')
  return null
}
