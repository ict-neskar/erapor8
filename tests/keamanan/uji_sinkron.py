"""Synchronizer & register: pengaturan akses (saklar, sekolah_id, daftar IP) dan fitur patch.

Server tambahan (lihat jalankan.sh): UJI_URL = bawaan (saklar mati, IP bebas), UJI_URL_NYALA = saklar menyala,
UJI_URL_IP_TOLAK / UJI_URL_IP_IZIN = daftar IP tanpa / dengan alamat penguji.
"""
import base64, json, os, subprocess, urllib.parse, urllib.request, urllib.error, uuid, zlib
from umum import *

PSQL = os.environ['UJI_PSQL']
def sql(q):
    r = subprocess.run([PSQL, '-h', '127.0.0.1', '-p', os.environ['DB_PORT'], '-U', 'postgres', '-d', 'erapor_uji', '-tAc', q],
                       capture_output=True, text=True, encoding='utf-8')
    if r.returncode: raise RuntimeError(r.stderr)
    return r.stdout.strip()

def kemas(items):
    """Format kiriman Synchronizer: serialize() PHP atas teks JSON, dikompres, lalu base64 (lihat prepare_receive)."""
    teks = json.dumps(items).encode()
    return urllib.parse.quote(base64.b64encode(zlib.compress(b's:%d:"%s";' % (len(teks), teks))), safe='')

def kirim(table, items=None, url='UJI_URL', key=None, sekolah=..., extra=None, header=None):
    body = {'table': table, 'semester_id': '20221'}
    if sekolah is ...: body['sekolah_id'] = A['sek']
    elif sekolah is not None: body['sekolah_id'] = sekolah
    body['json'] = kemas([] if items is None else items)
    body.update(extra or {})
    h = {'Accept': 'application/json', 'Content-Type': 'application/json', 'X-Api-Key': A['sek'] if key is None else key}
    h.update(header or {})
    r = urllib.request.Request(os.environ[url] + '/api/sinkronisasi/synchronizer', data=json.dumps(body).encode(), headers=h, method='POST')
    try:
        with urllib.request.urlopen(r, timeout=120) as s: st, c = s.status, s.read()
    except urllib.error.HTTPError as e: st, c = e.code, e.read()
    try: return st, json.loads(c)
    except Exception: return st, c[:300]

def pemilik(**isi):
    return [dict({'sekolah_id': A['sek'], 'npsn': '1000000A', 'semester_id': '20221'}, **isi)]

SENSITIF = ['cek_admin', 'update_admin', 'list_matev_pending', 'export_nilai_rombel', 'mark_matev_terkirim',
            'reconcile_pd_aktif', 'reconcile_anggota_ekskul']
def anggota_a():
    return sql(f"select count(*) from anggota_rombel where sekolah_id='{A['sek']}' and deleted_at is null")
def admin():
    return sql("select email||'|'||password from users where email in ('admin@uji.test','rebut@uji.test') and sekolah_id='%s'" % A['sek'])

# ---- saklar mati (bawaan)
sebelum = (anggota_a(), admin())
serang = pemilik(email='rebut@uji.test', password='rahasia-baru', rombongan_belajar_id=A['rombel'], id_evaluasi_list=[str(uuid.uuid4())])
for t in SENSITIF:
    isi = {'active_ids': [str(uuid.uuid4())], 'allow_empty': True, 'semester_id': '20221'}
    st, d = kirim(t, [isi] if t.startswith('reconcile') else serang)
    cek(f'saklar mati: {t} ditolak', st == 403, (st, d))
for t in ['reconcile-pd-aktif', 'Reconcile_PD_Aktif', 'RECONCILE-ANGGOTA-EKSKUL', 'Update_Admin']:
    st, d = kirim(t, [{'active_ids': [str(uuid.uuid4())], 'allow_empty': True}])
    cek(f'saklar mati: {t} ditolak', st == 403, (st, d))
cek('saklar mati: anggota rombel & akun admin tidak berubah', (anggota_a(), admin()) == sebelum, (sebelum, anggota_a()))
st, d = kirim('cek_patch', sekolah=None)
cek('cek_patch tetap bisa', st == 200 and d.get('patch_version') == '2026-12-14', (st, d))

# ---- kunci sekolah
B_ = fx['B']
ptk = lambda g: [{'ptk_id': g}]
for nama, sek in [('sekolah lain', B_['sek']), ('tanpa sekolah_id', None), ('sekolah_id berupa daftar', [A['sek']])]:
    st, d = kirim('anggota_matpil', [{'peserta_didik_id': B_['pd'], 'rombongan_belajar_id': B_['rombel']}], sekolah=sek)
    cek(f'kunci sekolah: {nama} ditolak', st == 403, (st, d))
st, d = kirim('cek_admin', pemilik(), url='UJI_URL_NYALA', sekolah=B_['sek'])
cek('kunci sekolah: endpoint admin dengan sekolah_id atas berbeda ditolak', st == 403, (st, d))
st, d = kirim('cek_admin', [{'sekolah_id': B_['sek'], 'npsn': '1000000B'}], url='UJI_URL_NYALA', sekolah=None)
cek('kunci sekolah: isi kiriman sekolah lain ditolak', st == 403, (st, d))
st, d = kirim('anggota_matpil', [], key=str(uuid.uuid4()))
cek('X-Api-Key tak dikenal ditolak', st in (401, 403), (st, d))

# ---- daftar IP (203.0.113.0/30) & Cloudflare. X-Uji-Remote-Addr = alamat koneksi langsung tiruan (router_ip.php)
CF, CF6, SEKOLAH, LUAR = '173.245.48.5', '2606:4700::1', '203.0.113.1', '198.51.100.7'
def ip(nama, harap, asal=None, cf=None, xff=None, url='UJI_URL_IP', real=None):
    h = {}
    if real: h['X-Real-IP'] = real
    if asal: h['X-Uji-Remote-Addr'] = asal
    if cf: h['CF-Connecting-IP'] = cf
    if xff: h['X-Forwarded-For'] = xff
    st, d = kirim('cek_patch', url=url, header=h)
    cek('IP: ' + nama, st == harap, (st, d))
    return d
ip('lewat Cloudflare dari WAN sekolah diterima', 200, CF, SEKOLAH)
ip('lewat Cloudflare IPv6 dari WAN sekolah diterima', 200, CF6, SEKOLAH)
ip('langsung dari WAN sekolah (tanpa Cloudflare) diterima', 200, '203.0.113.2')
d = ip('lewat Cloudflare dari luar sekolah ditolak', 403, CF, LUAR)
cek('IP: jawaban penolakan menyebut IP yang terbaca', isinstance(d, dict) and d.get('ip') == LUAR, d)
ip('header CF palsu dari IP non-Cloudflare ditolak', 403, LUAR, SEKOLAH)
ip('header CF palsu dari localhost ditolak', 403, None, SEKOLAH)
ip('header CF palsu dari tepi luar rentang Cloudflare ditolak', 403, '172.63.255.255', SEKOLAH)
ip('X-Forwarded-For palsu ditolak', 403, LUAR, None, SEKOLAH)
ip('Cloudflare tanpa CF-Connecting-IP ditolak', 403, CF)
ip('CF-Connecting-IP berisi daftar ditolak', 403, CF, SEKOLAH + ', ' + LUAR)
ip('alamat di luar /30 ditolak', 403, CF, '203.0.113.4')
# Rantai Cloudflare -> Traefik (10.42.3.7, dalam SYNC_TRUSTED_PROXIES=10.42.0.0/16) -> aplikasi
T, P = '10.42.3.7', 'UJI_URL_PROXY'
ip('tanpa SYNC_TRUSTED_PROXIES, X-Forwarded-For dari proxy diabaikan', 403, T, SEKOLAH, CF)
ip('Traefik menimpa X-Forwarded-For: tepi Cloudflare + WAN sekolah diterima', 200, T, SEKOLAH, CF, P)
ip('Traefik meneruskan rantai Cloudflare: diterima', 200, T, SEKOLAH, SEKOLAH + ', ' + CF, P)
d = ip('lewat Traefik dari luar sekolah ditolak', 403, T, LUAR, LUAR + ', ' + CF, P)
cek('IP: yang terbaca lewat Traefik adalah IP klien asli', isinstance(d, dict) and d.get('ip') == LUAR, d)
ip('langsung ke Traefik dengan header CF palsu ditolak', 403, T, SEKOLAH, LUAR, P)
ip('rantai X-Forwarded-For disisipi Cloudflare palsu ditolak', 403, T, SEKOLAH, CF + ', ' + LUAR, P)
ip('bukan proxy tepercaya: X-Forwarded-For diabaikan', 403, LUAR, SEKOLAH, CF, P)
ip('di luar CIDR proxy: X-Forwarded-For diabaikan', 403, '10.43.0.1', SEKOLAH, CF, P)
ip('X-Real-IP dari proxy tepercaya dipakai bila tanpa X-Forwarded-For', 200, T, SEKOLAH, None, P, CF)
ip('X-Real-IP tidak mengalahkan X-Forwarded-For', 403, T, SEKOLAH, LUAR, P, CF)
ip('X-Real-IP dari bukan proxy tepercaya diabaikan', 403, LUAR, SEKOLAH, None, P, CF)
ip('IP koneksi sudah ditulis ulang web server dari header CF: ditolak', 403, SEKOLAH, SEKOLAH)
ip('ditulis ulang web server, lewat jalur proxy: ditolak', 403, SEKOLAH, SEKOLAH, None, P)
# SYNC_CLOUDFLARE_MTLS: ingress menjamin Cloudflare, sedangkan alamat hop terlihat sebagai IP pod (NAT)
M, NAT = 'UJI_URL_MTLS', '10.42.1.26'
ip('mtls=false: CF-Connecting-IP dari proxy tanpa hop Cloudflare tidak dipercaya', 403, T, SEKOLAH, NAT, P)
ip('mtls=true: CF-Connecting-IP dari proxy tepercaya dipercaya', 200, T, SEKOLAH, NAT, M)
ip('mtls=true: tanpa X-Forwarded-For juga dipercaya', 200, T, SEKOLAH, None, M)
d = ip('mtls=true: lewat proxy dari luar sekolah ditolak', 403, T, LUAR, NAT, M)
cek('IP: mtls=true yang terbaca adalah CF-Connecting-IP', isinstance(d, dict) and d.get('ip') == LUAR, d)
ip('mtls=true: tanpa CF-Connecting-IP ditolak', 403, T, None, SEKOLAH + ', ' + NAT, M)
ip('mtls=true: CF-Connecting-IP berisi daftar ditolak', 403, T, SEKOLAH + ', ' + LUAR, NAT, M)
ip('mtls=true: header palsu dari IP publik di luar proxy ditolak', 403, LUAR, SEKOLAH, NAT, M)
ip('mtls=true: header palsu dari IP privat di luar CIDR proxy ditolak', 403, '10.43.0.1', SEKOLAH, NAT, M)
ip('mtls=true: header palsu dari localhost ditolak', 403, None, SEKOLAH, NAT, M)
ip('mtls=true: IP koneksi ditulis ulang web server tetap ditolak', 403, SEKOLAH, SEKOLAH, None, M)

for t in ['anggota_matpil', 'cek_admin']:
    st, d = kirim(t, pemilik(), url='UJI_URL_IP', header={'X-Uji-Remote-Addr': CF, 'CF-Connecting-IP': LUAR})
    cek(f'IP di luar daftar: {t} ditolak', st == 403, (st, d))
with open(os.environ['UJI_LOG'], encoding='utf-8', errors='replace') as f: log = f.read()
cek('IP: penolakan tercatat di log beserta IP yang terbaca',
    'Synchronizer ditolak' in log and '"ip_dipakai":"%s"' % LUAR in log and '"koneksi_langsung":"%s"' % CF in log, log[-400:])

# perintah di README: tanpa kunci pun jawaban menyebut IP yang terbaca
r = urllib.request.Request(os.environ['UJI_URL'] + '/api/sinkronisasi/synchronizer', data=b'table=cek_ip',
                           headers={'Accept': 'application/json'}, method='POST')
try: urllib.request.urlopen(r, timeout=60); st, d = 200, None
except urllib.error.HTTPError as e: st, d = e.code, json.loads(e.read())
cek('IP: perintah cek IP menjawab alamat penguji', st == 403 and d.get('ip') == '127.0.0.1', (st, d))

# ---- format kiriman
r = subprocess.run(['php', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uji_kiriman.php')],
                   capture_output=True, text=True, encoding='utf-8')
print(r.stdout, end='')
for baris in r.stdout.splitlines():
    if baris.startswith('GAGAL'): cek(baris[6:], False)
cek('kiriman: uji selesai dijalankan', r.returncode == 0 and r.stdout.count('kiriman:') == 5, (r.returncode, r.stdout, r.stderr))
bukan_teks = urllib.parse.quote(base64.b64encode(zlib.compress(b'O:8:"stdClass":0:{}')), safe='')
st, d = kirim('anggota_matpil', extra={'json': bukan_teks})
cek('kiriman: bukan teks ditolak 422', st == 422, (st, d))

# ---- fitur patch: siswa masuk, keluar, masuk lagi
pd_id, ar_id = str(uuid.uuid4()), str(uuid.uuid4())
siswa = {'peserta_didik_id': pd_id, 'nama': 'Siswa Sinkron', 'nisn': '9990000001', 'nik': '1' * 20, 'jenis_kelamin': 'L',
         'tempat_lahir': 'X', 'tanggal_lahir': '2007-01-01', 'agama_id': 1, 'alamat_jalan': 'Jalan', 'rt': '1', 'rw': '1',
         'desa_kelurahan': 'D', 'kode_pos': '123456789', 'nomor_telepon_rumah': '', 'nomor_telepon_seluler': '0' * 30,
         'kode_wilayah': '000000', 'email': 'sinkron@contoh.test', 'nama_ayah': 'A', 'nama_ibu_kandung': 'I',
         'pekerjaan_id_ayah': 9999, 'pekerjaan_id_ibu': 1, 'pekerjaan_id_wali': None, 'nama_wali': 'W',
         'anggota_rombel': {'anggota_rombel_id': ar_id, 'rombongan_belajar_id': A['rombel'], 'peserta_didik_id': pd_id,
                            'semester_id': '20221'}}
def keadaan():
    return sql(f"select (select count(*) from peserta_didik where peserta_didik_id='{pd_id}' and deleted_at is null),"
               f"(select count(*) from anggota_rombel where peserta_didik_id='{pd_id}' and deleted_at is null),"
               f"(select count(*) from pd_keluar where peserta_didik_id='{pd_id}')")
for t, harap in [('pd_aktif', '1|1|0'), ('pd_keluar', '0|0|1'), ('pd_aktif', '1|1|0')]:
    st, d = kirim(t, [siswa])
    cek(f'{t}: siswa/anggota/keluar = {harap} (kolom panjang dipotong)', st == 200 and not d.get('errors') and keadaan() == harap,
        (st, d, keadaan()))
st, d = kirim('pembelajaran', [{'pembelajaran_id': str(uuid.uuid4()), 'rombongan_belajar_id': str(uuid.uuid4()),
                                'mata_pelajaran_id': 1, 'nama_mata_pelajaran': 'X'}])
cek('galat per item dilaporkan, bukan 500', st == 200 and len(d.get('errors', [])) == 1, (st, d))

# ---- saklar menyala
for t in ['cek_admin', 'list_matev_pending', 'export_nilai_rombel']:
    st, d = kirim(t, pemilik(rombongan_belajar_id=A['rombel']), url='UJI_URL_NYALA', sekolah=None)
    cek(f'saklar menyala: {t} jalan', st == 200 and d.get('success') is True, (st, d))
st, d = kirim('mark_matev_terkirim', pemilik(rombongan_belajar_id=A['rombel'], id_evaluasi_list=[str(uuid.uuid4())]),
              url='UJI_URL_NYALA')
cek('saklar menyala: mark_matev_terkirim jalan', st == 200 and d.get('success') is True, (st, d))
aktif = sql(f"select peserta_didik_id from anggota_rombel where sekolah_id='{A['sek']}' and deleted_at is null").split()
st, d = kirim('reconcile_pd_aktif', [{'active_ids': [x for x in aktif if x != pd_id], 'semester_id': '20221'}], url='UJI_URL_NYALA')
cek('saklar menyala: reconcile_pd_aktif mengeluarkan yang tak terdaftar saja',
    st == 200 and keadaan().split('|')[1] == '0' and int(anggota_a()) == len(aktif) - 1, (st, d, keadaan()))
st, d = kirim('reconcile_anggota_ekskul', [{'active_ids': [], 'semester_id': '20221'}], url='UJI_URL_NYALA')
cek('saklar menyala: reconcile_anggota_ekskul jalan', st == 200 and not d.get('errors'), (st, d))
# update_admin: hash $2b$ dari Dapodik tidak boleh di-hash dua kali
hash_ = subprocess.run(['php', '-r', 'echo password_hash(getenv("UJI_SANDI"), PASSWORD_BCRYPT);'], capture_output=True, text=True).stdout
st, d = kirim('update_admin', pemilik(email='admin@uji.test', password='$2b$' + hash_[4:]), url='UJI_URL_NYALA', sekolah=None)
cek('saklar menyala: update_admin jalan', st == 200 and d.get('success') is True, (st, d))
st, d = req('POST', '/api/auth/login', body={'email': 'admin@uji.test', 'password': PW, 'semester_id': '20221'})
cek('admin bisa login dengan password dari Dapodik', st == 200 and 'accessToken' in d, (st, d))

# ---- pilihan semester saat login: semester yang punya rombel ikut tampil walau tahun ajarannya nonaktif
sql("insert into rombongan_belajar(rombongan_belajar_id,sekolah_id,semester_id,kurikulum_id,nama,tingkat,jenis_rombel,guru_id,"
    f"rombel_id_dapodik,last_sync) values (gen_random_uuid(),'{B_['sek']}','20211',900,'Lama',12,1,'{B_['guru']}',gen_random_uuid(),now())")
sql("update ref.tahun_ajaran set periode_aktif=0 where tahun_ajaran_id=2021")
st, d = req('GET', '/api/auth/semester')
daftar = [s['semester_id'] for s in d.get('semester', [])] if st == 200 else []
cek('login: semester lama yang punya rombel tetap bisa dipilih', '20211' in daftar, (st, daftar))
# ---- /api/sinkronisasi/register
def daftar(url='UJI_URL', sek=None, npsn='1000000A', header=None, email='baru@uji.test'):
    isi = {'sekolah_id': sek or A['sek'], 'npsn': npsn, 'nss': '1', 'nama': 'Nama Baru', 'alamat_jalan': 'Jalan',
           'desa_kelurahan': 'D', 'kode_wilayah': '000000', 'wilayah': None, 'kode_pos': '1', 'lintang': '0', 'bujur': '0',
           'nomor_telepon': '1', 'nomor_fax': '1', 'email': 's@contoh.test', 'website': '-', 'status_sekolah': 1,
           'bentuk_pendidikan_id': 15, 'pengguna': {'username': email, 'password': hash_}}
    h = {'Accept': 'application/json', 'Content-Type': 'application/json'}
    h.update(header or {})
    r = urllib.request.Request(os.environ[url] + '/api/sinkronisasi/register', data=json.dumps({'sekolah': isi}).encode(),
                               headers=h, method='POST')
    try:
        with urllib.request.urlopen(r, timeout=60) as x: st, c = x.status, x.read()
    except urllib.error.HTTPError as e: st, c = e.code, e.read()
    try: return st, json.loads(c)
    except Exception: return st, c[:300]
def jejak():
    return sql("select (select count(*) from users),(select count(*) from sekolah),(select string_agg(nama, ',' order by nama) from sekolah)")
# Hanya daftar IP yang berlaku: tanpa saklar, dan logika/respons register tidak diubah.
lama = jejak()
ASING = {'X-Uji-Remote-Addr': CF, 'CF-Connecting-IP': LUAR}
for nama, isi in [('SYNC_ALLOWED_IPS kosong', {}), ('SYNC_ALLOWED_IPS kosong, saklar menyala', {'url': 'UJI_URL_NYALA'}),
                  ('IP di luar daftar', {'url': 'UJI_URL_IP', 'header': ASING}),
                  ('header CF palsu', {'url': 'UJI_URL_IP', 'header': {'X-Uji-Remote-Addr': LUAR, 'CF-Connecting-IP': SEKOLAH}})]:
    st, d = daftar(sek=str(uuid.uuid4()), npsn='99999990', **isi)
    cek(f'register: {nama} ditolak', st == 403, (st, d))
cek('register: yang ditolak tidak mengubah data', jejak() == lama, (lama, jejak()))
berhasil = lambda st, d: st == 200 and set(d) == {'icon', 'color', 'title', 'text'} and d['title'] == 'Berhasil!'
jalur = {'X-Uji-Remote-Addr': T, 'X-Forwarded-For': CF, 'CF-Connecting-IP': SEKOLAH}
st, d = daftar(url='UJI_URL_PROXY', sek=str(uuid.uuid4()), npsn='99999991', header=jalur, email='baru@uji.test')
cek('register: IP sekolah diterima walau saklar mati dan Administrator sudah ada', berhasil(st, d), (st, d))
st, d = req('POST', '/api/auth/login', body={'email': 'baru@uji.test', 'password': PW, 'semester_id': '20221'})
cek('register: akun hasil pendaftaran bisa login', st == 200 and 'accessToken' in d, (st, d))
mtls = {'X-Uji-Remote-Addr': T, 'X-Forwarded-For': '10.42.1.26', 'CF-Connecting-IP': SEKOLAH}
st, d = daftar(url='UJI_URL_MTLS', sek=str(uuid.uuid4()), npsn='99999993', header=mtls, email='ketiga@uji.test')
cek('register: mtls=true lewat proxy dari IP sekolah diterima', berhasil(st, d), (st, d))
st, d = daftar(url='UJI_URL_MTLS', sek=str(uuid.uuid4()), npsn='99999994', email='keempat@uji.test',
               header=dict(mtls, **{'X-Uji-Remote-Addr': LUAR}))
cek('register: mtls=true header palsu dari luar proxy ditolak', st == 403, (st, d))
st, d = daftar(url='UJI_URL_IP', sek=str(uuid.uuid4()), npsn='99999992', email='kedua@uji.test',
               header={'X-Uji-Remote-Addr': SEKOLAH})
cek('register: langsung dari IP sekolah diterima', berhasil(st, d), (st, d))
total()
