"""Cetak rapor per semester lewat tautan bertanda tangan (POST /api/cetak/tautan + rute /cetak/*).
Yang berhak mencetak semester yang dipilih saat login (termasuk semester lama); selain itu ditolak.
Tautan dibuat hanya setelah hak diperiksa; semester/siswa/sekolah ikut ditandatangani, berlaku ±5 menit."""
import json, subprocess
from data_walas import *

siapkan()
# Semester lama era PPA (seperti contoh 20241): tampilan rapor sama dengan semester aktif; 20212 (pra-PPA) tidak dipakai di sini.
OLD='20241'; TIM='2024/2025 Ganjil'
sql("insert into ref.tahun_ajaran(tahun_ajaran_id,nama,periode_aktif,tanggal_mulai,tanggal_selesai,created_at,updated_at,last_sync) select 2024,'2024/2025',0,'2024-07-01','2024-12-31',now(),now(),now() where not exists (select 1 from ref.tahun_ajaran where tahun_ajaran_id=2024)")
sql("insert into ref.semester(semester_id,tahun_ajaran_id,nama,semester,periode_aktif,tanggal_mulai,tanggal_selesai,created_at,updated_at,last_sync) select '20241',2024,'2024/2025 Ganjil',1,0,'2024-07-01','2024-12-31',now(),now(),now() where not exists (select 1 from ref.semester where semester_id='20241')")
sql(f"insert into teams(name,display_name,description,created_at,updated_at) select '{TIM}','{TIM}','{TIM}',now(),now() where not exists (select 1 from teams where name='{TIM}')")
DIR=os.path.dirname(os.path.abspath(__file__))
RW,ARW=uid('c',21),uid('b',21)   # rombel semester lalu milik 'wali' (guru A), anggotanya PD2
RX,ARX=uid('c',22),uid('b',22)   # rombel semester lalu guru lain, anggotanya PDX
PDX=uid('a',21)
PKL_A,PKL_L,RENC,RENC2,AKTPD=uid('f',1),uid('f',2),uid('f',3),uid('f',4),uid('f',5)
def bersih2():
    sql(f"delete from pd_pkl where pkl_id in ('{PKL_A}','{PKL_L}'); delete from praktik_kerja_lapangan where pkl_id in ('{PKL_A}','{PKL_L}'); delete from rencana_ukk where rencana_ukk_id in ('{RENC}','{RENC2}'); delete from anggota_rombel where anggota_rombel_id in ('{ARW}','{ARX}'); delete from rombongan_belajar where rombongan_belajar_id in ('{RW}','{RX}'); delete from peserta_didik where peserta_didik_id='{PDX}'")
    sql("delete from role_user using users u, teams t, roles r where role_user.user_id=u.user_id and role_user.team_id=t.id and role_user.role_id=r.id and u.email in ('wali@uji.test','guru@uji.test') and ((r.name='wali' and t.name='2024/2025 Ganjil') or r.name in ('pembimbing','internal'))")
    sql("delete from role_user using users u, teams t where role_user.user_id=u.user_id and role_user.team_id=t.id and t.name='2024/2025 Ganjil' and u.email='admin@uji.test'")
bersih2()
sql(f"update peserta_didik set kerja_ayah=1,kerja_ibu=1,kerja_wali=1 where peserta_didik_id='{PD2}'")
for r,guru in [(RW,A['guru']),(RX,G['lain'])]:
    sql(f"insert into rombongan_belajar(rombongan_belajar_id,sekolah_id,semester_id,kurikulum_id,nama,guru_id,tingkat,jenis_rombel,rombel_id_dapodik,last_sync) values ('{r}','{A['sek']}','{OLD}',900,'XI lalu {r[:2]}','{guru}',11,1,'{r}',now())")
sql(f"insert into peserta_didik(peserta_didik_id,sekolah_id,nama,no_induk,nisn,jenis_kelamin,tempat_lahir,tanggal_lahir,agama_id,status,anak_ke,kode_wilayah,kerja_ayah,kerja_ibu,kerja_wali,last_sync) values ('{PDX}','{A['sek']}','Siswa Orang Lain','x','0033333333','L','X','2006-01-01',1,'Anak Kandung',1,'000000',1,1,1,now())")
for a,r,pd in [(ARW,RW,PD2),(ARX,RX,PDX)]:
    sql(f"insert into anggota_rombel(anggota_rombel_id,sekolah_id,semester_id,rombongan_belajar_id,peserta_didik_id,anggota_rombel_id_dapodik,last_sync) values ('{a}','{A['sek']}','{OLD}','{r}','{pd}','{a}',now())")
def peran(u,nama,tim):
    sql(f"insert into roles(name,display_name,created_at,updated_at) select '{nama}','{nama}',now(),now() where not exists (select 1 from roles where name='{nama}')")
    sql(f"insert into role_user(role_id,user_id,user_type,team_id) select r.id,u.user_id,'App\\Models\\User',t.id from roles r, users u, teams t where r.name='{nama}' and u.email='{u}@uji.test' and t.name='{tim}' on conflict do nothing")

def tautan(t,jenis,**k): return req('POST','/api/cetak/tautan',t,{'jenis':jenis,**k})
def pdf(label,t,jenis,**k):
    st,d=tautan(t,jenis,**k)
    if st!=200: return cek(label,False,(st,str(d)[:150]))
    s2,c,ct=req('GET',d['url'],raw=True); cek(label,s2==200 and c[:4]==b'%PDF',(s2,ct,c[:120]))
def tolak(label,t,jenis,kode,**k):
    st,d=tautan(t,jenis,**k); cek(f'{label} {kode}',st==kode and 'url' not in (d if isinstance(d,dict) else {}),(st,str(d)[:150]))

JENIS=['rapor-akademik','rapor-cover','rapor-pelengkap']
print('--- Administrator: semester aktif dan semester lama')
for j in JENIS: pdf(f'admin {j} semester aktif',tok['admin'],j,peserta_didik_id=PD1,semester_id=AKTIF)
pdf('admin rapor-nilai-akhir semester aktif',tok['admin'],'rapor-nilai-akhir',anggota_rombel_id=AR1,semester_id=AKTIF)
peran('admin','admin',TIM); tok['admin_lalu']=login('admin',OLD)
for j in JENIS: pdf(f'admin (login semester lama) {j} semester lama',tok['admin_lalu'],j,peserta_didik_id=PD2,semester_id=OLD)
pdf('admin (login semester lama) rapor-nilai-akhir',tok['admin_lalu'],'rapor-nilai-akhir',anggota_rombel_id=ARW,semester_id=OLD)
tolak('admin: siswa tidak ada di semester itu',tok['admin_lalu'],'rapor-akademik',404,peserta_didik_id=PD1,semester_id=OLD)
tolak('admin: siswa sekolah lain',tok['admin'],'rapor-akademik',404,peserta_didik_id=Bs['pd'],semester_id=AKTIF)
tolak('admin: sekolah_id kiriman tidak dipakai (tetap sekolah akun)',tok['admin'],'rapor-akademik',404,peserta_didik_id=Bs['pd'],semester_id=AKTIF,sekolah_id=Bs['sek'])
st,d=tautan(tok['admin'],'rapor-akademik',peserta_didik_id=PD1,semester_id=AKTIF,sekolah_id=Bs['sek'])
cek('admin: link memuat sekolah akun, bukan kiriman',st==200 and A['sek'] in d['url'] and Bs['sek'] not in d['url'],(st,str(d)[:200]))
print('--- Waka')
pdf('waka rapor-akademik semester aktif',tok['waka'],'rapor-akademik',peserta_didik_id=PD1,semester_id=AKTIF)
tolak('waka: semester lama tanpa role waka di semester itu',tok['waka'],'rapor-akademik',403,peserta_didik_id=PD2,semester_id=OLD)
tolak('admin: semester lalu tanpa role admin di semester itu (guru)',tok['guru'],'rapor-akademik',403,peserta_didik_id=PD2,semester_id=OLD)

print('--- Wali kelas')
pdf('wali rapor-akademik siswanya (aktif)',tok['wali'],'rapor-akademik',peserta_didik_id=PD1,semester_id=AKTIF)
pdf('wali rapor-nilai-akhir siswanya (aktif)',tok['wali'],'rapor-nilai-akhir',anggota_rombel_id=AR1,semester_id=AKTIF)
tolak('wali: siswa rombel guru lain (aktif)',tok['wali'],'rapor-akademik',403,peserta_didik_id=PD2,semester_id=AKTIF)
tolak('wali: nilai-akhir siswa rombel guru lain',tok['wali'],'rapor-nilai-akhir',403,anggota_rombel_id=AR2,semester_id=AKTIF)
tolak('wali: siswa semester lama tanpa role wali di semester itu',tok['wali'],'rapor-akademik',403,peserta_didik_id=PD2,semester_id=OLD)
tolak('wali: siswa sekolah lain',tok['wali'],'rapor-akademik',404,peserta_didik_id=Bs['pd'],semester_id=AKTIF)
peran('wali','wali',TIM); peran('wali','guru',TIM)
tok['wali_lalu']=login('wali',OLD)
for j in JENIS: pdf(f'wali (login semester lama) {j} siswa rombelnya',tok['wali_lalu'],j,peserta_didik_id=PD2,semester_id=OLD)
pdf('wali (login semester lama) rapor-nilai-akhir',tok['wali_lalu'],'rapor-nilai-akhir',anggota_rombel_id=ARW,semester_id=OLD)
tolak('wali semester lama: siswa rombel wali lain',tok['wali_lalu'],'rapor-akademik',403,peserta_didik_id=PDX,semester_id=OLD)
tolak('wali semester lama: siswa semester aktif dengan semester_id lama',tok['wali_lalu'],'rapor-akademik',404,peserta_didik_id=PD1,semester_id=OLD)
st,d=req('GET',f"/api/walas?aksi=cetak-rapor&semester_id={OLD}",tok['wali_lalu']); names=str(d).lower()
cek('wali semester lama: daftar cetak hanya siswa rombelnya',st==200 and 'siswa lain' in names and 'siswa orang lain' not in names and 'siswa a' not in names,(st,names[:200]))
st,d=req('GET',f"/api/walas?aksi=catatan-walas&semester_id={OLD}",tok['wali_lalu']); cek('wali semester lama: aksi selain cetak tetap 422',st==422,(st,str(d)[:100]))
st,d=req('GET',f"/api/walas?aksi=cetak-rapor&semester_id=99999",tok['wali_lalu']); cek('semester tidak dikenal 422',st==422,(st,str(d)[:100]))

print('--- Peran lain, lintas sekolah, tanpa login')
for u in ['guru','tu','siswa']: tolak(f'{u}',tok[u],'rapor-akademik',403,peserta_didik_id=PD1,semester_id=AKTIF)
tolak('adminB siswa sekolah A',tok['adminB'],'rapor-akademik',404,peserta_didik_id=PD1,semester_id=AKTIF)
tolak('tanpa login',None,'rapor-akademik',401,peserta_didik_id=PD1,semester_id=AKTIF)
tolak('token palsu','999|palsu','rapor-akademik',401,peserta_didik_id=PD1,semester_id=AKTIF)
tolak('bekas admin (role hanya di semester lalu) untuk semester aktif',tok['bekas'],'rapor-akademik',403,peserta_didik_id=PD1,semester_id=AKTIF)
tolak('semester tidak dikenal',tok['admin'],'rapor-akademik',422,peserta_didik_id=PD1,semester_id='99999')
tolak('semester bukan 5 angka',tok['admin'],'rapor-akademik',422,peserta_didik_id=PD1,semester_id="20221' or 1=1")
tolak('jenis tidak dikenal',tok['admin'],'rapor-semester',422,peserta_didik_id=PD1,semester_id=AKTIF)
tolak('id bukan uuid',tok['admin'],'rapor-akademik',422,peserta_didik_id='abc',semester_id=AKTIF)

print('--- PKL')
for p,sem,guru in [(PKL_A,AKTIF,G['guru']),(PKL_L,AKTIF,G['lain'])]:
    sql(f"insert into praktik_kerja_lapangan(pkl_id,sekolah_id,guru_id,rombongan_belajar_id,akt_pd_id,tanggal_mulai,tanggal_selesai,semester_id,last_sync) values ('{p}','{A['sek']}','{guru}','{A['rombel']}','{AKTPD}','2022-07-01','2022-09-01','{sem}',now())")
    sql(f"insert into pd_pkl(pd_pkl_id,peserta_didik_id,pkl_id,last_sync) values ('{uid('f',50+int(p[-1]))}','{PD1}','{p}',now())")
peran('guru','pembimbing','2022/2023 Ganjil'); tok['guru']=login('guru',AKTIF)
for label,t,pkl,kode in [('pembimbing: PKL miliknya',tok['guru'],PKL_A,200),('pembimbing: PKL pembimbing lain',tok['guru'],PKL_L,403),('admin: PKL mana pun',tok['admin'],PKL_L,200),('wali tanpa role pembimbing',tok['wali'],PKL_A,403),('tu',tok['tu'],PKL_A,403),('adminB',tok['adminB'],PKL_A,404)]:
    st,d=tautan(t,'rapor-pkl',peserta_didik_id=PD1,pkl_id=pkl,semester_id=AKTIF); cek(f'{label} {kode}',st==kode,(st,str(d)[:150]))
tolak('PKL: siswa bukan anggota PKL',tok['admin'],'rapor-pkl',404,peserta_didik_id=PD2,pkl_id=PKL_A,semester_id=AKTIF)

print('--- Sertifikat UKK')
for r,internal in [(RENC,G['guru']),(RENC2,G['lain'])]:
    sql(f"insert into rencana_ukk(rencana_ukk_id,sekolah_id,semester_id,paket_ukk_id,internal,eksternal,tanggal_sertifikat,last_sync) values ('{r}','{A['sek']}','{AKTIF}','{uid('f',60)}','{internal}','{uid('f',61)}','2023-01-01',now())")
peran('guru','internal','2022/2023 Ganjil'); tok['guru']=login('guru',AKTIF)
for label,t,r,kode in [('penguji internal rencananya',tok['guru'],RENC,200),('penguji internal rencana lain',tok['guru'],RENC2,403),('admin',tok['admin'],RENC2,200),('tu',tok['tu'],RENC,403),('siswa',tok['siswa'],RENC,403),('adminB',tok['adminB'],RENC,404)]:
    st,d=tautan(t,'sertifikat',anggota_rombel_id=AR1,rencana_ukk_id=r); cek(f'sertifikat {label} {kode}',st==kode,(st,str(d)[:150]))

print('--- Daftar rombel/siswa Cetak Rapor Kelas (monitoring/get-data): role admin/waka pada semester yang diminta')
def gd(t,**k): return req('POST','/api/monitoring/get-data',t,k)
st,d=gd(tok['admin'],data='rombel',semester_id=AKTIF); cek('admin rombel semester aktif 200',st==200 and 'XII A' in [r['nama'] for r in d] and 'XI lalu' not in str(d),(st,str(d)[:150]))
st,d=gd(tok['admin_lalu'],data='rombel',semester_id=OLD); cek('admin rombel semester lama 200',st==200 and len(d)==2,(st,str(d)[:150]))
st,d=gd(tok['admin_lalu'],data='siswa',rombongan_belajar_id=RW,semester_id=OLD); cek('admin siswa rombel semester lama 200',st==200 and len(d['data_siswa'])==1,(st,str(d)[:150]))
st,d=gd(tok['waka'],data='rombel',semester_id=AKTIF); cek('waka rombel semester aktif 200',st==200,(st,str(d)[:150]))
for u in ['guru','tu','siswa','wali']:
    st,d=gd(tok[u],data='rombel',semester_id=AKTIF); cek(f'{u} rombel 403',st==403,(st,str(d)[:100]))
    st,d=gd(tok[u],data='siswa',rombongan_belajar_id=A['rombel'],semester_id=AKTIF); cek(f'{u} siswa 403',st==403,(st,str(d)[:100]))
st,d=gd(tok['waka'],data='rombel',semester_id=OLD); cek('waka rombel semester lama tanpa role 403',st==403,(st,str(d)[:100]))
st,d=gd(tok['waka'],data='siswa',rombongan_belajar_id=RW,semester_id=AKTIF); cek('waka siswa rombel semester lama (semester_id kiriman diakali) 403',st==403,(st,str(d)[:100]))
st,d=gd(tok['bekas'],data='rombel',semester_id=AKTIF); cek('bekas admin rombel semester aktif 403',st==403,(st,str(d)[:100]))
st,d=gd(tok['adminB'],data='siswa',rombongan_belajar_id=A['rombel'],semester_id=AKTIF); cek('adminB siswa rombel sekolah A 404',st==404,(st,str(d)[:100]))
st,d=gd(None,data='rombel',semester_id=AKTIF); cek('tanpa login 401',st==401,(st,str(d)[:100]))

print('--- Rute /cetak tanpa tanda tangan, diubah, atau kedaluwarsa')
def rute(nama,detik,**p): return subprocess.run(['php',os.path.join(DIR,'ttd_tautan.php'),nama,str(detik),json.dumps(p)],capture_output=True,text=True,encoding='utf-8',check=True).stdout.strip()
def buka(label,u,kode,pdf_ok=False):
    st,c,ct=req('GET',u,raw=True); cek(label,st==kode and (c[:4]==b'%PDF')==pdf_ok,(st,ct,c[:100]))
base=f"/cetak/rapor-akademik/{PD1}/{A['sek']}/{AKTIF}"
buka('tanpa tanda tangan 403',base,403)
buka('rapor-cover tanpa tanda tangan 403',f"/cetak/rapor-cover/{PD1}/{A['sek']}/{AKTIF}",403)
buka('rapor-pelengkap tanpa tanda tangan 403',f"/cetak/rapor-pelengkap/{PD1}/{A['sek']}/{AKTIF}",403)
buka('rapor-nilai-akhir tanpa tanda tangan 403',f"/cetak/rapor-nilai-akhir/{AR1}/{A['sek']}/{AKTIF}",403)
buka('rapor-pkl tanpa tanda tangan 403',f"/cetak/rapor-pkl/{PD1}/{PKL_A}/{G['guru']}/{AKTIF}",403)
buka('sertifikat tanpa tanda tangan 403',f"/cetak/sertifikat/{AR1}/{RENC}",403)
buka('tanda tangan palsu 403',base+'?expires=9999999999&signature=abc',403)
sah=rute('rapor-akademik',300,peserta_didik_id=PD1,sekolah_id=A['sek'],semester_id=AKTIF)
buka('tautan sah (tanpa token, ±5 menit) 200',sah,200,True)
buka('tautan kedaluwarsa 403',rute('rapor-akademik',-5,peserta_didik_id=PD1,sekolah_id=A['sek'],semester_id=AKTIF),403)
for label,ganti in [('semester diubah',(f"/{AKTIF}?",f"/{OLD}?")),('siswa diubah',(PD1,PD2)),('sekolah diubah',(A['sek'],Bs['sek']))]:
    buka(f'tautan {label} 403',sah.replace(*ganti,1),403)
buka('tanda tangan dilepas 403',sah.split('&signature=')[0],403)
buka('tanda tangan dari rute lain 403',sah.replace('/rapor-akademik/','/rapor-pelengkap/',1),403)
buka('masa berlaku diperpanjang 403',__import__('re').sub(r'expires=\d+','expires=9999999999',sah),403)
st,d=tautan(tok['admin'],'rapor-akademik',peserta_didik_id=PD1,semester_id=AKTIF)
exp=int(__import__('re').search(r'expires=(\d+)',d['url']).group(1)); import time
cek('tautan dari server berlaku ±5 menit',st==200 and 240<=exp-time.time()<=310,(exp-time.time()))
print('--- Rute yang tidak disentuh tetap terbuka (dicatat, bukan lulus/gagal keamanan)')
bersih2(); bersih()
sql(f"delete from role_user using teams t where role_user.team_id=t.id and t.name='{TIM}'; delete from teams where name='{TIM}'; delete from ref.semester where semester_id='20241'; delete from ref.tahun_ajaran where tahun_ajaran_id=2024")
total()
