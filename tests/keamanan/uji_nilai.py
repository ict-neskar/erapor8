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

total()
