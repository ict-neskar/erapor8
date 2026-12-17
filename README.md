<p align="center"><img src="http://app.erapor-smk.net/logo.png" width="600"></p>

## Server Requirements

PHP >= 8.2

Ctype PHP Extension

cURL PHP Extension

DOM PHP Extension

Fileinfo PHP Extension

Filter PHP Extension

Hash PHP Extension

Mbstring PHP Extension

OpenSSL PHP Extension

PCRE PHP Extension

PDO PHP Extension

Session PHP Extension

Tokenizer PHP Extension

XML PHP Extension

## Cara Install (Untuk Pengguna Baru)

- Clone Repositori ini

```bash
git clone https://github.com/eraporsmk/erapor8.git dataweb
cd dataweb
```

## Membuat file .env

```bash
cp .env.example .env
nano .env
```

- Koneksi Database

```bash
DB_HOST=127.0.0.1
DB_PORT=5432
DB_DATABASE=db_name
DB_USERNAME=db_user
DB_PASSWORD=db_pass
```

- Install Dependencies

```bash
composer install
```

## Generate App Key

```bash
php artisan key:generate
```

## Migration

- Membuat struktur table

```bash
php artisan migrate
```

- Jalankan seeder

```bash
php artisan db:seed
```

## Panduan Aplikasi

- Panduan instal aplikasi. Silahkan download [disini](https://drive.google.com/file/d/16Y8zR9aGE5B7pJUqMh9f15t0dmglom53/view?usp=sharing)

- Panduan penggunaan aplikasi (Login Admin). silahkan download [disini](https://drive.google.com/file/d/1qo7zEbzcfCPGEtvoq3Lip_bZ3XE8c0uU/view?usp=drive_link)

- Panduan penggunaan aplikasi (Login Guru). silahkan download [disini](https://drive.google.com/file/d/1r0lyGxrSZs45KcItw1lk6Jkn2nby8hff/view?usp=drive_link)

## Untuk pengguna windows

- **Cara update dari GitHub ini: lihat [PANDUAN-UPDATE-WINDOWS.md](PANDUAN-UPDATE-WINDOWS.md)** (lewat git) atau [Panduan-Update-eRapor-Windows.docx](Panduan-Update-eRapor-Windows.docx) (lewat ZIP, versi Word)

- Untuk pengguna lama (Path Versi 8). Silahkan download [disini](https://sourceforge.net/projects/erapor8-patch/files/latest/download)

- Untuk pengguna baru (Fresh Installer Versi 8). silahkan download [disini](https://sourceforge.net/projects/eraporv8/files/latest/download)

## Cara Install (Untuk Pengguna Lama)

- Clone Repositori ini

```bash
git clone https://github.com/eraporsmk/erapor8.git dataweb
cd dataweb
```

## Membuat file .env

```bash
cp .env.example .env
nano .env
```

- Koneksi Database

```bash
DB_HOST=127.0.0.1
DB_PORT=5432
DB_DATABASE=db_name
DB_USERNAME=db_user
DB_PASSWORD=db_pass
```

- Install Dependencies

```bash
composer install
```

## Update Versi Aplikasi

```bash
php artisan app:update
```

## Edit file .env untuk menampilkan foto profile

```APP_URL=http://localhost:8154```

Sesuaikan dengan alamat/domain yang dipakai

Kemudian tambah kode dibawah ini agar laman register tidak tersedia

```APP_REGISTRATION=false```

## Catatan khusus pengguna windows

- Konfigurasi koneksi database seperti dibawah ini

```
DB_CONNECTION=pgsql
DB_HOST=127.0.0.1

DB_PORT=58154
DB_DATABASE=windows
DB_USERNAME=windows
DB_PASSWORD=windows
```

## Catatan khusus untuk pengguna lama (ALL OS)

Untuk mengambil gambar/foto/logo yang telah di upload di aplikasi versi sebelumnya, silahkan copy dari aplikasi lama di folder storage/public, kemudian paste di aplikasi baru di folder storage/public

## Fitur Reset Password

Untuk mengaktifkan fitur reset password, silahkan edit file .env, cari kode dibawah ini:

```
MAIL_MAILER=smtp
MAIL_HOST=mailhog
MAIL_PORT=1025
MAIL_USERNAME=null
MAIL_PASSWORD=null
MAIL_ENCRYPTION=null
MAIL_FROM_ADDRESS="hello@example.com"
MAIL_FROM_NAME="${APP_NAME}"
```

Kemudian ganti dengan kode ini:

```
MAIL_MAILER=smtp
MAIL_HOST=smtp.gmail.com
MAIL_PORT=465
MAIL_USERNAME=eraporsmk@gmail.com
MAIL_PASSWORD=djpnstydwafqkygv
MAIL_ENCRYPTION=ssl
MAIL_FROM_ADDRESS=eraporsmk@gmail.com
MAIL_FROM_NAME="${APP_NAME}"
```

Kemudian simpan perubahan file .env lalu jalankan:

```
php artisan config:clear
```

Catatan: Tidak perlu merubah apapun, copy paste sesuai yang tertera di deskripsi

## Pengaturan akses Synchronizer

Berlaku untuk `/api/sinkronisasi/synchronizer` dan `/api/sinkronisasi/register`. Atur lewat `.env` atau
environment variable:

```
SYNC_SENSITIF_AKTIF=false
SYNC_ALLOWED_IPS=
SYNC_TRUSTED_PROXIES=
SYNC_CLOUDFLARE_MTLS=false
```

- `SYNC_SENSITIF_AKTIF`: endpoint sensitif, nyalakan (`true`) hanya saat dipakai, lalu kembalikan ke `false`.
  Tidak berlaku untuk `register`.
- `SYNC_ALLOWED_IPS`: IP/CIDR **publik** sekolah yang boleh mengakses, dipisah koma, mis. `203.0.113.0/30`
  (contoh, ganti dengan milik Anda). **Wajib diisi:** bila kosong, `register` selalu ditolak (synchronizer
  tidak dibatasi).
- `SYNC_TRUSTED_PROXIES`: IP/CIDR reverse proxy di depan aplikasi. `X-Forwarded-For`/`X-Real-IP` hanya dibaca
  dari alamat ini. `CF-Connecting-IP` hanya dipakai bila hop sebelumnya termasuk rentang Cloudflare
  (`config/cloudflare.php`, cara memperbaruinya tertulis di berkas itu).
- `SYNC_CLOUDFLARE_MTLS` (bawaan `false`): bila `true`, `CF-Connecting-IP` dipercaya untuk permintaan dari
  `SYNC_TRUSTED_PROXIES` tanpa memeriksa hop Cloudflare. **mTLS di IngressRoute e-Rapor wajib tetap aktif
  selama nilainya `true`.**

Setelah mengubah pengaturan, jalankan `php artisan config:clear` (atau `config:cache`).

### Kubernetes dengan Traefik (Cloudflare -> Traefik -> pod)

Konfigurasi di bawah **belum diuji pada cluster**. Yang diuji otomatis hanya cara aplikasi membaca header, dengan
alamat koneksi tiruan.

Di `env` pod aplikasi:

| Variabel | Isi |
|---|---|
| `TRUSTED_PROXY` | `off` (pengaturan Nginx pada image `serversideup/php`) |
| `SYNC_TRUSTED_PROXIES` | CIDR jaringan pod tempat Traefik berada (bukan CIDR service), mis. `10.42.0.0/16` |
| `SYNC_ALLOWED_IPS` | IP publik sekolah |

Bawaan `TRUSTED_PROXY` (`cloudflare`) membuat Nginx mengganti IP koneksi berdasarkan header dari alamat privat.
Bila `SYNC_ALLOWED_IPS` diisi dan penggantian itu terdeteksi, permintaan ditolak. Akibat `off`: log aplikasi lain
(mis. "Masuk sebagai") mencatat IP Traefik. Semua alamat dalam `SYNC_TRUSTED_PROXIES` dipercaya, jadi batasi
akses ke pod aplikasi dengan NetworkPolicy bila cluster dipakai bersama.

Lalu pilih **salah satu** cara memastikan permintaan memang datang dari Cloudflare:

**A. mTLS Cloudflare (Authenticated Origin Pulls).** IngressRoute e-Rapor memakai `TLSOption` dengan
`clientAuthType: RequireAndVerifyClientCert` dan CA Cloudflare, lalu set `SYNC_CLOUDFLARE_MTLS=true`. Traefik
tidak perlu diubah. **mTLS ini wajib tetap aktif.** Bila dilepas, kembalikan `SYNC_CLOUDFLARE_MTLS=false`.

**B. IP sumber asli di Traefik** (`SYNC_CLOUDFLARE_MTLS=false`). Traefik harus melihat IP Cloudflare, bukan IP
node atau pod: `externalTrafficPolicy: Local` pada service Traefik, dan pod Traefik harus berjalan di setiap node
yang menerima lalu lintas publik (bila tidak, node itu berhenti melayani). Isi
`forwardedHeaders.trustedIPs` entrypoint dengan rentang Cloudflare (https://www.cloudflare.com/ips/).

### Melihat IP yang terbaca

Jalankan dari komputer Synchronizer (ganti domainnya):

```
curl.exe -X POST https://domain-erapor/api/sinkronisasi/synchronizer -H "Accept: application/json" -d "table=cek_ip"
```

Jawabannya memang penolakan (HTTP 403), tetapi memuat `"ip"`. Setiap penolakan juga dicatat di log dengan teks
`Synchronizer ditolak`, berisi `ip_dipakai`, `koneksi_langsung`, `cf_connecting_ip`, `x_forwarded_for`, dan
`x_real_ip`.

- `ip` = IP publik sekolah: sudah benar.
- `ip` = IP privat: isi `SYNC_TRUSTED_PROXIES` sesuai `koneksi_langsung`; bila sudah, periksa cara A atau B di atas.
- `ip` = IP Cloudflare: `CF-Connecting-IP` tidak sampai ke aplikasi.
- IPv6: sekolah keluar lewat IPv6; tambahkan prefiksnya ke `SYNC_ALLOWED_IPS` dan aturan WAF.

### Cloudflare WAF dan firewall

Kedua hal ini **belum diuji**. Aturan WAF (Security > WAF > Custom rules, aksi **Block**), ganti alamat contoh:

```
((lower(url_decode(http.request.uri.path)) contains "sinkronisasi/synchronizer" or lower(url_decode(http.request.uri.path)) contains "sinkronisasi/register") and not ip.src in {203.0.113.0/30})
```

Di firewall jaringan, terima port 80 dan 443 ke server hanya dari rentang IP Cloudflare.

## Contributing

1. Fork it (<https://github.com/eraporsmk/erapor8/fork>)
2. Create your feature branch (`git checkout -b feature/fooBar`)
3. Commit your changes (`git commit -am 'Add some fooBar'`)
4. Push to the branch (`git push origin feature/fooBar`)
5. Create a new Pull Request
