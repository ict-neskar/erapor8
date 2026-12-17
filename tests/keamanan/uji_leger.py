"""Uji unduhan Leger (/downloads/leger-*): wajib login; hanya Admin, Waka, dan wali rombel itu; sekolah dikunci ke akun."""
import json, tempfile, urllib.request
from data_walas import *

siapkan()
DIR=os.path.dirname(os.path.abspath(__file__)); tmp=os.path.join(tempfile.mkdtemp(),'l.xlsx')
def url(r,sek=None,sem=AKTIF): return f"/downloads/leger-nilai-kurmer/{r}/{sek or A['sek']}/{sem}"
def unduh(t,u): return req('GET',u,t,raw=True)
def teks(isi):
    open(tmp,'wb').write(isi)
    return subprocess.run(['php',os.path.join(DIR,'ubah_xlsx.php'),'baca',tmp],capture_output=True,text=True,encoding='utf-8',check=True).stdout
def boleh(label,t,r,nama,**k):
    st,c,ct=unduh(t,url(r,**k)); ok=st==200 and c[:2]==b'PK'
    cek(label,ok and nama.lower() in teks(c).lower(),(st,ct,c[:120]))
def tolak(label,t,u,kode):
    st,c,ct=unduh(t,u); cek(f'{label} {kode}',st==kode and c[:2]!=b'PK',(st,ct,c[:120]))

tolak('tanpa login',None,url(A['rombel']),401)
tolak('token palsu','999|palsu',url(A['rombel']),401)
# Dibuka langsung di browser tanpa login: dialihkan ke halaman masuk, bukan berkas
r=urllib.request.urlopen(urllib.request.Request(B+url(A['rombel']),headers={'Accept':'text/html'}),timeout=60); c=r.read()
cek('browser tanpa login dialihkan ke /login',r.url.endswith('/login') and c[:2]!=b'PK',(r.url,c[:80]))

boleh('wali unduh leger rombelnya',tok['wali'],A['rombel'],'Siswa A')
boleh('admin unduh leger',tok['admin'],A['rombel'],'Siswa A')
boleh('admin unduh leger rombel semester lalu',tok['admin'],RL,'Siswa Lalu',sem=LALU)
boleh('waka unduh leger rombel lain',tok['waka'],R2,'Siswa Lain')
boleh('waka unduh leger matpil',tok['waka'],RM,'Siswa A')
boleh('sekolah & semester di URL diabaikan',tok['wali'],A['rombel'],'Siswa A',sek=Bs['sek'],sem=LALU)

for label,r in [('rombel lain',R2),('rombel matpil orang lain',RM),('rombel semester lalu',RL)]:
    tolak(f'wali unduh {label}',tok['wali'],url(r),403)
for u in ['guru','tu','siswa']: tolak(u,tok[u],url(A['rombel']),403)
tolak('bekas admin/waka/wali',tok['bekas'],url(A['rombel']),403)
tolak('bekas wali, rombel lamanya',tok['bekas'],url(RL,sem=LALU),403)
for u in ['admin','waka','wali']:
    tolak(f'{u} rombel sekolah lain',tok[u],url(Bs['rombel'],sek=Bs['sek']),404)
tolak('adminB rombel sekolah A',tok['adminB'],url(A['rombel']),404)
tolak('rombel bukan uuid',tok['admin'],url('abc'),404)
sql(f"update rombongan_belajar set guru_id='{G['guru']}' where rombongan_belajar_id='{A['rombel']}'")
tolak('guru tanpa role wali walau tercatat wali',tok['guru'],url(A['rombel']),403)
sql(f"update rombongan_belajar set guru_id='{A['guru']}' where rombongan_belajar_id='{A['rombel']}'")
jadikan_pilihan('guru')
boleh('wali matpil unduh leger matpilnya',tok['guru'],RM,'Siswa A')
tolak('wali matpil unduh rombel reguler',tok['guru'],url(A['rombel']),403)
bersih()
total()
