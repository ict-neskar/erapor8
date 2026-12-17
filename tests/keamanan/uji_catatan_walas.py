"""Uji catatan wali kelas: template Excel, pratinjau, impor ({nama}), simpan biasa, dan batas semester >= 20251."""
import sys, subprocess, os, json, tempfile, atexit
from umum import *

LAMA='20221'; AKTIF='20251'; LALU='20212'
DIR=os.path.dirname(os.path.abspath(__file__))
def sql(q): return subprocess.run([os.environ['UJI_PSQL'],'-h','127.0.0.1','-p',os.environ['DB_PORT'],'-U','postgres','-d',os.environ['DB_DATABASE'],'-Atq','-c','set session_replication_role=replica','-c',q],capture_output=True,text=True,check=True).stdout.strip()
def login(u,sem):
    st,d=req('POST','/api/auth/login',body={'email':f'{u}@uji.test','password':PW,'semester_id':sem})
    assert st==200,(u,sem,st,d)
    return d['accessToken']
tmp=tempfile.mkdtemp()
def php(*a,masuk=None): return subprocess.run(['php',os.path.join(DIR,'ubah_xlsx.php'),*a],input=masuk,capture_output=True,text=True,encoding='utf-8',check=True).stdout
def baca(isi):
    p=os.path.join(tmp,'baca.xlsx'); open(p,'wb').write(isi); return json.loads(php('baca',p))
def ubah(isi,sel={},judul=None):
    a=os.path.join(tmp,'asal.xlsx'); b=os.path.join(tmp,'hasil.xlsx'); open(a,'wb').write(isi)
    d={'sel':sel}
    if judul: d['judul']=judul
    php('ubah',a,b,masuk=json.dumps(d)); return open(b,'rb').read()


PD1=A['pd']; PD2='aaaaaaaa-0000-0000-0000-000000000022'; PD3='aaaaaaaa-0000-0000-0000-000000000023'
AR2='bbbbbbbb-0000-0000-0000-000000000022'; AR3='bbbbbbbb-0000-0000-0000-000000000023'
R3='cccccccc-0000-0000-0000-000000000023'
AR1=sql(f"select anggota_rombel_id from anggota_rombel where peserta_didik_id='{PD1}' and rombongan_belajar_id='{A['rombel']}'")
gg=sql("select guru_id from users where email='guru@uji.test'")
def bersih():
    sql(f"delete from catatan_wali; delete from anggota_rombel where anggota_rombel_id in ('{AR2}','{AR3}'); delete from peserta_didik where peserta_didik_id in ('{PD2}','{PD3}'); delete from rombongan_belajar where rombongan_belajar_id='{R3}'")
def pindah(sem):
    sql(f"update ref.semester set periode_aktif=case when semester_id='{sem}' then 1 else 0 end; update rombongan_belajar set semester_id='{sem}' where rombongan_belajar_id='{A['rombel']}'; update anggota_rombel set semester_id='{sem}' where rombongan_belajar_id='{A['rombel']}'")
bersih()
# Seeder hanya sampai sebelum PPA Revisi: tambahkan semester 20251
sql("insert into ref.tahun_ajaran(tahun_ajaran_id,nama,periode_aktif,tanggal_mulai,tanggal_selesai,created_at,updated_at,last_sync) values (2025,'2025/2026',0,'2025-07-01','2026-06-30',now(),now(),now()) on conflict do nothing")
sql(f"insert into ref.semester(semester_id,tahun_ajaran_id,nama,semester,periode_aktif,tanggal_mulai,tanggal_selesai,created_at,updated_at,last_sync) values ('{AKTIF}',2025,'2025/2026 Ganjil',1,0,'2025-07-01','2025-12-31',now(),now(),now()) on conflict do nothing")
# Kembalikan periode & data walau uji ini berhenti di tengah: rangkaian sesudahnya memakai periode 20221
def pulihkan():
    pindah(LAMA); bersih()
    sql("delete from role_user where team_id in (select id from teams where name='2025/2026 Ganjil'); delete from teams where name='2025/2026 Ganjil'")
atexit.register(pulihkan)
sql(f"insert into rombongan_belajar(rombongan_belajar_id,sekolah_id,semester_id,kurikulum_id,nama,guru_id,tingkat,jenis_rombel,rombel_id_dapodik,last_sync) values ('{R3}','{A['sek']}','{AKTIF}',900,'XI lain',gen_random_uuid(),11,1,'{R3}',now())")
for pd,a,r,nama,nisn in [(PD2,AR2,A['rombel'],'MUH. ZAKI UJI','0012345678'),(PD3,AR3,R3,'Rombel Lain','0099999999')]:
    sql(f"insert into peserta_didik(peserta_didik_id,sekolah_id,nama,no_induk,nisn,jenis_kelamin,tempat_lahir,tanggal_lahir,agama_id,status,anak_ke,kode_wilayah,last_sync) values ('{pd}','{A['sek']}','{nama}','x','{nisn}','L','X','2006-01-01',1,'Anak Kandung',1,'000000',now())")
    sql(f"insert into anggota_rombel(anggota_rombel_id,sekolah_id,semester_id,rombongan_belajar_id,peserta_didik_id,anggota_rombel_id_dapodik,last_sync) values ('{a}','{A['sek']}','{AKTIF}','{r}','{pd}','{a}',now())")
pindah(AKTIF)
# Role per periode: buat team semester 2025 dan salin role periode 2022
nama_sem=sql(f"select nama from ref.semester where semester_id='{AKTIF}'")
sql(f"insert into teams(name,display_name,description,created_at,updated_at) select '{nama_sem}','{nama_sem}','{nama_sem}',now(),now() where not exists (select 1 from teams where name='{nama_sem}')")
sql(f"insert into role_user(role_id,user_id,user_type,team_id) select ru.role_id,ru.user_id,ru.user_type,n.id from role_user ru join teams t on t.id=ru.team_id and t.name='2022/2023 Ganjil' join teams n on n.name='{nama_sem}' on conflict do nothing")
for u in ['admin','waka','guru','wali','tu','siswa','adminB']: tok[u]=login(u,AKTIF)
tok['bekas']=login('bekas',LALU)

def data(a): return sql(f"select coalesce(max(uraian_deskripsi),'') from catatan_wali where anggota_rombel_id='{a}' and type='catatan_walas'")
def semua(): return sql("select coalesce(string_agg(x::text,';' order by x::text),'') from catatan_wali x")
def awal(): sql(f"delete from catatan_wali; insert into catatan_wali(catatan_wali_id,sekolah_id,anggota_rombel_id,type,uraian_deskripsi,last_sync) values (gen_random_uuid(),'{A['sek']}','{AR1}','catatan_walas','catatan lama',now()),(gen_random_uuid(),'{A['sek']}','{AR1}','kokurikuler','catatan koku',now())")
def unduh(t,sem=AKTIF): return req('GET',f'/api/walas/catatan-walas/template?semester_id={sem}',t,raw=True)
def kirim(t,isi,aksi='impor',sem=AKTIF,nama='k.xlsx'): return req('POST',f'/api/walas/catatan-walas/{aksi}',t,{'semester_id':sem},files={'berkas':(nama,isi)})
def simpan(t,teks,sem=AKTIF): return req('POST','/api/walas/save',t,{'aksi':'catatan_walas','semester_id':sem,'uraian_deskripsi':teks})

# --- Template
awal()
st,isi,ct=unduh(tok['wali']); cek('wali unduh template 200 xlsx',st==200 and isi[:2]==b'PK',(st,isi[:200]))
x=baca(isi); s=x['sel']
cek('header persis',[s[k+'1'][0] for k in 'ABCD']==['PD_ID','NAMA PESERTA DIDIK','NISN','CATATAN WALI KELAS'] and 'E1' not in s,s)
cek('nama sheet berkode semester',x['judul']==f'Catatan Wali {AKTIF}',x['judul'])
cek('hanya siswa rombel wali',sorted(s[k][0] for k in s if k[0]=='A' and k!='A1')==sorted([PD1,PD2]),s)
baris={s[f'A{r}'][0]:r for r in (2,3)}; r1,r2=baris[PD1],baris[PD2]
cek('NISN teks, nol di depan utuh',s[f'C{r2}'][:3]==['0012345678','s','@'],s[f'C{r2}'])
cek('hanya catatan wali kelas yang terisi',s[f'D{r1}'][0]=='catatan lama' and s.get(f'D{r2}',[None])[0] in (None,''),s)
cek('sheet diproteksi, hanya kolom D terbuka',x['proteksi'] and s[f'D{r1}'][3]=='unprotected' and all(s[f'{k}{r1}'][3]!='unprotected' for k in 'ABC'),s)

# --- Impor
awal(); sebelum=semua()
berkas=ubah(isi,{f'D{r1}':'{nama} aktif.\r\nPertahankan, {nama}!',f'D{r2}':'  {nama} rajin  '})
st,d=kirim(tok['wali'],berkas,'pratinjau')
baru={b['anggota_rombel_id']:b for b in d['baris']} if st==200 else {}
cek('pratinjau 200, tidak menyimpan',st==200 and d['jumlah_berubah']==2 and semua()==sebelum,(st,d))
cek('pratinjau: {nama} sudah diganti, lama ikut',st==200 and baru[AR1]['lama']=='catatan lama' and baru[AR1]['baru']=='Siswa aktif.\nPertahankan, Siswa!' and baru[AR2]['baru']=='Zaki rajin',d)
st,d=kirim(tok['wali'],berkas); cek('impor 200',st==200 and d['color']=='success',(st,d))
cek('tersimpan sama dengan pratinjau',data(AR1)=='Siswa aktif.\nPertahankan, Siswa!' and data(AR2)=='Zaki rajin',(data(AR1),data(AR2)))
cek('kokurikuler tidak tersentuh',sql(f"select uraian_deskripsi from catatan_wali where type='kokurikuler'")=='catatan koku')
for label,v in [('kosong',None),('spasi','   '),('strip','-')]:
    awal(); sebelum=semua(); st,d=kirim(tok['wali'],ubah(isi,{f'D{r1}':v}))
    cek(f'sel {label}: tidak menimpa/menghapus',st==200 and semua()==sebelum,(st,d,data(AR1)))
awal(); sebelum=semua(); st,d=kirim(tok['wali'],isi); cek('template tanpa perubahan: tidak ada perubahan',st==200 and d['jumlah_berubah']==0 and semua()==sebelum,(st,d))
awal(); st,d=kirim(tok['wali'],ubah(isi,{f'D{r1}':'=1+1',f'D{r2}':'isi dua'}))
cek('rumus: baris dilewati, lainnya tersimpan',st==200 and len(d['dilewati'])==1 and data(AR1)=='catatan lama' and data(AR2)=='isi dua',(st,d))
awal(); st,d=kirim(tok['wali'],ubah(isi,{f'C{r1}':'9999999999',f'D{r1}':'x'})); cek('NISN tidak cocok: baris dilewati',st==200 and len(d['dilewati'])==1 and data(AR1)=='catatan lama',(st,d))

def tolak(nama,isi_berkas,aksi_nama='k.xlsx'):
    for aksi in ('pratinjau','impor'):
        awal(); sebelum=semua(); st,d=kirim(tok['wali'],isi_berkas,aksi,nama=aksi_nama)
        cek(f'{nama}: {aksi} ditolak 422',st==422 and semua()==sebelum and isinstance(d,dict) and d.get('text',d.get('message')),(st,d))
tolak('bukan xlsx',b'PD_ID,NAMA\n1,2\n','k.csv')
tolak('header diubah',ubah(isi,{'D1':'Catatan'}))
tolak('template semester lain',ubah(isi,judul=f'Catatan Wali {LAMA}'))
tolak('template kokurikuler',ubah(isi,judul=f'Kokurikuler {AKTIF}'))
tolak('siswa rombel lain',ubah(isi,{f'D{r1}':'x',f'A{r2}':PD3,f'C{r2}':'0099999999',f'D{r2}':'x'}))
tolak('siswa sekolah lain',ubah(isi,{f'D{r1}':'x',f'A{r2}':Bs['pd']}))

# --- Role lain ditolak
def semua_endpoint(label,t,sem=AKTIF):
    awal(); sebelum=semua()
    st,_,_=unduh(t,sem); cek(f'{label} unduh template 403',st==403,st)
    for aksi in ('pratinjau','impor'):
        st,d=kirim(t,ubah(isi,{f'D{r1}':'x'}),aksi,sem=sem); cek(f'{label} {aksi} 403, tidak berubah',st==403 and semua()==sebelum,(st,str(d)[:200]))
    st,d=simpan(t,{AR1:'x'},sem); cek(f'{label} simpan biasa 403, tidak berubah',st==403 and semua()==sebelum,(st,str(d)[:200]))
for u in ['admin','waka','guru','tu','siswa','adminB']: semua_endpoint(u,tok[u])
semua_endpoint('bekas wali',tok['bekas'],LALU)
st,_,_=unduh(None); cek('tanpa login: template 401',st==401,st)
st,d=kirim(None,isi); cek('tanpa login: impor 401',st==401,st)
st,_,_=unduh(tok['wali'],LALU); cek('halaman semester lain: template 422',st==422,st)

# --- Simpan biasa di PPA Revisi
awal(); st,d=simpan(tok['wali'],{AR1:'baru',AR2:'dua'}); cek('wali simpan biasa 200',st==200 and d['color']=='success' and data(AR1)=='baru' and data(AR2)=='dua',(st,d))
awal(); sebelum=semua(); st,d=simpan(tok['wali'],{AR1:'x',AR3:'x'}); cek('simpan siswa rombel lain 403',st==403 and semua()==sebelum,(st,str(d)[:200]))

# --- Simpan biasa: kosong = hapus, sekolah_id kiriman diabaikan
awal(); st,d=simpan(tok['wali'],{AR1:''}); cek('simpan biasa: isian kosong menghapus catatan',st==200 and data(AR1)=='' and sql("select count(*) from catatan_wali where type='kokurikuler'")=='1',(st,d))
awal(); st,d=req('POST','/api/walas/save',tok['wali'],{'aksi':'catatan_walas','semester_id':AKTIF,'sekolah_id':Bs['sek'],'uraian_deskripsi':{AR2:'x'}})
cek('simpan biasa: sekolah_id kiriman diabaikan',st==200 and sql(f"select sekolah_id from catatan_wali where anggota_rombel_id='{AR2}'")==A['sek'],(st,d))
awal(); sebelum=semua(); st,d=simpan(tok['wali'],{AR1:'x',Bs['pd']:'x'}); cek('simpan siswa di luar rombel 403',st==403 and semua()==sebelum,(st,str(d)[:200]))

# --- Semester sebelum 20251: semua ditolak, wali sah sekalipun
sql(f"delete from anggota_rombel where anggota_rombel_id in ('{AR2}','{AR3}')")
pindah(LAMA); tok['wali']=login('wali',LAMA)
semua_endpoint(f'wali semester {LAMA}',tok['wali'],LAMA)
total()
