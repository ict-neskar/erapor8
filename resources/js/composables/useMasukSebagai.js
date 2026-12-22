import { $api } from '@/utils/api'

// Sesi asal disimpan di localStorage, bukan cookie: gabungannya bisa melewati batas 4 KB per cookie.
const KUNCI = 'adminAsal'
const SESI = ['accessToken', 'userData', 'userAbilityRules', 'sekolah', 'semester', 'roles', 'profilePhotoPath']

/** "Masuk sebagai" guru/siswa: simpan sesi pengguna asal, pakai sesi akun yang dibuka, dan kembali lagi. */
export const useMasukSebagai = () => {
  const sesi = Object.fromEntries(SESI.map(nama => [nama, useCookie(nama)]))
  const asal = ref(JSON.parse(localStorage.getItem(KUNCI) || 'null'))
  const memuat = ref(false)
  // Muat ulang penuh: $user/$semester/$roles dibaca dari cookie saat aplikasi dimuat
  const buka = halaman => setTimeout(() => window.location.replace(halaman), 100)

  /** @param hasil jawaban login dari server @param halaman tujuan saat kembali ke akun asal */
  const masuk = (hasil, halaman) => {
    // Bila bertingkat (admin → guru → siswa), "kembali" tetap ke akun pertama
    if (!localStorage.getItem(KUNCI)) {
      const isi = Object.fromEntries(SESI.map(nama => [nama, sesi[nama].value]))
      localStorage.setItem(KUNCI, JSON.stringify({ ...isi, halaman }))
    }
    sesi.userAbilityRules.value = hasil.userAbility
    sesi.userData.value = hasil.userData
    sesi.accessToken.value = hasil.accessToken
    sesi.sekolah.value = hasil.sekolah
    sesi.semester.value = hasil.semester
    sesi.roles.value = hasil.roles
    sesi.profilePhotoPath.value = hasil.userData.profile_photo_path
    buka('/')
  }

  const kembali = async () => {
    memuat.value = true
    try {
      await $api('/auth/logout', { method: 'GET' }) // cabut token akun yang dibuka
    } catch (e) {
      console.error(e)
    }
    SESI.forEach(nama => { sesi[nama].value = asal.value[nama] })
    localStorage.removeItem(KUNCI)
    buka(asal.value.halaman ?? '/pengaturan/pengguna')
  }

  return { asal, memuat, masuk, kembali }
}
