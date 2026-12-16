import bottom from './bottom'
import dashboard from './dashboard'
import penilaian from './penilaian'
import pkl from './pkl'
import projek from './projek'
import raporAdmin from './rapor-admin'
import referensi from './referensi'
import settings from './settings'
import sinkronisasi from './sinkronisasi'
import ukk from './ukk'
import wakakur from './wakakur'
import walas from './walas'

// Judul bagian hanya tampil bagi pemilik subject-nya; menu guru tetap seperti biasa.
const bagian = (heading, subject = 'Administrator') => ({ heading, action: 'read', subject })

export default [
  ...dashboard,
  bagian('Data Sekolah'),
  ...sinkronisasi,
  ...referensi,
  ...penilaian,
  ...ukk,
  ...projek,
  ...walas,
  ...pkl,
  ...wakakur,
  bagian('Rapor', 'Cetak_Rapor_Kelas'),
  ...raporAdmin,
  bagian('Sistem'),
  ...settings,
  bagian('Akun', 'Web'),
  ...bottom,
]
