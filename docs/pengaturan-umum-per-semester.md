# Pengaturan Umum per semester — analisa dan rencana

Catatan perencanaan untuk branch terpisah (belum dikerjakan). Berdasarkan pembacaan kode `main` setelah rilis v8.0.5-neskar.4.

## 1. Keadaan sekarang

Pengaturan disimpan di tabel `settings` (`key`, `value`, `sekolah_id`, `semester_id`, `id`). Kolom `semester_id` (FK ke `ref.semester`) sudah ada sejak migrasi `2022_07_18_200954_change_settings_table`. Tidak ada unique index.

| Kelompok | Kunci | Cakupan sekarang |
|---|---|---|
| Per semester (`settings.semester_id`) | `tanggal_rapor`, `tanggal_rapor_kelas_akhir`, `tanggal_rapor_pts`, `tanggal_rapor_uts`, `jabatan` | sudah per semester |
| Per semester (tabel lain) | `kasek` (kepala sekolah), `rombel_empat_tahun` | sudah per semester |
| Per tahun pelajaran | `ttd_kepsek`, `ttd_tinggi`, `ttd_lebar`, `ttd_top`, `ttd_left` (`setting_per_tahun()`) | Ganjil dan Genap berbagi |
| Per sekolah (tanpa semester) | `zona`, `logo_sekolah`, `logo_dinas`, `kop_gambar`, `url_dapodik`, `token_dapodik`, `ttd_kepsek_cover`, `ttd_walas_rapor`, `pindah_ttd_kepsek`, `pindah_nama_kepsek`, `foto_rapor`, `foto_cover`, `transkrip_*` | global per sekolah |
| Global | `bg_login`, `app_version`, `db_version` | tanpa sekolah |

Halaman Pengaturan Umum menyimpan isian per semester di bawah semester yang dipilih saat login (parameter bernama `semester_aktif`; bukan "periode aktif" global). Jadi Administrator yang masuk ke semester lama sudah bisa mengisi nilai semester itu. Upstream (eraporsmk/erapor8) menyimpan dengan cara yang sama; fork hanya menambah `setting_per_tahun()`.

## 2. Mana yang masuk akal per semester

- **Per semester:** tanggal rapor (semua jenis), jabatan, kepala sekolah (sudah).
- **Boleh per semester (pilihan):** toggle `ttd_kepsek_cover`, `ttd_walas_rapor`, `pindah_ttd_kepsek`, `pindah_nama_kepsek`. Nilainya jarang berubah; per semester membuat cetak ulang semester lama mengikuti kebijakan saat itu.
- **Tetap global/per sekolah:** `zona`, logo, kop, token Dapodik, pengaturan pas foto, `transkrip_*` (transkrip melintasi semester).
- **Tetap per tahun:** TTD kepala sekolah beserta ukurannya.

## 3. Tempat setelan dibaca

- `CetakController`: `tanggal_rapor` dan `tanggal_rapor_kelas_akhir` (`rapor_akademik`, `rapor_nilai_akhir`, `rapor_akademik_old`), memakai `semester_id` dari URL; kepala sekolah lewat relasi `kepala_sekolah` dengan filter semester.
- View rapor (`rapor_lampiran`, `rapor_catatan`, `identitas_peserta_didik`, `layouts/cetak`): `jabatan` dan TTD dengan `semester_id` rombel siswa.
- `TranskripNilai`: kepala sekolah, jabatan, dan TTD memakai semester aktif.
- `SettingController::show/update`: baca dan tulis, termasuk `reset_setting`.
- Cetak semester lama sudah memakai setelan semester itu, bukan semester aktif.

## 4. Masalah yang perlu diperbaiki (urutan prioritas)

1. **`tanggal_rapor` kosong jatuh ke tanggal hari ini.** Semester yang belum diisi mencetak tanggal cetak. Perlu peringatan jelas: di halaman Pengaturan Umum (semester ini belum punya tanggal rapor) dan saat cetak, bukan diam-diam memakai hari ini. `jabatan` kosong menghasilkan baris "Mengetahui," tanpa jabatan.
2. **Fallback baca** untuk kunci per semester. Urutan: (a) semester itu sendiri; (b) semester terdekat sebelumnya untuk sekolah yang sama, hanya dibaca, tidak ditulis; (c) nilai tanpa semester; (d) bawaan. Tanggal rapor sebaiknya tidak ikut fallback (tanggal lama menyesatkan); cukup peringatan.
3. **Salin ke semester baru.** Saat periode aktif diganti, jabatan, kepala sekolah, dan toggle disalin dari semester sebelumnya. Tanggal tidak disalin.
4. **Perbaikan `reset_setting`.** Penghapusan per `key` untuk kunci per semester menghapus semua semester. Perlu ikut memfilter `semester_id`, dan tombol resetnya mengirim semester yang sedang dibuka.

## 5. Usulan desain

- **Skema:** tanpa kolom baru. Setelah menghapus duplikat, tambahkan unique index parsial pada `(key, sekolah_id, semester_id)`. Duplikat saat ini mungkin ada karena `updateOrCreate` tanpa constraint.
- **Kode:** letakkan helper baru (mis. `get_setting_semester()` dan `salin_setting_semester()`) di berkas terpisah agar `functions.php` dan `SettingController` upstream tidak terlalu berubah. `get_setting()` tetap kompatibel.
- **Sinkronisasi:** `SinkronisasiController` hanya menulis `url_dapodik` dan `token_dapodik`; `Update.php` hanya `app_version` dan `db_version`. Tidak bersinggungan dengan kunci per semester.
- **Patch upstream:** konflik kode ada di `SettingController` (`show`, `update`, `reset_setting`) dan `functions.php`. Minimalkan perubahan di sana.

## 6. Risiko dan perkiraan

- Besar pekerjaan: sekitar 1–2 hari termasuk tes.
- Risiko sedang-rendah: fallback yang keliru bisa mengubah hasil cetak ulang semester lama; migrasi unique index perlu dedup lebih dulu; `reset_setting` harus diuji lintas semester.
- Tes: data dua semester, cetak semester lama tanpa tanggal (harus memberi peringatan), salin ke semester baru, reset satu semester tidak menghapus semester lain.
