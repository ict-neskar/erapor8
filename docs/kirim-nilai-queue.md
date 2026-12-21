# Kirim Nilai ke Dapodik lewat Queue

Tombol **Kirim Data** (Sinkronisasi → Dapodik → Rombongan Belajar) tidak lagi mengirim di dalam request web.
Tombol hanya membuat satu baris `kirim_nilai_log` dan men-dispatch `App\Jobs\KirimNilaiRombelJob` (satu job per rombel),
lalu langsung merespons. Halaman melakukan polling `GET /api/sinkronisasi/status-kirim-nilai` tiap 3 detik selama ada proses aktif.

## Perilaku
- Matev berstatus terkirim (`status = 1`) dilewati. `status = 1` baru diset bila matev **dan semua nilainya** sukses,
  sehingga proses yang terputus dapat dilanjutkan. Tombol **Kirim Ulang** mengirim semuanya (mis. setelah nilai diubah).
- Kunci rombel: indeks unik parsial pada `kirim_nilai_log` (satu proses `menunggu/berjalan` per rombel). Proses yang
  macet > 1 jam dilepas otomatis saat tombol ditekan lagi.
- Tiap request HTTP: timeout 30 dtk, retry 3x (jeda 500 ms). Error ditangkap per matev (`\Throwable`) dan ditampilkan di kolom Status Kirim.
- URL & token Dapodik dibaca dari pengaturan di server, tidak lagi dikirim dari browser dan tidak masuk tabel `jobs`.
- Tiap matev dicatat di `storage/logs` (`KirimNilai`: jumlah request dan durasi) untuk mengukur beban sebenarnya.
- Jumlah request per rombel = 1 per matev + 1 per nilai per matev (mis. 15 matev x 36 siswa = 555 request).
  Pengiriman batch belum dipakai: belum ada bukti di repo ini bahwa `postNilai` Dapodik menerima banyak nilai sekaligus.

## Menjalankan queue worker
Jalankan migrasi (`php artisan migrate --force`, atau `AUTOMIGRATE=true` di Docker), pastikan `.env` berisi `QUEUE_CONNECTION=database`, lalu:

    php artisan queue:work --queue=default --timeout=3600 --tries=1 --sleep=3

Worker harus selalu hidup dan di-restart setelah deploy (`php artisan queue:restart`).

Linux (Supervisor), `/etc/supervisor/conf.d/erapor-worker.conf`:

    [program:erapor-worker]
    command=php /var/www/html/artisan queue:work --timeout=3600 --tries=1 --sleep=3
    user=www-data
    autostart=true
    autorestart=true
    stopwaitsecs=3600

Docker: jalankan container kedua dari image yang sama dengan command di atas (atau tambahkan proses worker pada s6).
Windows (paket eRaporSMK): daftarkan perintah di atas sebagai layanan (mis. NSSM) atau Task Scheduler "saat startup".
Cek antrean: `php artisan queue:failed`.
