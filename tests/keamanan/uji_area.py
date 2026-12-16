import sys, subprocess, os, uuid, io, zipfile
from umum import *
area=sys.argv[2]
U=fx['user']; LALU='20212'; AKTIF='20221'
FOLDER=os.environ['LARAVEL_STORAGE_PATH']+'/app/private/e-rapor-smk'
def sql(q): return subprocess.run([os.environ['UJI_PSQL'],'-h','127.0.0.1','-p',os.environ['DB_PORT'],'-U','postgres','-d',os.environ['DB_DATABASE'],'-Atq','-c','set session_replication_role=replica','-c',q],capture_output=True,text=True,check=True).stdout.strip()
def login(u,sem): return req('POST','/api/auth/login',body={'email':f'{u}@uji.test','password':PW,'semester_id':sem})[1]['accessToken']
tok={u:login(u,AKTIF) for u in ['admin','waka','guru','wali','tu','siswa']}
tok['bekas']=login('bekas',LALU)
ditolak=['bekas','guru','wali','tu','siswa','waka']
SEM=[('aktif',AKTIF),('lalu',LALU)]
zipbytes=io.BytesIO(); zipfile.ZipFile(zipbytes,'w').writestr('a.txt','x'); zipbytes=zipbytes.getvalue()
def berkas():
    os.makedirs(FOLDER,exist_ok=True)
    if not os.path.exists(FOLDER+'/uji.zip'): open(FOLDER+'/uji.zip','wb').write(zipbytes)

if area=='backup':
    aksi={
     'daftar':   lambda t,s: req('GET',f'/api/setting?data=backup&semester_id={s}',t),
     'buat':     lambda t,s: req('POST','/api/setting/proses-backup',t,{'semester_id':s}),
     'unggah':   lambda t,s: req('POST','/api/setting/upload-restore',t,{'semester_id':s},files={'zip_file':('a.zip',zipbytes)}),
     'unduh':    lambda t,s: req('GET',f'/api/setting/unduh-backup/uji.zip?semester_id={s}',t,raw=True)[:2],
     'hapus':    lambda t,s: req('POST','/api/setting/hapus-file',t,{'semester_id':s,'zip_file':'uji.zip'}),
    }
    for u in ditolak:
        for label,sem in SEM:
            for n,f in aksi.items():
                berkas(); st=f(tok[u],sem)[0]; cek(f'{u} backup {n} (semester {label}) 403',st==403,st)
    for label,sem in SEM:
        for n,f in aksi.items():
            berkas(); r=f(tok['admin'],sem); cek(f'admin backup {n} (semester {label}) 200',r[0]==200 and (n!='hapus' or r[1]['color']=='success'),(r[0],str(r[1])[:120]))

if area=='foto_cover':
    def f(t,s,sek): return req('POST','/api/setting/foto-cover',t,{'semester_id':s,'sekolah_id':sek,'foto_rapor':1})
    for u in ditolak:
        for label,sem in SEM:
            st,d=f(tok[u],sem,A['sek']); cek(f'{u} foto-cover (semester {label}) 403',st==403,st)
    for label,sem in SEM:
        st,d=f(tok['admin'],sem,A['sek']); cek(f'admin foto-cover (semester {label}) 200',st==200,(st,str(d)[:120]))
    st,d=f(tok['admin'],AKTIF,Bs['sek']); cek('admin foto-cover sekolah lain 403',st==403,st)
    sql("delete from settings where key='foto_rapor'")

if area=='rombel':
    R='11111111-1111-1111-1111-111111111111'; R2='22222222-2222-2222-2222-222222222222'; AR='33333333-3333-3333-3333-333333333333'
    sql(f"delete from anggota_rombel where anggota_rombel_id='{AR}'; delete from rombongan_belajar where rombongan_belajar_id in ('{R}','{R2}')")
    for rid,j in ((R,16),(R2,16)):
        sql(f"insert into rombongan_belajar(rombongan_belajar_id,sekolah_id,semester_id,kurikulum_id,nama,guru_id,tingkat,jenis_rombel,rombel_id_dapodik,last_sync) values ('{rid}','{A['sek']}','{AKTIF}',900,'Pilihan uji','{A['guru']}',12,{j},'{rid}',now())")
    sql(f"insert into anggota_rombel(anggota_rombel_id,sekolah_id,semester_id,rombongan_belajar_id,peserta_didik_id,anggota_rombel_id_dapodik,last_sync) values ('{AR}','{A['sek']}','{AKTIF}','{R2}','{A['pd']}','{AR}',now())")
    ada=lambda t,k,v: sql(f"select count(*) from {t} where {k}='{v}' and deleted_at is null")=='1'
    pulih=lambda t,k,v: sql(f"update {t} set deleted_at=null where {k}='{v}'")
    def hapus(t,s): return req('POST','/api/referensi/rombongan-belajar/hapus',t,{'semester_id':s,'rombongan_belajar_id':R})[0]
    def keluar(t,s): return req('POST','/api/referensi/rombongan-belajar/hapus-anggota-rombel',t,{'data':'rombel','semester_id':s,'anggota_rombel_id':AR})[0]
    for u in ditolak:
        for label,sem in SEM:
            pulih('rombongan_belajar','rombongan_belajar_id',R); st=hapus(tok[u],sem)
            cek(f'{u} hapus rombel (semester {label}) 403',st==403 and ada('rombongan_belajar','rombongan_belajar_id',R),st)
            if u in ('waka','tu'): continue
            pulih('anggota_rombel','anggota_rombel_id',AR); st=keluar(tok[u],sem)
            cek(f'{u} keluarkan anggota (semester {label}) 403',st==403 and ada('anggota_rombel','anggota_rombel_id',AR),st)
    for label,sem in SEM:
        pulih('rombongan_belajar','rombongan_belajar_id',R); st=hapus(tok['admin'],sem); cek(f'admin hapus rombel (semester {label}) 200',st==200,st)
        for u in ('admin','waka','tu'):
            pulih('anggota_rombel','anggota_rombel_id',AR); st=keluar(tok[u],sem); cek(f'{u} keluarkan anggota (semester {label}) 200',st==200 and not ada('anggota_rombel','anggota_rombel_id',AR),st)
    sql(f"delete from anggota_rombel where anggota_rombel_id='{AR}'; delete from rombongan_belajar where rombongan_belajar_id in ('{R}','{R2}')")

if area=='pd':
    def setel(t,s,sek): return req('POST','/api/referensi/pd/foto-setelan',t,{'semester_id':s,'sekolah_id':sek,'tampil_di_rapor':False})[0]
    def unggah(t,s,sek): return req('POST','/api/referensi/pd/upload-foto',t,{'semester_id':s,'sekolah_id':sek},files={'zip_file':('a.zip',zipbytes)})[0]
    for u in ditolak:
        for label,sem in SEM:
            st=setel(tok[u],sem,A['sek']); cek(f'{u} setelan foto (semester {label}) 403',st==403,st)
            st=unggah(tok[u],sem,A['sek']); cek(f'{u} unggah foto (semester {label}) 403',st==403,st)
    for label,sem in SEM:
        st=setel(tok['admin'],sem,A['sek']); cek(f'admin setelan foto (semester {label}) 200',st==200,st)
        st=unggah(tok['admin'],sem,A['sek']); cek(f'admin unggah foto (semester {label}) tidak 403',st in(200,422),st)
    cek('admin setelan foto sekolah lain 403',setel(tok['admin'],AKTIF,Bs['sek'])==403)
    sql("delete from settings where key='foto_rapor'")

if area=='ttd':
    lain=A['guru']
    for u in ['bekas','guru','tu','siswa','waka']:
        for label,sem in SEM:
            st=req('GET',f'/api/ttd-guru/semua?semester_id={sem}',tok[u])[0]; cek(f'{u} ttd semua (semester {label}) 403',st==403,st)
            st=req('POST','/api/ttd-guru/hapus',tok[u],{'guru_id':lain,'semester_id':sem})[0]; cek(f'{u} hapus ttd guru lain (semester {label}) 403',st==403,st)
    st=req('GET','/api/ttd-guru',tok['wali'])[0]; cek('wali ttd sendiri 200',st==200,st)
    for label,sem in SEM:
        st=req('GET',f'/api/ttd-guru/semua?semester_id={sem}',tok['admin'])[0]; cek(f'admin ttd semua (semester {label}) 200',st==200,st)
        st=req('GET',f'/api/ttd-guru?guru_id={lain}&semester_id={sem}',tok['admin'])[0]; cek(f'admin ttd guru lain (semester {label}) 200',st==200,st)

if area in('setting','prakerin','dashboard'):
    tok['adminB']=login('adminB',AKTIF)

if area=='setting':
    def baris(k,sek): return sql(f"select count(*) from settings where key='{k}' and sekolah_id"+(f"='{sek}'" if sek else " is null"))
    def isi(k,sek,v='asal'):
        w=f"='{sek}'" if sek else " is null"; s=f"'{sek}'" if sek else 'null'
        sql(f"delete from settings where key='{k}' and sekolah_id{w}; insert into settings(key,value,sekolah_id) values ('{k}','{v}',{s})")
    def nilai_jabatan(): return sql(f"select value from settings where key='jabatan' and sekolah_id='{A['sek']}' and semester_id='{AKTIF}'")
    def ubah(t,sek,sem,jab): return req('POST','/api/setting/update',t,{'sekolah_id':sek,'semester_id':AKTIF,'semester_aktif':sem,'zona':'Asia/Jakarta','jabatan':jab,'kepala_sekolah':A['guru']})
    def reset(t,k,sek=None,sem=AKTIF):
        b={'data':k,'semester_id':sem}
        if sek: b['sekolah_id']=sek
        return req('POST','/api/setting/reset-setting',t,b)[0]
    sql(f"delete from settings where key='jabatan' and sekolah_id='{A['sek']}'")
    ubah(tok['admin'],A['sek'],AKTIF,'Kepala Sekolah')
    for u in ditolak+['adminB']:
        for label,sem in SEM:
            st,d=ubah(tok[u],A['sek'],sem,'DIBAJAK')
            n=sql(f"select count(*) from settings where key='jabatan' and value='DIBAJAK'")
            cek(f'{u} setting/update (semester {label}) 403, tidak berubah',st==403 and n=='0',(st,n))
            sql("delete from settings where value='DIBAJAK'")
    for u in ditolak+['adminB']:
        isi('logo_dinas',A['sek']); isi('bg_login',None)
        st=reset(tok[u],'logo_dinas',A['sek']); cek(f'{u} reset-setting milik sekolah A 403, tetap ada',st==403 and baris('logo_dinas',A['sek'])=='1',(st,baris('logo_dinas',A['sek'])))
        isi('logo_dinas',A['sek'])
        if u!='adminB':
            st=reset(tok[u],'logo_dinas'); cek(f'{u} reset-setting tanpa sekolah_id 403',st==403 and baris('logo_dinas',A['sek'])=='1',st)
            st=reset(tok[u],'bg_login'); cek(f'{u} reset-setting bg_login 403',st==403 and baris('bg_login',None)=='1',st)
    isi('logo_dinas',A['sek']); isi('logo_dinas',Bs['sek'])
    st=reset(tok['adminB'],'logo_dinas'); cek('adminB reset tanpa sekolah_id: sekolah A aman',st==200 and baris('logo_dinas',A['sek'])=='1' and baris('logo_dinas',Bs['sek'])=='0',(st,baris('logo_dinas',A['sek'])))
    for label,sem in SEM:
        st,d=ubah(tok['admin'],A['sek'],AKTIF,'Plt. '+label); cek(f'admin setting/update ({label}) 200',st==200 and nilai_jabatan()=='Plt. '+label,(st,str(d)[:150]))
        isi('logo_dinas',A['sek']); st=reset(tok['admin'],'logo_dinas',A['sek'],sem); cek(f'admin reset logo_dinas ({label}) 200',st==200 and baris('logo_dinas',A['sek'])=='0',st)
        isi('bg_login',None); st=reset(tok['admin'],'bg_login',None,sem); cek(f'admin reset bg_login ({label}) 200',st==200 and baris('bg_login',None)=='0',st)
    sql("delete from settings where key in ('logo_dinas','bg_login','jabatan','zona')")

if area=='prakerin':
    AKT='44444444-4444-4444-4444-444444444444'; ANG='55555555-5555-5555-5555-555555555555'
    sql(f"delete from anggota_akt_pd where anggota_akt_pd_id='{ANG}'; delete from akt_pd where akt_pd_id='{AKT}'")
    sql(f"insert into akt_pd(akt_pd_id,akt_pd_id_dapodik,sekolah_id,mou_id,id_jns_akt_pd,judul_akt_pd,sk_tugas,a_komunal,last_sync) values ('{AKT}','{AKT}','{A['sek']}','{AKT}',1,'PKL uji','SK',0,now())")
    sql(f"insert into anggota_akt_pd(anggota_akt_pd_id,id_ang_akt_pd,sekolah_id,akt_pd_id,peserta_didik_id,nm_pd,nipd,last_sync) values ('{ANG}','{ANG}','{A['sek']}','{AKT}','{A['pd']}','Siswa A','1A',now())")
    ada=lambda: sql(f"select count(*) from anggota_akt_pd where anggota_akt_pd_id='{ANG}' and deleted_at is null")=='1'
    pulih=lambda: sql(f"update anggota_akt_pd set deleted_at=null where anggota_akt_pd_id='{ANG}'")
    def keluar(t,s): return req('POST','/api/referensi/rombongan-belajar/hapus-anggota-rombel',t,{'data':'prakerin','semester_id':s,'anggota_rombel_id':ANG})
    for u in ['bekas','guru','wali','siswa','adminB']:
        for label,sem in SEM:
            pulih(); st,d=keluar(tok[u],sem); want=404 if u=='adminB' else 403
            cek(f'{u} hapus prakerin (semester {label}) {want}, tetap ada',st==want and ada(),(st,str(d)[:100],ada()))
    for u in ['admin','waka','tu']:
        for label,sem in SEM:
            pulih(); st,d=keluar(tok[u],sem); cek(f'{u} hapus prakerin (semester {label}) 200',st==200 and d['color']=='success' and not ada(),(st,str(d)[:100]))
    sql(f"delete from anggota_akt_pd where anggota_akt_pd_id='{ANG}'; delete from akt_pd where akt_pd_id='{AKT}'")

if area=='dashboard':
    NAMA={'aktif':'2022/2023 Ganjil','lalu':'2021/2022 Genap'}
    def dash(t,label,sek,sem): return req('POST','/api/dashboard',t,{'periode_aktif':NAMA[label],'sekolah_id':sek,'semester_id':sem})
    adm=lambda d: isinstance(d,dict) and 'rekap' in d
    for u in ['bekas','waka','guru','wali','siswa']:
        for label,sem in SEM:
            st,d=dash(tok[u],label,A['sek'],sem); cek(f'{u} dashboard (periode {label}) bukan tampilan Admin',not adm(d),(st,str(d)[:80]))
    for u,k in [('admin',A),('tu',A),('adminB',Bs)]:
        for label,sem in SEM:
            st,d=dash(tok[u],label,k['sek'],sem); cek(f'{u} dashboard (periode {label}) tampilan Admin',st==200 and adm(d),(st,str(d)[:80]))
    for u,asing,milik in [('admin',Bs,A),('tu',Bs,A),('adminB',A,Bs)]:
        st,d=dash(tok[u],'aktif',asing['sek'],AKTIF); cek(f'{u} dashboard sekolah lain: data sekolah sendiri',adm(d) and d['sekolah']['sekolah_id']==milik['sek'],(st,d.get('sekolah',{}).get('nama') if adm(d) else str(d)[:80]))
total()
