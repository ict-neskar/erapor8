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

total()
