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
```

- `SYNC_SENSITIF_AKTIF`: endpoint sensitif, nyalakan (`true`) hanya saat dipakai, lalu kembalikan ke `false`.
  Tidak berlaku untuk `register`.
- `SYNC_ALLOWED_IPS`: IP/CIDR **publik** sekolah yang boleh mengakses, dipisah koma, mis. `203.0.113.0/30`
  (contoh, ganti dengan milik Anda). **Wajib diisi:** bila kosong, `register` selalu ditolak (synchronizer
  tidak dibatasi).
- `SYNC_TRUSTED_PROXIES`: IP/CIDR reverse proxy di depan aplikasi. `X-Forwarded-For`/`X-Real-IP` hanya dibaca
  dari alamat ini. `CF-Connecting-IP` hanya dipakai bila hop sebelumnya termasuk rentang Cloudflare
  (`config/cloudflare.php`, cara memperbaruinya tertulis di berkas itu).

Setelah mengubah pengaturan, jalankan `php artisan config:clear` (atau `config:cache`).

### Kubernetes dengan Traefik (Cloudflare -> Traefik -> pod)

Langkah di bawah **belum diuji pada cluster**. Yang sudah diuji otomatis hanya cara aplikasi membaca header,
dengan alamat koneksi tiruan.

1. **Service Traefik** memakai `externalTrafficPolicy: Local`, agar Traefik melihat IP Cloudflare, bukan IP node.
2. **Traefik** mempercayai header hanya dari rentang Cloudflare (https://www.cloudflare.com/ips/). Contoh nilai
   Helm (nama kunci bisa berbeda antar versi chart):

   ```yaml
   service:
     spec:
       externalTrafficPolicy: Local
   ports:
     websecure:
       forwardedHeaders:
         trustedIPs: [173.245.48.0/20, 103.21.244.0/22]  # isi SEMUA rentang IPv4 dan IPv6
   ```

3. **Pod aplikasi** (image `serversideup/php`): set `TRUSTED_PROXY=off`. Bawaannya (`cloudflare`) membuat Nginx
   mengganti IP koneksi berdasarkan header dari alamat privat, termasuk dari Traefik. Bila `SYNC_ALLOWED_IPS`
   diisi dan penggantian itu terdeteksi, permintaan ditolak. Akibat `off`: log aplikasi lain (mis. "Masuk
   sebagai") mencatat IP Traefik.
4. **`SYNC_TRUSTED_PROXIES`**: alamat pod Traefik seperti dilihat aplikasi. Lihat
   `kubectl get pods -n <namespace-traefik> -o wide`, lalu isi CIDR jaringan pod (bukan CIDR service), mis.
   `10.42.0.0/16`. Bila Traefik memakai `hostNetwork`, isi IP node. Semua alamat dalam CIDR ini dipercaya,
   jadi batasi akses ke pod aplikasi dengan NetworkPolicy agar hanya Traefik yang bisa menjangkaunya.
5. **Periksa** dengan perintah di bawah.

### Melihat IP yang terbaca

Jalankan dari komputer Synchronizer (ganti domainnya):

```
curl.exe -X POST https://domain-erapor/api/sinkronisasi/synchronizer -H "Accept: application/json" -d "table=cek_ip"
```

Jawabannya memang penolakan (HTTP 403), tetapi memuat `"ip"`. Setiap penolakan juga dicatat di log dengan teks
`Synchronizer ditolak`, berisi `ip_dipakai`, `koneksi_langsung`, `cf_connecting_ip`, `x_forwarded_for`, dan
`x_real_ip`.

- `ip` = IP publik sekolah: sudah benar.
- `ip` = IP privat: isi `SYNC_TRUSTED_PROXIES` sesuai `koneksi_langsung`; bila sudah, periksa langkah 1.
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
