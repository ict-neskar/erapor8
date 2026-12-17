"""Data tambahan uji wali kelas & leger: rombel lain, sekolah lain, semester lalu, dan rombel matpil."""
import os, subprocess
from umum import *

AKTIF='20221'; LALU='20212'
def sql(q):
    r=subprocess.run([os.environ['UJI_PSQL'],'-h','127.0.0.1','-p',os.environ['DB_PORT'],'-U','postgres','-d',os.environ['DB_DATABASE'],'-Atq','-c','set session_replication_role=replica','-c',q],capture_output=True,text=True,encoding='utf-8')
    if r.returncode: raise RuntimeError(r.stderr)
    return r.stdout.strip()
def login(u,sem): return req('POST','/api/auth/login',body={'email':f'{u}@uji.test','password':PW,'semester_id':sem})[1]['accessToken']
tok['bekas']=login('bekas',LALU)
tok['adminB']=login('adminB',AKTIF)

def uid(c,n): return f'{c*8}-0000-0000-0000-{n:012d}'
G={u:sql(f"select guru_id from users where email='{u}@uji.test'") for u in ['guru','bekas']}
G['lain']=uid('d',1)
R2,RL,RM=uid('c',11),uid('c',12),uid('c',13)      # rombel lain, rombel semester lalu, rombel matpil
PD1=A['pd']; PD2=uid('a',11); PDL=uid('a',12)
AR2,ARL,ARM=uid('b',11),uid('b',12),uid('b',13)
AR1=sql(f"select anggota_rombel_id from anggota_rombel where peserta_didik_id='{PD1}' and rombongan_belajar_id='{A['rombel']}'")
ARB=sql(f"select anggota_rombel_id from anggota_rombel where rombongan_belajar_id='{Bs['rombel']}'")

def bersih():
    sql(f"delete from anggota_rombel where anggota_rombel_id in ('{AR2}','{ARL}','{ARM}'); delete from peserta_didik where peserta_didik_id in ('{PD2}','{PDL}'); delete from rombongan_belajar where rombongan_belajar_id in ('{R2}','{RL}','{RM}'); delete from role_user where role_id=(select id from roles where name='pilihan')")
def siapkan():
    bersih()
    for r,sem,nama,guru,jenis in [(R2,AKTIF,'XII lain',G['lain'],1),(RL,LALU,'XI lalu',G['bekas'],1),(RM,AKTIF,'Matpil Uji',G['guru'],16)]:
        sql(f"insert into rombongan_belajar(rombongan_belajar_id,sekolah_id,semester_id,kurikulum_id,nama,guru_id,tingkat,jenis_rombel,rombel_id_dapodik,last_sync) values ('{r}','{A['sek']}','{sem}',900,'{nama}','{guru}',12,{jenis},'{r}',now())")
    for pd,nama,nisn in [(PD2,'Siswa Lain','0011111111'),(PDL,'Siswa Lalu','0022222222')]:
        sql(f"insert into peserta_didik(peserta_didik_id,sekolah_id,nama,no_induk,nisn,jenis_kelamin,tempat_lahir,tanggal_lahir,agama_id,status,anak_ke,kode_wilayah,last_sync) values ('{pd}','{A['sek']}','{nama}','x','{nisn}','L','X','2006-01-01',1,'Anak Kandung',1,'000000',now())")
    for a,sem,r,pd in [(AR2,AKTIF,R2,PD2),(ARL,LALU,RL,PDL),(ARM,AKTIF,RM,PD1)]:
        sql(f"insert into anggota_rombel(anggota_rombel_id,sekolah_id,semester_id,rombongan_belajar_id,peserta_didik_id,anggota_rombel_id_dapodik,last_sync) values ('{a}','{A['sek']}','{sem}','{r}','{pd}','{a}',now())")
def jadikan_pilihan(u):
    # role "pilihan" dibuat perintah pembaruan aplikasi, bukan seeder
    sql("insert into roles(name,display_name,created_at,updated_at) select 'pilihan','Wali Matpil',now(),now() where not exists (select 1 from roles where name='pilihan')")
    sql(f"insert into role_user(role_id,user_id,user_type,team_id) select r.id,u.user_id,'App\\Models\\User',t.id from roles r, users u, teams t where r.name='pilihan' and u.email='{u}@uji.test' and t.name='2022/2023 Ganjil' on conflict do nothing")
