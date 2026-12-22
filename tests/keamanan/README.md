# Uji keamanan hak akses

Uji dari luar lewat HTTP: tiap endpoint dicoba sebagai Administrator, bekas Admin (role hanya di semester lalu),
Waka Kurikulum, Tata Usaha, guru, wali kelas, siswa, dan Administrator sekolah lain.

## Syarat

- Bash (di Windows: Git Bash)
- PHP dengan `pdo_pgsql`, `composer install` sudah dijalankan
- PostgreSQL 14 atau lebih baru (cukup programnya: `initdb`, `pg_ctl`, `psql`, `createdb`)
- Python 3
- Port 55432, 8765–8769, 9911–9915 bebas (dua yang pertama bisa diganti: `UJI_PG_PORT`, `UJI_APP_PORT`)

## Menjalankan

```bash
export PG_BIN="/c/Program Files/PostgreSQL/14/bin"   # bila pg_ctl tidak ada di PATH
bash tests/keamanan/jalankan.sh                      # semua rangkaian
bash tests/keamanan/jalankan.sh setting tu           # sebagian saja
SIMPAN_HASIL=1 bash tests/keamanan/jalankan.sh       # folder hasil & log tidak dihapus
```

Rangkaian: `periode akses akun backup foto_cover pd rombel ttd setting prakerin dashboard status_penilaian kunci_rombel generate_nilai detil_penilaian ketidakhadiran kokurikuler catatan_walas walas leger transkrip cetak_semester nilai_saya masuk_siswa tu sinkron cetak`.

## Aman terhadap data asli

Skrip membuat cluster PostgreSQL dan folder `storage` **sementara**, mengisinya dengan data buatan
(`@uji.test`), lalu menghapusnya. Password akun contoh dan `APP_KEY` dibuat acak setiap kali.
Skrip menolak berjalan bila konfigurasi/rute Laravel sedang di-cache. Jangan jalankan di server produksi.

## Uji tampilan (opsional)

`ui/ui.js` membuka aplikasi uji di Microsoft Edge dan mencetak menu serta tombol yang tampil per role.
Hasilnya dibaca manual (tidak ada lulus/gagal), jadi tidak ikut dijalankan bila rangkaian tidak disebut.
Butuh Node 18+ dan `public/build` yang terbaru.

```bash
(cd tests/keamanan/ui && npm install)
bash tests/keamanan/jalankan.sh ui
```
