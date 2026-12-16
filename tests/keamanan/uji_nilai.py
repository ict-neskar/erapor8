"""Uji endpoint Beranda yang mengubah/membaca penilaian: status penilaian, kunci rombel, generate & detil nilai."""
import sys, subprocess, os
from umum import *
area=sys.argv[2]
U=fx['user']; LALU='20212'; AKTIF='20221'
def sql(q): return subprocess.run([os.environ['UJI_PSQL'],'-h','127.0.0.1','-p',os.environ['DB_PORT'],'-U','postgres','-d',os.environ['DB_DATABASE'],'-Atq','-c','set session_replication_role=replica','-c',q],capture_output=True,text=True,check=True).stdout.strip()
def login(u,sem): return req('POST','/api/auth/login',body={'email':f'{u}@uji.test','password':PW,'semester_id':sem})[1]['accessToken']
tok['bekas']=login('bekas',LALU)
tok['adminB']=login('adminB',AKTIF)
SEM=[('aktif',AKTIF),('lalu',LALU)]

if area=='status_penilaian':
    def status(sek): return sql(f"select status from status_penilaian where sekolah_id='{sek}' and semester_id='{AKTIF}'")
    def isi(): sql(f"delete from status_penilaian; insert into status_penilaian(status_penilaian_id,sekolah_id,semester_id,status,created_at,updated_at) values (gen_random_uuid(),'{A['sek']}','{AKTIF}',1,now(),now()),(gen_random_uuid(),'{Bs['sek']}','{AKTIF}',1,now(),now())")
    def tutup(t,sek,sem=AKTIF): return req('POST','/api/dashboard/status-penilaian',t,{'status':False,'sekolah_id':sek,'semester_id':sem})
    for u in ['bekas','waka','guru','wali','tu','siswa','adminB']:
        for label,sem in SEM:
            isi(); st,d=tutup(tok[u],A['sek'],sem); n=sql(f"select count(*) from status_penilaian where sekolah_id='{A['sek']}' and status=0")
            cek(f'{u} tutup penilaian sekolah A (semester {label}) 403, tidak berubah',st==403 and n=='0' and status(A['sek'])=='1',(st,n))
    isi(); st,d=tutup(tok['admin'],Bs['sek']); cek('admin tutup penilaian sekolah lain 403',st==403 and status(Bs['sek'])=='1',(st,status(Bs['sek'])))
    isi(); st,d=req('POST','/api/dashboard/status-penilaian',tok['admin'],{'status':False,'semester_id':AKTIF}); cek('admin tanpa sekolah_id: sekolah sendiri',st==200 and status(A['sek'])=='0' and status(Bs['sek'])=='1',(st,str(d)[:100]))
    isi(); st,d=tutup(tok['admin'],A['sek']); cek('admin tutup penilaian 200',st==200 and status(A['sek'])=='0',(st,str(d)[:100]))
    st,d=req('POST','/api/dashboard/status-penilaian',tok['admin'],{'status':True,'sekolah_id':A['sek'],'semester_id':AKTIF}); cek('admin buka penilaian 200',st==200 and status(A['sek'])=='1',st)
    for u,want in [('admin',True),('tu',False)]:
        st,d=req('POST','/api/dashboard',tok[u],{'periode_aktif':'2022/2023 Ganjil','sekolah_id':A['sek'],'semester_id':AKTIF})
        cek(f'{u} dashboard: bisa_ubah_status={want}',st==200 and d['app'].get('bisa_ubah_status') is want,(st,d.get('app')))
    sql("delete from status_penilaian")

if area=='kunci_rombel':
    R=A['rombel']; RB=Bs['rombel']; RP='66666666-6666-6666-6666-666666666666'
    sql(f"delete from rombongan_belajar where rombongan_belajar_id='{RP}'")
    sql(f"insert into rombongan_belajar(rombongan_belajar_id,sekolah_id,semester_id,kurikulum_id,nama,guru_id,tingkat,jenis_rombel,rombel_id_dapodik,last_sync) values ('{RP}','{A['sek']}','{AKTIF}',900,'Pilihan uji','{A['guru']}',12,16,'{RP}',now())")
    def nilai(r): return sql(f"select kunci_nilai from rombongan_belajar where rombongan_belajar_id='{r}'")
    def setel(r,v): sql(f"update rombongan_belajar set kunci_nilai={v} where rombongan_belajar_id='{r}'")
    def kunci(t,r,aktif=False): return req('POST','/api/dashboard/status-penilaian',t,{'status':aktif,'rombongan_belajar_id':r})[0]
    for u in ['bekas','admin','waka','guru','tu','siswa','adminB']:
        setel(R,0); st=kunci(tok[u],R); cek(f'{u} kunci nilai rombel 403, tidak berubah',st==403 and nilai(R)=='0',(st,nilai(R)))
    setel(RB,0); st=kunci(tok['wali'],RB); cek('wali kunci rombel sekolah lain 403',st==403 and nilai(RB)=='0',(st,nilai(RB)))
    # tercatat sebagai wali di sekolah lain pun tetap ditolak
    sql(f"update rombongan_belajar set guru_id='{A['guru']}' where rombongan_belajar_id='{RB}'")
    st=kunci(tok['wali'],RB); cek('wali tercatat di rombel sekolah lain 403',st==403 and nilai(RB)=='0',(st,nilai(RB)))
    sql(f"update rombongan_belajar set guru_id='{Bs['guru']}' where rombongan_belajar_id='{RB}'")
    # tercatat sebagai wali tetapi tanpa role wali/pilihan di periode aktif
    gg=sql("select guru_id from users where email='guru@uji.test'")
    sql(f"update rombongan_belajar set guru_id='{gg}' where rombongan_belajar_id='{R}'")
    setel(R,0); st=kunci(tok['guru'],R); cek('guru tanpa role wali 403 walau tercatat wali',st==403 and nilai(R)=='0',(st,nilai(R)))
    st=kunci(tok['wali'],R); cek('wali yang bukan wali rombel itu 403',st==403 and nilai(R)=='0',(st,nilai(R)))
    sql(f"update rombongan_belajar set guru_id='{A['guru']}' where rombongan_belajar_id='{R}'")
    st=kunci(tok['wali'],'77777777-7777-7777-7777-777777777777'); cek('rombel tidak ada 403',st==403,st)
    for r,n in [(R,'rombel'),(RP,'rombel pilihan')]:
        setel(r,0); st=kunci(tok['wali'],r); cek(f'wali kunci {n} sendiri 200',st==200 and nilai(r)=='1',(st,nilai(r)))
        st=kunci(tok['wali'],r,True); cek(f'wali buka {n} sendiri 200',st==200 and nilai(r)=='0',(st,nilai(r)))
    sql(f"delete from rombongan_belajar where rombongan_belajar_id='{RP}'")

# Data mapel contoh: P diampu "guru" di rombel A (punya sub mapel), L diampu guru lain di rombel lain, X milik sekolah B
P='88888888-8888-8888-8888-888888888881'; S='88888888-8888-8888-8888-888888888882'
L='88888888-8888-8888-8888-888888888883'; X='88888888-8888-8888-8888-888888888884'
R2='99999999-9999-9999-9999-999999999999'
def guru_id(u): return sql(f"select guru_id from users where email='{u}@uji.test'")
def bersih():
    ids=f"('{P}','{S}','{L}','{X}')"
    sql(f"delete from nilai_akhir where pembelajaran_id in {ids}; delete from pembelajaran where pembelajaran_id in {ids}; delete from rombongan_belajar where rombongan_belajar_id='{R2}'")
def mapel(pid,sek,rombel,guru,induk=None):
    i=f"'{induk}'" if induk else 'null'
    sql(f"insert into pembelajaran(pembelajaran_id,sekolah_id,semester_id,rombongan_belajar_id,guru_id,mata_pelajaran_id,nama_mata_pelajaran,kelompok_id,no_urut,induk_pembelajaran_id,last_sync) values ('{pid}','{sek}','{AKTIF}','{rombel}','{guru}',100,'Mapel uji',1,1,{i},now())")
def nilai(pid,komp,n):
    ar=sql(f"select anggota_rombel_id from anggota_rombel where rombongan_belajar_id='{A['rombel']}' and peserta_didik_id='{A['pd']}'")
    sql(f"insert into nilai_akhir(nilai_akhir_id,sekolah_id,pembelajaran_id,anggota_rombel_id,kompetensi_id,nilai,last_sync) values (gen_random_uuid(),'{A['sek']}','{pid}','{ar}',{komp},{n},now())")
def siapkan_mapel():
    bersih()
    sql(f"insert into rombongan_belajar(rombongan_belajar_id,sekolah_id,semester_id,kurikulum_id,nama,guru_id,tingkat,jenis_rombel,rombel_id_dapodik,last_sync) values ('{R2}','{A['sek']}','{AKTIF}',900,'XI uji','{guru_id('korbanB')}',11,1,'{R2}',now())")
    mapel(P,A['sek'],A['rombel'],guru_id('guru')); mapel(S,A['sek'],A['rombel'],guru_id('guru'),P)
    mapel(L,A['sek'],R2,guru_id('korbanB')); mapel(X,Bs['sek'],Bs['rombel'],guru_id('guru'))

if area=='generate_nilai':
    siapkan_mapel()
    def hasil(): return sql(f"select nilai from nilai_akhir where pembelajaran_id='{P}' and kompetensi_id=4")
    def reset(): sql(f"delete from nilai_akhir where pembelajaran_id in ('{P}','{S}')"); nilai(P,99,70); nilai(S,4,90)
    def gen(t,pid,rombel=A['rombel']): return req('POST','/api/dashboard/generate-nilai',t,{'pembelajaran_id':pid,'mata_pelajaran_id':100,'rombongan_belajar_id':rombel})
    for u in ['admin','bekas','tu','siswa','adminB']:
        reset(); st,d=gen(tok[u],P); cek(f'{u} generate nilai 403, tidak ditulis',st==403 and hasil()=='',(st,hasil()))
    for u in ['guru','wali','waka']:
        reset(); st,d=gen(tok[u],P); cek(f'{u} generate nilai 200',st==200 and hasil()=='80',(st,hasil(),str(d)[:150]))
    for label,palsu in [('rombel lain',R2),('rombel sekolah lain',Bs['rombel'])]:
        reset(); st,d=gen(tok['guru'],P,palsu); cek(f'kiriman {label} diabaikan (rombel dari data mapel)',st==200 and hasil()=='80',(st,hasil()))
    for u,pid,n in [('guru',L,'mapel yang tidak diampu'),('wali',L,'mapel rombel lain'),('guru',X,'mapel sekolah lain'),('waka',X,'mapel sekolah lain')]:
        st,d=gen(tok[u],pid,A['rombel']); cek(f'{u} generate {n} 403',st==403,(st,str(d)[:100]))
    st,d=gen(tok['guru'],'77777777-7777-7777-7777-777777777777'); cek('mapel tidak ada 403',st==403,(st,str(d)[:100]))
    sql(f"update pembelajaran set guru_pengajar_id='{guru_id('bekas')}' where pembelajaran_id='{P}'")
    reset(); st,d=gen(tok['bekas'],P); cek('guru pengajar (team teaching) generate 200',st==200 and hasil()=='80',(st,hasil()))
    sql(f"update pembelajaran set guru_id='{guru_id('tu')}', guru_pengajar_id=null where pembelajaran_id='{P}'")
    reset(); st,d=gen(tok['tu'],P); cek('tercatat pengampu tanpa role guru 403',st==403 and hasil()=='',(st,hasil()))
    bersih()

if area=='detil_penilaian':
    siapkan_mapel(); nilai(P,4,83)
    def detil(t,pid,rombel=A['rombel']): return req('POST','/api/dashboard/detil-penilaian',t,{'pembelajaran_id':pid,'rombongan_belajar_id':rombel})
    bocor=lambda d: isinstance(d,dict) and 'data_siswa' in d
    for u in ['bekas','tu','siswa','adminB']:
        st,d=detil(tok[u],P); cek(f'{u} detil penilaian 403',st==403 and not bocor(d),(st,str(d)[:80]))
    for u in ['guru','wali','waka','admin']:
        st,d=detil(tok[u],P); cek(f'{u} detil penilaian 200',st==200 and bocor(d) and d['data_siswa'][0]['nilai_akhir_kurmer']['nilai']==83,(st,str(d)[:150]))
    st,d=detil(tok['guru'],P,Bs['rombel']); cek('kiriman rombel lain diabaikan (rombel dari data mapel)',st==200 and bocor(d) and (d['data_siswa'][0]['nilai_akhir_kurmer'] or {}).get('nilai')==83,(st,str(d)[:150]))
    for u,pid,n in [('guru',L,'mapel yang tidak diampu'),('wali',L,'mapel rombel lain'),('guru',X,'mapel sekolah lain'),('waka',X,'mapel sekolah lain'),('admin',X,'mapel sekolah lain')]:
        st,d=detil(tok[u],pid); cek(f'{u} detil {n} 403',st==403 and not bocor(d),(st,str(d)[:80]))
    st,d=detil(tok['admin'],'77777777-7777-7777-7777-777777777777'); cek('mapel tidak ada 403',st==403,(st,str(d)[:80]))
    bersih()

total()
