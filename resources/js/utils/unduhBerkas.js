import { $api } from './api'

/**
 * Unduh berkas dari rute yang wajib login. window.open() tidak membawa token, jadi berkas diambil lewat $api
 * lalu disimpan lewat tautan sementara. Galat dilempar sebagai Error berisi pesan untuk pengguna.
 */
export const unduhBerkas = async (url, namaBawaan) => {
  try {
    const res = await $api.raw(url, { baseURL: '', responseType: 'blob' })
    const cocok = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(res.headers.get('content-disposition') ?? '')
    const tautan = document.createElement('a')
    tautan.href = URL.createObjectURL(res._data)
    tautan.download = cocok ? decodeURIComponent(cocok[1]) : namaBawaan
    tautan.click()
    setTimeout(() => URL.revokeObjectURL(tautan.href), 10000)
  } catch (error) {
    // Jawaban galat ikut bertipe blob
    let data = null
    try { data = JSON.parse(await error.data.text()) } catch { /* bukan JSON */ }
    throw new Error(data?.message ?? 'Berkas gagal diunduh. Coba lagi.')
  }
}
