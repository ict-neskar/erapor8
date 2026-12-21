import { $api } from '@/utils/api'

/** Keluar dari akun: cabut token, kosongkan data sesi, lalu ke halaman masuk. */
export const useLogout = () => {
  const ability = useAbility()
  const sesi = ['sekolah', 'semester', 'roles', 'accessToken', 'languages', 'userData', 'userAbilityRules', 'profilePhotoPath'].map(nama => useCookie(nama))
  return () => $api('/auth/logout', {
    method: 'GET',
    async onResponse() {
      sesi.forEach(cookie => { cookie.value = null })
      localStorage.removeItem('adminAsal')
      ability.update([])
      setTimeout(() => window.location.replace('/login'), 100)
    },
    onResponseError({ response }) {
      console.log(response._data.errors)
    },
  })
}
