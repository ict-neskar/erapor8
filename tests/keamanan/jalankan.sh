#!/usr/bin/env bash
# Rangkaian uji keamanan e-Rapor pada database PostgreSQL SEMENTARA (dibuat lalu dihapus). Lihat README.md.
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$DIR/../.." && pwd)"
cd "$REPO"
# Windows (Git Bash): program seperti php/python butuh path C:/...
asli(){ if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s' "$1"; fi; }

# Config ter-cache mengabaikan variabel lingkungan: uji bisa mengenai database asli.
[ ! -f bootstrap/cache/config.php ] || { echo "Berhenti: jalankan dulu 'php artisan config:clear'."; exit 1; }
[ ! -f bootstrap/cache/routes-v7.php ] || { echo "Berhenti: jalankan dulu 'php artisan route:clear'."; exit 1; }

PG_BIN="${PG_BIN:-$(dirname "$(command -v pg_ctl || true)")}"
[ -x "$PG_BIN/pg_ctl" ] || [ -x "$PG_BIN/pg_ctl.exe" ] || { echo "Isi PG_BIN dengan folder bin PostgreSQL."; exit 1; }
PYTHON="${PYTHON:-python}"
PG_PORT="${UJI_PG_PORT:-55432}"
APP_PORT="${UJI_APP_PORT:-8765}"
for p in "$PG_PORT" "$APP_PORT" 8766 8767 8768 8769 9911 9912 9913 9914 9915; do
  if (exec 3<>"/dev/tcp/127.0.0.1/$p") 2>/dev/null; then echo "Berhenti: port $p sedang dipakai."; exit 1; fi
done

KERJA="$(asli "$(mktemp -d)")"
PID=()
selesai(){
  for p in "${PID[@]:-}"; do [ -n "$p" ] && kill "$p" 2>/dev/null || true; done
  "$PG_BIN/pg_ctl" -D "$KERJA/pg" stop -m immediate >/dev/null 2>&1 || true
  if [ -n "${SIMPAN_HASIL:-}" ]; then echo "Hasil & log: $KERJA"; else rm -rf "$KERJA" 2>/dev/null || true; fi
}
trap selesai EXIT

mkdir -p "$KERJA"/storage/{app/public,app/private,framework/sessions,framework/views,framework/cache/data,logs}

export APP_NAME="e-Rapor SMK" APP_ENV=local APP_DEBUG=true APP_URL="http://127.0.0.1:$APP_PORT"
export APP_KEY="base64:$(head -c32 /dev/urandom | base64)"
export DB_CONNECTION=pgsql DB_URL= DB_HOST=127.0.0.1 DB_PORT="$PG_PORT" DB_DATABASE=erapor_uji DB_USERNAME=postgres DB_PASSWORD=
export CACHE_STORE=array SESSION_DRIVER=file QUEUE_CONNECTION=sync LOG_CHANNEL=stderr LARATRUST_ENABLE_CACHE=false
export FILESYSTEM_DISK=public LARAVEL_STORAGE_PATH="$KERJA/storage"
# S3 tiruan lokal; isian di bawah hanya pengisi, bukan kredensial.
export AWS_ACCESS_KEY_ID=palsu AWS_SECRET_ACCESS_KEY=palsu AWS_DEFAULT_REGION=us-east-1 AWS_BUCKET=uji
export AWS_ENDPOINT=http://127.0.0.1:9911 AWS_URL=http://127.0.0.1:9911/uji AWS_USE_PATH_STYLE_ENDPOINT=true
export UJI_URL="$APP_URL" UJI_SANDI="uji-$(head -c12 /dev/urandom | od -An -tx1 | tr -d ' \n')"
export UJI_PSQL="$PG_BIN/psql" PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1

echo "Menyiapkan database sementara..."
"$PG_BIN/initdb" -D "$KERJA/pg" -U postgres -A trust -E UTF8 --no-locale >"$KERJA/pg.log" 2>&1
"$PG_BIN/pg_ctl" -D "$KERJA/pg" -o "-p $PG_PORT -h 127.0.0.1" -l "$KERJA/pg.log" -w start >/dev/null 2>&1
"$PG_BIN/createdb" -h 127.0.0.1 -p "$PG_PORT" -U postgres erapor_uji
php artisan migrate --force >"$KERJA/migrate.log" 2>&1 || { tail -20 "$KERJA/migrate.log"; exit 1; }
for s in RoleSeeder SettingSeeder SemesterSeeder; do
  php artisan db:seed --class="$s" --force >>"$KERJA/migrate.log" 2>&1 || { tail -20 "$KERJA/migrate.log"; exit 1; }
done
FX="$KERJA/fx.json"
php "$DIR/data_uji.php" "$FX"
[ -s "$FX" ] || { echo "Berhenti: data uji gagal dibuat."; exit 1; }

D="$(asli "$DIR")"
"$PYTHON" "$D/s3palsu.py" & PID+=($!)
"$PYTHON" "$D/macet.py" & PID+=($!)
"$PYTHON" "$D/s3isi.py" >"$KERJA/s3isi.log" 2>&1 & PID+=($!)
# Bukan "artisan serve": server bawaan PHP perlu variables_order=EGPCS supaya LARAVEL_STORAGE_PATH terbaca.
ROUTER="$(asli "$REPO")/vendor/laravel/framework/src/Illuminate/Foundation/resources/server.php"
(cd public && exec php -d variables_order=EGPCS -S "127.0.0.1:$APP_PORT" "$ROUTER") >"$KERJA/serve.log" 2>&1 & PID+=($!)
for i in $(seq 1 60); do (exec 3<>"/dev/tcp/127.0.0.1/$APP_PORT") 2>/dev/null && break; sleep 0.5; done

GAGAL=0
# Uji mengubah password akun contoh; kembalikan sebelum tiap rangkaian.
HASH="$(php -r 'echo password_hash(getenv("UJI_SANDI"), PASSWORD_BCRYPT);')"
pulih(){ "$UJI_PSQL" -h 127.0.0.1 -p "$PG_PORT" -U postgres -d erapor_uji -q -c "update users set password='$HASH' where email like '%@uji.test'"; }
jalan(){ # nama, berkas, [argumen]
  local n="$1" f="$2"; shift 2; pulih
  local h="$KERJA/h_$n.txt"
  "$PYTHON" "$D/$f" "$FX" "$@" >"$h" 2>&1 || true
  local l g; l=$(grep -c '^LULUS' "$h" || true); g=$(grep -c '^GAGAL' "$h" || true)
  printf '== %-16s lulus=%s gagal=%s\n' "$n" "$l" "$g"
  if ! grep -q '^TOTAL GAGAL: 0' "$h"; then GAGAL=1; grep '^GAGAL' "$h" || tail -15 "$h"; fi
}

PYTHONPATH="$D" "$PYTHON" "$D/cek_server.py" "$FX" || exit 1

AREA="backup foto_cover pd rombel ttd setting prakerin dashboard"
NILAI="status_penilaian kunci_rombel generate_nilai detil_penilaian"
PILIH="${*:-periode akses akun $AREA $NILAI ketidakhadiran kokurikuler catatan_walas walas leger transkrip cetak_semester nilai_saya masuk_siswa tu sinkron cetak}"
for n in $PILIH; do
  case "$n" in
    periode) jalan periode uji_periode.py ;;
    akses)   jalan akses uji_akses.py ;;
    akun)    jalan akun uji_akun.py ;;
    tu)      jalan tu uji_tu.py ;;
    ketidakhadiran) jalan ketidakhadiran uji_ketidakhadiran.py ;;
    kokurikuler) jalan kokurikuler uji_kokurikuler.py ;;
    catatan_walas) jalan catatan_walas uji_catatan_walas.py ;;
    walas)   jalan walas uji_walas.py ;;
    leger)   jalan leger uji_leger.py ;;
    transkrip) jalan transkrip uji_transkrip.py ;;
    masuk_siswa) jalan masuk_siswa uji_masuk_siswa.py ;;
    nilai_saya) jalan nilai_saya uji_nilai_saya.py ;;
    cetak_semester) jalan cetak_semester uji_cetak_semester.py ;;
    sinkron)
      # Saklar & daftar IP dibaca dari lingkungan server, jadi tiap keadaan punya server sendiri.
      server(){ local port="$1"; shift
        (cd public && exec env "$@" php -d variables_order=EGPCS -S "127.0.0.1:$port" "$D/router_ip.php") >>"$KERJA/serve.log" 2>&1 & PID+=($!)
        for i in $(seq 1 60); do (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null && break; sleep 0.5; done; }
      server 8766 SYNC_SENSITIF_AKTIF=true SYNC_ALLOWED_IPS= SYNC_TRUSTED_PROXIES= SYNC_CLOUDFLARE_MTLS=false
      server 8767 SYNC_SENSITIF_AKTIF=true SYNC_ALLOWED_IPS=203.0.113.0/30 SYNC_TRUSTED_PROXIES= SYNC_CLOUDFLARE_MTLS=false
      server 8768 SYNC_SENSITIF_AKTIF=false SYNC_ALLOWED_IPS=203.0.113.0/30 SYNC_TRUSTED_PROXIES=10.42.0.0/16 SYNC_CLOUDFLARE_MTLS=false
      server 8769 SYNC_SENSITIF_AKTIF=false SYNC_ALLOWED_IPS=203.0.113.0/30 SYNC_TRUSTED_PROXIES=10.42.0.0/16 SYNC_CLOUDFLARE_MTLS=true
      export UJI_URL_MTLS=http://127.0.0.1:8769
      export UJI_URL_NYALA=http://127.0.0.1:8766 UJI_URL_IP=http://127.0.0.1:8767 UJI_URL_PROXY=http://127.0.0.1:8768
      export UJI_LOG="$KERJA/serve.log"
      jalan sinkron uji_sinkron.py ;;
    ui)  # opsional: butuh "npm install" di tests/keamanan/ui; hasilnya dibaca manual
      pulih; echo "== tampilan per role (ui)"; node "$D/ui/ui.js" || GAGAL=1 ;;
    cetak)
      echo "== cetak rapor saat S3 bermasalah (harus HTTP 200 dan pdf=ya)"
      s3(){ local n="$1"; shift; printf '%-40s ' "$n"
        local h; h="$(env CACHE_STORE=file LOG_CHANNEL=null "$@" timeout 100 php -d max_execution_time=0 "$D/ukur.php" "$FX" 2>&1 | grep -a -o 'HASIL.*' || true)"
        echo "${h:-tidak selesai / tanpa hasil}"; case "$h" in *"HTTP 200"*"pdf=ya"*) ;; *) GAGAL=1 ;; esac; }
      u(){ echo "AWS_ENDPOINT=http://127.0.0.1:$1 AWS_URL=http://127.0.0.1:$1/uji"; }
      s3 "1 normal (objek tidak ada)" $(u 9911)
      s3 "2 mati (koneksi ditolak)" $(u 9)
      s3 "3 macet (tidak menjawab)" $(u 9912)
      s3 "3b macet, cetak berikutnya <60 dtk" $(u 9912) PERTAHANKAN_PENANDA=1
      s3 "4 belum dikonfigurasi" AWS_DEFAULT_REGION= AWS_BUCKET= AWS_ENDPOINT= AWS_ACCESS_KEY_ID= AWS_SECRET_ACCESS_KEY=
      s3 "5 sehat, foto+logo ada" $(u 9913)
      s3 "6 akses ditolak (403)" $(u 9914)
      s3 "7 isi bukan gambar" $(u 9915) ;;
    *) case " $AREA $NILAI " in
         *" $n "*) f=uji_area.py; case " $NILAI " in *" $n "*) f=uji_nilai.py ;; esac; jalan "$n" "$f" "$n" ;;
         *) echo "Rangkaian tidak dikenal: $n"; GAGAL=1 ;;
       esac ;;
  esac
done
[ "$GAGAL" = 0 ] && echo "SEMUA LULUS" || { echo "ADA YANG GAGAL"; exit 1; }
