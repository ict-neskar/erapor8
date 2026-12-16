// Menu Rapor untuk Admin, Waka Kurikulum & Tata Usaha (dipisah dari walas.js agar menu admin tersusun per bagian)
export default [
  {
    // Admin & Waka Kurikulum: Cetak Rapor kelas mana pun (isi sama dengan Wali Kelas → Cetak Rapor, termasuk ZIP)
    title: 'Cetak Rapor Kelas',
    to: 'cetak-rapor-kelas',
    icon: { icon: 'tabler-printer' },
    action: 'read',
    subject: 'Cetak_Rapor_Kelas',
  },
  {
    // Admin, Waka Kurikulum & Tata Usaha (lihat/unduh): transkrip Kelas X–XII (siswa aktif & alumni)
    title: 'Transkrip Nilai',
    icon: { icon: 'tabler-certificate' },
    action: 'read',
    subject: 'Transkrip_Nilai',
    children: [
      {
        title: 'Semua Kelas',
        to: 'transkrip-nilai',
        icon: { icon: 'tabler-hand-finger-right' },
        action: 'read',
        subject: 'Transkrip_Nilai',
      },
      {
        title: 'Kelas XII',
        to: 'transkrip-nilai-kelas-xii',
        icon: { icon: 'tabler-hand-finger-right' },
        action: 'read',
        subject: 'Transkrip_Nilai',
      },
    ],
  },
]
