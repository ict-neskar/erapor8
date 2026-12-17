"""Uji ketidakhadiran wali kelas: template Excel, pratinjau, impor, dan simpan biasa."""
import sys, subprocess, os, json, tempfile
from umum import *

U=fx['user']; AKTIF='20221'; LALU='20212'
DIR=os.path.dirname(os.path.abspath(__file__))
def sql(q): return subprocess.run([os.environ['UJI_PSQL'],'-h','127.0.0.1','-p',os.environ['DB_PORT'],'-U','postgres','-d',os.environ['DB_DATABASE'],'-Atq','-c','set session_replication_role=replica','-c',q],capture_output=True,text=True,check=True).stdout.strip()
def login(u,sem): return req('POST','/api/auth/login',body={'email':f'{u}@uji.test','password':PW,'semester_id':sem})[1]['accessToken']
tok['bekas']=login('bekas',LALU)
tok['adminB']=login('adminB',AKTIF)
tmp=tempfile.mkdtemp()
def php(*a,masuk=None): return subprocess.run(['php',os.path.join(DIR,'ubah_xlsx.php'),*a],input=masuk,capture_output=True,text=True,encoding='utf-8',check=True).stdout
def baca(isi):
    p=os.path.join(tmp,'baca.xlsx'); open(p,'wb').write(isi); return json.loads(php('baca',p))
def ubah(isi,sel={},judul=None):
    a=os.path.join(tmp,'asal.xlsx'); b=os.path.join(tmp,'hasil.xlsx'); open(a,'wb').write(isi)
    d={'sel':sel}
    if judul: d['judul']=judul
    php('ubah',a,b,masuk=json.dumps(d)); return open(b,'rb').read()

# Rombel wali A: siswa contoh + satu siswa lagi (NISN berawalan nol). Rombel lain di sekolah yang sama: satu siswa.
PD1=A['pd']; PD2='aaaaaaaa-0000-0000-0000-000000000002'; PD3='aaaaaaaa-0000-0000-0000-000000000003'
AR2='bbbbbbbb-0000-0000-0000-000000000002'; AR3='bbbbbbbb-0000-0000-0000-000000000003'
R3='cccccccc-0000-0000-0000-000000000003'
def ar(pd,rombel): return sql(f"select anggota_rombel_id from anggota_rombel where peserta_didik_id='{pd}' and rombongan_belajar_id='{rombel}'")
AR1=ar(PD1,A['rombel']); ARB=ar(Bs['pd'],Bs['rombel'])
def bersih():
    sql(f"delete from absensi; delete from anggota_rombel where anggota_rombel_id in ('{AR2}','{AR3}'); delete from peserta_didik where peserta_didik_id in ('{PD2}','{PD3}'); delete from rombongan_belajar where rombongan_belajar_id='{R3}'")
bersih()
sql(f"insert into rombongan_belajar(rombongan_belajar_id,sekolah_id,semester_id,kurikulum_id,nama,guru_id,tingkat,jenis_rombel,rombel_id_dapodik,last_sync) values ('{R3}','{A['sek']}','{AKTIF}',900,'XI lain',gen_random_uuid(),11,1,'{R3}',now())")
for pd,a,r,nama,nisn in [(PD2,AR2,A['rombel'],'Zaki Uji','0012345678'),(PD3,AR3,R3,'Rombel Lain','0099999999')]:
    sql(f"insert into peserta_didik(peserta_didik_id,sekolah_id,nama,no_induk,nisn,jenis_kelamin,tempat_lahir,tanggal_lahir,agama_id,status,anak_ke,kode_wilayah,last_sync) values ('{pd}','{A['sek']}','{nama}','x','{nisn}','L','X','2006-01-01',1,'Anak Kandung',1,'000000',now())")
    sql(f"insert into anggota_rombel(anggota_rombel_id,sekolah_id,semester_id,rombongan_belajar_id,peserta_didik_id,anggota_rombel_id_dapodik,last_sync) values ('{a}','{A['sek']}','{AKTIF}','{r}','{pd}','{a}',now())")
def data(a): return sql(f"select sakit||','||izin||','||alpa from absensi where anggota_rombel_id='{a}'")
def semua(): return sql("select coalesce(string_agg(anggota_rombel_id||':'||coalesce(sakit,-1)||coalesce(izin,-1)||coalesce(alpa,-1),';' order by anggota_rombel_id),'') from absensi")
def awal(): sql(f"delete from absensi; insert into absensi(absensi_id,sekolah_id,anggota_rombel_id,sakit,izin,alpa,last_sync) values (gen_random_uuid(),'{A['sek']}','{AR1}',5,6,7,now())")

def unduh(t,sem=AKTIF): return req('GET',f'/api/walas/ketidakhadiran/template?semester_id={sem}',t,raw=True)
def kirim(t,isi,aksi='impor',nol=0,sem=AKTIF,nama='k.xlsx'): return req('POST',f'/api/walas/ketidakhadiran/{aksi}',t,{'semester_id':sem,'kosong_nol':nol},files={'berkas':(nama,isi)})

# --- Template
awal()
st,isi,ct=unduh(tok['wali']); cek('wali unduh template 200 xlsx',st==200 and isi[:2]==b'PK',(st,isi[:200]))
x=baca(isi); s=x['sel']
cek('header persis',[s[k+'1'][0] for k in 'ABCDEF']==['PD_ID','NAMA PESERTA DIDIK','NISN','Total Sakit','Total Izin','Total Alpa'],s)
cek('hanya siswa rombel wali',sorted(s[k][0] for k in s if k[0]=='A' and k!='A1')==sorted([PD1,PD2]),s)
baris={s[f'A{r}'][0]:r for r in (2,3)}; r1,r2=baris[PD1],baris[PD2]
cek('PD_ID & NISN teks, nol di depan utuh',s[f'A{r2}'][1:3]==['s','@'] and s[f'C{r2}'][:3]==['0012345678','s','@'],(s[f'A{r2}'],s[f'C{r2}']))
cek('nilai tersimpan terisi, yang belum ada kosong',[s[f'{k}{r1}'][0] for k in 'DEF']==[5,6,7] and all(s.get(f'{k}{r2}',[None])[0] in (None,'') for k in 'DEF'),s)
cek('sheet diproteksi, hanya kolom Total terbuka',x['proteksi'] and all(s[f'{k}{r1}'][3]=='unprotected' for k in 'DEF') and all(s[f'{k}{r1}'][3]!='unprotected' for k in 'ABC'),s)
sql(f"update ref.kurikulum set nama_kurikulum='Kurikulum 2013 Uji' where kurikulum_id=900")
st,k13,_=unduh(tok['wali']); cek('rombel K13 juga bisa unduh',st==200 and k13[:2]==b'PK',st)
sql(f"update ref.kurikulum set nama_kurikulum='Kurikulum Merdeka Uji' where kurikulum_id=900")

# --- Impor berhasil
isian=ubah(isi,{f'D{r1}':1,f'E{r1}':None,f'F{r1}':'0',f'D{r2}':2,f'E{r2}':'3',f'F{r2}':None})
sebelum=semua()
st,d=kirim(tok['wali'],isian,'pratinjau'); cek('pratinjau 200, tidak menyimpan',st==200 and d['jumlah_berubah']==2 and not d['dilewati'] and semua()==sebelum,(st,d,semua()))
st,d=kirim(tok['wali'],isian); cek('impor 200',st==200 and d['color']=='success',(st,d))
cek('sel kosong tidak menimpa',data(AR1)=='1,6,0',data(AR1))
cek('data baru: kolom kosong = 0',data(AR2)=='2,3,0',data(AR2))
cek('sekolah_id tersimpan',sql(f"select sekolah_id from absensi where anggota_rombel_id='{AR2}'")==A['sek'])
awal(); st,d=kirim(tok['wali'],ubah(isi,{f'E{r1}':None}),nol=1)
cek('centang kosong=0 menimpa sel kosong',st==200 and data(AR1)=='5,0,7' and data(AR2)=='0,0,0',(st,d,data(AR1),data(AR2)))
awal(); st,d=kirim(tok['wali'],isi); cek('template tanpa perubahan: tidak ada data baru',st==200 and data(AR1)=='5,6,7' and data(AR2)=='',(st,d,data(AR2)))
awal(); st,d=kirim(tok['wali'],ubah(isi,{f'C{r2}':'12345678',f'D{r2}':4})); cek('NISN tanpa nol di depan tetap cocok',st==200 and data(AR2)=='4,0,0',(st,d,data(AR2)))

# --- Nilai tidak valid: barisnya dilewati, baris lain tersimpan
for label,v in [('negatif',-1),('pecahan',2.5),('teks','dua'),('33E0','33E0'),('lebih dari 366',367),('rumus','=1+1')]:
    awal(); st,d=kirim(tok['wali'],ubah(isi,{f'D{r1}':v,f'D{r2}':1}))
    cek(f'nilai {label}: baris dilewati, lainnya tersimpan',st==200 and len(d['dilewati'])==1 and d['dilewati'][0]['baris']==r1 and data(AR1)=='5,6,7' and data(AR2)=='1,0,0',(st,d,data(AR1),data(AR2)))
awal(); st,d=kirim(tok['wali'],ubah(isi,{f'C{r1}':'9999999999',f'D{r1}':1})); cek('NISN tidak cocok: baris dilewati',st==200 and len(d['dilewati'])==1 and data(AR1)=='5,6,7',(st,d))

# --- Berkas ditolak: tidak ada yang tersimpan
def tolak(nama,isi_berkas,aksi_nama='k.xlsx'):
    for aksi in ('pratinjau','impor'):
        awal(); sebelum=semua(); st,d=kirim(tok['wali'],isi_berkas,aksi,nama=aksi_nama)
        cek(f'{nama}: {aksi} ditolak 422',st==422 and semua()==sebelum and isinstance(d,dict) and d.get('text',d.get('message')),(st,d,semua()))
tolak('bukan xlsx',b'PD_ID,NAMA\n1,2\n','k.csv')
tolak('zip rusak',b'PK\x03\x04rusak')
tolak('header diubah',ubah(isi,{'D1':'Sakit'}))
tolak('kolom tambahan di header',ubah(isi,{'G1':'Catatan'}))
tolak('template semester lain',ubah(isi,judul=f'Ketidakhadiran {LALU}'))
tolak('siswa rombel lain',ubah(isi,{f'D{r1}':1,f'A{r2}':PD3,f'C{r2}':'0099999999',f'D{r2}':1}))
tolak('siswa sekolah lain',ubah(isi,{f'D{r1}':1,f'A{r2}':Bs['pd']}))
tolak('PD_ID kosong',ubah(isi,{f'A{r2}':None,f'D{r2}':1}))

# --- Role lain ditolak
gg=sql("select guru_id from users where email='guru@uji.test'")
def semua_endpoint(label,t,sem=AKTIF):
    awal(); sebelum=semua()
    st,_,_=unduh(t,sem); cek(f'{label} unduh template 403',st==403,st)
    for aksi in ('pratinjau','impor'):
        st,d=kirim(t,ubah(isi,{f'D{r1}':1}),aksi,sem=sem); cek(f'{label} {aksi} 403, tidak berubah',st==403 and semua()==sebelum,(st,str(d)[:200]))
    st,d=simpan(t,{AR1:1},sem); cek(f'{label} simpan biasa 403, tidak berubah',st==403 and semua()==sebelum,(st,str(d)[:200]))
def simpan(t,sakit,sem=AKTIF,sek=None):
    return req('POST','/api/walas/save',t,{'aksi':'ketidakhadiran','semester_id':sem,'sekolah_id':sek or A['sek'],'guru_id':A['guru'],'sakit':sakit,'izin':{k:0 for k in sakit},'alpa':{k:0 for k in sakit}})
for u in ['admin','waka','guru','tu','siswa','adminB']:
    semua_endpoint(u,tok[u])
semua_endpoint('bekas wali',tok['bekas'],LALU)
sql(f"update rombongan_belajar set guru_id='{gg}' where rombongan_belajar_id='{A['rombel']}'")
semua_endpoint('guru tanpa role wali walau tercatat wali',tok['guru'])
st,_,_=unduh(tok['wali']); cek('wali tanpa rombel: template 404',st==404,st)
sql(f"update rombongan_belajar set guru_id='{A['guru']}' where rombongan_belajar_id='{A['rombel']}'")
st,_,_=unduh(None); cek('tanpa login: template 401',st==401,st)
st,d=kirim(None,isi); cek('tanpa login: impor 401',st==401,st)
st,_,_=unduh(tok['wali'],LALU); cek('halaman semester lain: template 422',st==422,st)

# --- Simpan biasa (perbaikan celah)
awal(); st,d=simpan(tok['wali'],{AR1:2,AR2:3}); cek('wali simpan biasa 200',st==200 and d['color']=='success' and data(AR1)=='2,0,0' and data(AR2)=='3,0,0',(st,d))
for label,target in [('rombel lain',AR3),('sekolah lain',ARB)]:
    awal(); sebelum=semua(); st,d=simpan(tok['wali'],{AR1:1,target:9}); cek(f'wali simpan siswa {label} 403, tidak ada yang berubah',st==403 and semua()==sebelum,(st,str(d)[:200]))
awal(); st,d=simpan(tok['wali'],{AR2:1},sek=Bs['sek']); cek('sekolah_id kiriman diabaikan',st==200 and sql(f"select sekolah_id from absensi where anggota_rombel_id='{AR2}'")==A['sek'],(st,d))
bersih()
total()
