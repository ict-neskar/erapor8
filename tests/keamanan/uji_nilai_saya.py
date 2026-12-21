"""Portal peserta didik: siswa melihat & mencocokkan nilainya sendiri di semester aktif maupun lama, tidak pernah milik siswa lain;
banding & usulan biodata hanya ditanggapi wali kelasnya atau admin; data teman sekelas dibatasi.
Angka dicocokkan dengan isian di database; aturan yang diuji sama dengan rapor cetak (mapel seagama, mapel induk, mapel pilihan)."""
from data_walas import *

siapkan()
# Semester 2025/2026 (rapor PPA Revisi) dan semester lalu 20212, keduanya tidak aktif; akun siswa tidak punya role di sana.
BARU='20251'
sql("insert into ref.tahun_ajaran(tahun_ajaran_id,nama,periode_aktif,tanggal_mulai,tanggal_selesai,created_at,updated_at,last_sync) select 2025,'2025/2026',0,'2025-07-01','2025-12-31',now(),now(),now() where not exists (select 1 from ref.tahun_ajaran where tahun_ajaran_id=2025)")
sql("insert into ref.semester(semester_id,tahun_ajaran_id,nama,semester,periode_aktif,tanggal_mulai,tanggal_selesai,created_at,updated_at,last_sync) select '20251',2025,'2025/2026 Ganjil',1,0,'2025-07-01','2025-12-31',now(),now(),now() where not exists (select 1 from ref.semester where semester_id='20251')")
RN,AN,ANX=uid('c',31),uid('b',31),uid('b',32)      # rombel semester baru: siswa ini dan siswa lain
RP,AP=uid('c',32),uid('b',33)                      # rombel matpil semester baru
AL=uid('b',34)                                     # siswa ini di rombel semester lalu (RL)
KEL=901
MTK,ISLAM,KRISTEN,SUB,PIL=[uid('e',n) for n in range(1,6)]
MTKL,MTKA,PILA=uid('e',6),uid('e',7),uid('e',8)
SEMUA="','".join([MTK,ISLAM,KRISTEN,SUB,PIL,MTKL,MTKA,PILA])
def bersih3():
    sql(f"delete from nilai_akhir where pembelajaran_id in ('{SEMUA}'); delete from deskripsi_mata_pelajaran where pembelajaran_id in ('{SEMUA}'); delete from pembelajaran where pembelajaran_id in ('{SEMUA}'); delete from absensi where anggota_rombel_id='{AN}'; delete from catatan_wali where anggota_rombel_id='{AN}'; delete from anggota_rombel where anggota_rombel_id in ('{AN}','{ANX}','{AP}','{AL}'); delete from rombongan_belajar where rombongan_belajar_id in ('{RN}','{RP}'); delete from ref.kelompok where kelompok_id={KEL}; delete from ref.mata_pelajaran where mata_pelajaran_id in (990001,990002)")
bersih3()
sql(f"insert into ref.kelompok(kelompok_id,nama_kelompok,kurikulum,last_sync) values ({KEL},'Kelompok Uji',2022,now())")
for i,n in [(990001,'Matematika Uji'),(990002,'Pilihan Uji'),(100011070,'Pendidikan Agama Islam dan Budi Pekerti'),(100012050,'Pendidikan Agama Kristen dan Budi Pekerti')]:
    sql(f"insert into ref.mata_pelajaran(mata_pelajaran_id,nama,pilihan_sekolah,pilihan_buku,pilihan_kepengawasan,pilihan_evaluasi,last_sync) values ({i},'{n}',0,0,0,0,now()) on conflict do nothing")
for r,jenis in [(RN,1),(RP,16)]:
    sql(f"insert into rombongan_belajar(rombongan_belajar_id,sekolah_id,semester_id,kurikulum_id,nama,guru_id,tingkat,jenis_rombel,rombel_id_dapodik,last_sync) values ('{r}','{A['sek']}','{BARU}',900,'XII Baru {jenis}','{A['guru']}',12,{jenis},'{r}',now())")
for a,sem,r,pd in [(AN,BARU,RN,PD1),(ANX,BARU,RN,PD2),(AP,BARU,RP,PD1),(AL,LALU,RL,PD1)]:
    sql(f"insert into anggota_rombel(anggota_rombel_id,sekolah_id,semester_id,rombongan_belajar_id,peserta_didik_id,anggota_rombel_id_dapodik,last_sync) values ('{a}','{A['sek']}','{sem}','{r}','{pd}','{a}',now())")
def mapel(p,r,sem,mp,nama,urut,induk='null'):
    sql(f"insert into pembelajaran(pembelajaran_id,sekolah_id,semester_id,rombongan_belajar_id,mata_pelajaran_id,nama_mata_pelajaran,kelompok_id,no_urut,induk_pembelajaran_id,last_sync) values ('{p}','{A['sek']}','{sem}','{r}',{mp},'{nama}',{KEL},{urut},{induk},now())")
mapel(ISLAM,RN,BARU,100011070,'PAI',1); mapel(KRISTEN,RN,BARU,100012050,'PAK',2); mapel(MTK,RN,BARU,990001,'Matematika',3)
mapel(SUB,RN,BARU,990001,'Submapel',4,f"'{MTK}'"); mapel(PIL,RP,BARU,990002,'Pilihan',5)
mapel(MTKL,RL,LALU,990001,'Matematika Lama',1); mapel(MTKA,A['rombel'],AKTIF,990001,'Matematika Aktif',1); mapel(PILA,RM,AKTIF,990002,'Pilihan Aktif',0)
def nilai(p,a,n,k=4): sql(f"insert into nilai_akhir(nilai_akhir_id,sekolah_id,pembelajaran_id,anggota_rombel_id,kompetensi_id,nilai,last_sync) values (gen_random_uuid(),'{A['sek']}','{p}','{a}',{k},{n},now())")
nilai(MTK,ANX,11); nilai(MTK,AN,87); nilai(MTK,AN,55,1); nilai(ISLAM,AN,91); nilai(SUB,AN,66); nilai(PIL,AP,78); nilai(MTKL,AL,73); nilai(MTKA,AR1,82); nilai(PILA,ARM,84)
for a,isi,asal in [(ANX,'Capaian siswa lain',0),(AN,'Bukan untuk rapor',1),(AN,'Capaian saya',0)]:
    sql(f"insert into deskripsi_mata_pelajaran(deskripsi_mata_pelajaran_id,sekolah_id,anggota_rombel_id,pembelajaran_id,deskripsi_pengetahuan,asal,last_sync) values (gen_random_uuid(),'{A['sek']}','{a}','{MTK}','{isi}',{asal},now())")
sql(f"insert into absensi(absensi_id,sekolah_id,anggota_rombel_id,sakit,izin,alpa,last_sync) values (gen_random_uuid(),'{A['sek']}','{AN}',2,1,0,now())")
for t,isi in [('kokurikuler','Koku saya'),('catatan_walas','Catatan saya')]:
    sql(f"insert into catatan_wali(catatan_wali_id,sekolah_id,anggota_rombel_id,uraian_deskripsi,type,last_sync) values (gen_random_uuid(),'{A['sek']}','{AN}','{isi}','{t}',now())")

T=tok['siswa']
def rapor(sem,t=T): return req('GET',f'/api/siswa/nilai/{sem}',t)
def angka(d): return {m['nama']:m['nilai'] for k in d['kelompok'] for m in k['mapel']}
print('--- Siswa: semua semesternya')
st,d=req('GET','/api/siswa/nilai',T)
cek('daftar semester terbaru dulu, tanpa rombel matpil',st==200 and [s['semester_id'] for s in d['semester']]==[BARU,AKTIF,LALU],(st,str(d)[:300]))
cek('tanda semester aktif',st==200 and [s['aktif'] for s in d['semester']]==[False,True,False],str(d)[:300])
st,d=rapor(BARU); s=json.dumps(d)
cek('semester baru: nilai sendiri, seagama, tanpa submapel',st==200 and angka(d)=={'PAI':91,'Matematika':87,'Pilihan':78},(st,s[:300]))
cek('semester baru: capaian sendiri',st==200 and [m['deskripsi'] for k in d['kelompok'] for m in k['mapel'] if m['nama']=='Matematika']==[['Capaian saya']],s[:300])
cek('semester baru: ketidakhadiran, kokurikuler, catatan',st==200 and d['ketidakhadiran']=={'sakit':2,'izin':1,'alpa':0} and d['kokurikuler']=='Koku saya' and d['catatan_walas']=='Catatan saya',s[-400:])
cek('jawaban tidak memuat data siswa lain','siswa lain' not in s.lower() and PD2 not in s and ANX not in s,s[:300])
st,d=rapor(AKTIF); cek('semester aktif: mapel kelas lalu mapel pilihan',st==200 and d['aktif'] and list(angka(d).items())==[('Matematika Aktif',82),('Pilihan Aktif',84)],(st,str(d)[:300]))
st,d=rapor(LALU); cek('semester lama (tanpa role di semester itu)',st==200 and angka(d)=={'Matematika Lama':73},(st,str(d)[:300]))
sql(f"delete from nilai_akhir where pembelajaran_id='{MTKL}'")
st,d=rapor(LALU); cek('nilai kosong = null',st==200 and angka(d)=={'Matematika Lama':None},(st,str(d)[:300]))
st,d=req('GET',f'/api/siswa/nilai/{BARU}?peserta_didik_id={PD2}&sekolah_id={Bs["sek"]}',T); cek('peserta_didik_id kiriman diabaikan',st==200 and angka(d).get('Matematika')==87,(st,str(d)[:200]))
st,d=rapor('20241'); cek('semester tanpa kelas 404',st==404,(st,str(d)[:100]))
st,d=req('GET','/api/siswa/nilai/abc',T); cek('semester bukan 5 angka 404',st==404,(st,str(d)[:100]))
for m in ['POST','PUT','DELETE']:
    st,d=req(m,f'/api/siswa/nilai/{BARU}',T,{}); cek(f'{m} ditolak 405',st==405,(st,str(d)[:100]))

print('--- Menu')
def kemampuan(sem):
    ab=req('POST','/api/auth/login',body={'email':'siswa@uji.test','password':PW,'semester_id':sem})[1]['userAbility']
    return {x['subject'] for x in (ab.values() if isinstance(ab,dict) else ab)}
cek('siswa dapat menu di semester aktif','Nilai_Saya' in abil['siswa'],abil['siswa'])
cek('siswa dapat menu saat login ke semester lama','Nilai_Saya' in kemampuan(LALU))
cek('siswa tidak dapat menu pengelola',not abil['siswa']&{'Administrator','Transkrip_Nilai','Cetak_Rapor_Kelas','Guru','Ref_Siswa'},abil['siswa'])
for u in ['admin','waka','guru','wali','tu']:
    cek(f'{u} menu tanggapan',('Tanggapan_Siswa' in abil[u])==(u in ('admin','wali')),abil[u])
    cek(f'{u} tanpa menu','Nilai_Saya' not in abil[u],abil[u])
    for p in ['/api/siswa/nilai',f'/api/siswa/nilai/{BARU}']:
        st,d=req('GET',p,tok[u]); cek(f'{u} {p} 403',st==403,(st,str(d)[:100]))
for p in ['/api/siswa/nilai',f'/api/siswa/nilai/{BARU}']:
    st,d=req('GET',p); cek(f'tanpa login {p} 401',st==401,(st,str(d)[:100]))

print('--- Cocokkan nilai dengan rapor fisik')
import struct, zlib, os
def png(w=40,h=30):
    c=lambda t,d: struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+c(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+c(b'IDAT',zlib.compress((b'\0'+b'\xc8'*w*3)*h))+c(b'IEND',b'')
def baris(d): return {m['nama']:m for k in d['kelompok'] for m in k['mapel']}
def status(sem=BARU): return {n:m['status'] for n,m in baris(rapor(sem)[1]).items()}
def sesuai(isi,sem=BARU,t=T): return req('POST',f'/api/siswa/nilai/{sem}/sesuai',t,{'nilai':isi})
def banding(p,n,sem=BARU,t=T,foto=png(),nama='r.png',ket='halaman 2'):
    return req('POST',f'/api/siswa/nilai/{sem}/banding',t,{'pembelajaran_id':p,'nilai_fisik':n,'keterangan':ket},files={'foto':(nama,foto)} if foto is not None else {'x':('x',b'')})
bersih_portal="delete from validasi_nilai; delete from banding_nilai; delete from usulan_biodata; delete from privasi_siswa"
sql(bersih_portal)
cek('awal: semua belum dicek',set(status().values())=={'belum'},status())
st,d=sesuai({MTK:87}); cek('tandai sesuai',st==200 and baris(d)['Matematika']['status']=='sesuai' and (d['dicek'],d['total'])==(1,3),(st,str(d)[:200]))
st,d=sesuai({ISLAM:90}); cek('angka basi ditolak 409',st==409 and status()['PAI']=='belum',(st,str(d)[:100]))
for n,p in [('mapel agama lain',KRISTEN),('submapel',SUB),('mapel semester lain',MTKA)]:
    st,d=sesuai({p:66}); cek(f'sesuai {n} 422',st==422,(st,str(d)[:100]))
sql(f"update nilai_akhir set nilai=88 where pembelajaran_id='{MTK}' and anggota_rombel_id='{AN}' and kompetensi_id=4")
cek('nilai diubah guru: harus dicek lagi',status()['Matematika']=='belum',status())
sesuai({MTK:88}); st,d=req('POST',f'/api/siswa/nilai/{BARU}/batal',T,{'pembelajaran_id':MTK}); cek('batal sesuai',st==200 and baris(d)['Matematika']['status']=='belum',st)
for n,kw in [('tanpa foto',dict(foto=None)),('bukan gambar',dict(foto=b'<?php echo 1;',nama='a.jpg')),('html',dict(foto=b'<html>',nama='a.html'))]:
    st,d=banding(MTK,90,**kw); cek(f'banding {n} 422',st==422,(st,str(d)[:100]))
for n in [88,101,-1,'x']:
    st,d=banding(MTK,n); cek(f'banding nilai {n} 422',st==422,(st,str(d)[:100]))
st,d=banding(MTKA,90); cek('banding mapel semester lain 422',st==422,st)
cek('belum ada foto tersimpan',not os.path.isdir(os.environ['LARAVEL_STORAGE_PATH']+'/app/private/banding-nilai'))
sesuai({MTK:88}); st,d=banding(MTK,90); cek('banding terkirim',st==200 and baris(d)['Matematika']['status']=='banding',(st,str(d)[:200]))
st,d=banding(MTK,91); cek('banding ganda 422',st==422,(st,str(d)[:100]))
st,d=sesuai({MTK:88}); cek('sesuai saat banding berjalan 422',st==422,st)
st,d=banding(MTKL,70,sem=LALU); cek('banding semester lama, nilai kosong',st==200 and baris(d)['Matematika Lama']['status']=='banding',(st,str(d)[:200]))
st,d=req('GET','/api/siswa/banding',T); cek('riwayat banding',st==200 and len(d['banding'])==2 and {b['mapel'] for b in d['banding']}=={'Matematika','Matematika Lama'},(st,str(d)[:200]))
idb={b['mapel']:b['banding_nilai_id'] for b in d['banding']}
st,c,ct=req('GET',f"/api/siswa/banding/{idb['Matematika']}/foto",T,raw=True); cek('foto dibuka pemilik, sudah jadi JPEG',st==200 and c[:2]==b'\xff\xd8' and 'jpeg' in ct,(st,ct))
f=sql(f"select foto from banding_nilai where banding_nilai_id='{idb['Matematika']}'")
for url in ['/storage/'+f,'/storage/app/private/'+f]:
    st,c,ct=req('GET',url,raw=True); cek(f'foto tidak bisa dibuka lewat {url.split("/")[1]}/..',c[:2]!=b'\xff\xd8',st)

print('--- Tanggapan wali kelas')
def daftar(u,s='proses'): return req('GET',f'/api/tanggapan-siswa?status={s}',tok[u])
def jawab(u,jenis,i,**isi): return req('POST',f'/api/tanggapan-siswa/{jenis}/{i}',tok[u],isi)
i=idb['Matematika']
for u in ['guru','tu','waka','siswa','bekas']:
    cek(f'{u} daftar 403',daftar(u)[0]==403,daftar(u)[0])
    cek(f'{u} foto 403',req('GET',f'/api/tanggapan-siswa/banding/{i}/foto',tok[u],raw=True)[0]==403)
    cek(f'{u} menyetujui 403',jawab(u,'banding',i,setuju=True)[0]==403)
cek('admin sekolah lain tidak melihat',daftar('adminB')[1]['banding']==[] and jawab('adminB','banding',i,setuju=True)[0]==404)
st,d=daftar('wali'); cek('wali melihat siswanya, termasuk semester lama',st==200 and {b['mapel'] for b in d['banding']}=={'Matematika','Matematika Lama'} and d['banding'][0]['nilai_sekarang']==88,(st,str(d)[:300]))
gw=sql(f"select guru_id from rombongan_belajar where rombongan_belajar_id='{A['rombel']}'")
sql(f"update rombongan_belajar set guru_id='{G['lain']}' where rombongan_belajar_id='{A['rombel']}'")
cek('wali kelas lain tidak melihat',daftar('wali')[1]['banding']==[] and jawab('wali','banding',i,setuju=True)[0]==404 and req('GET',f'/api/tanggapan-siswa/banding/{i}/foto',tok['wali'],raw=True)[0]==404)
sql(f"update rombongan_belajar set guru_id='{gw}' where rombongan_belajar_id='{A['rombel']}'")
cek('foto dibuka wali',req('GET',f'/api/tanggapan-siswa/banding/{i}/foto',tok['wali'],raw=True)[0]==200)
st,d=jawab('wali','banding',i,setuju=False); cek('tolak tanpa alasan 422',st==422,(st,d))
st,d=jawab('wali','banding',i,setuju=True,tanggapan='Benar'); cek('setujui',st==200,(st,d))
st,d=jawab('wali','banding',i,setuju=False,tanggapan='x'); cek('tanggapan kedua 409',st==409,(st,d))
cek('setuju tidak mengubah nilai',baris(rapor(BARU)[1])['Matematika']['nilai']==88 and status()['Matematika']=='perbaikan',status())
sql(f"update nilai_akhir set nilai=90 where pembelajaran_id='{MTK}' and anggota_rombel_id='{AN}' and kompetensi_id=4")
cek('setelah guru memperbaiki: sesuai',status()['Matematika']=='sesuai',status())
jawab('admin','banding',idb['Matematika Lama'],setuju=False,tanggapan='Rapor lain'); cek('ditolak admin, boleh diajukan lagi',status(LALU)['Matematika Lama']=='ditolak' and banding(MTKL,71,sem=LALU)[0]==200,status(LALU))
st,d=daftar('wali','selesai'); cek('riwayat tanggapan',st==200 and len(d['banding'])==2,(st,str(d)[:200]))

print('--- Biodata')
kolom=lambda k: sql(f"select {k} from peserta_didik where peserta_didik_id='{PD1}'")
sql("insert into ref.pekerjaan(pekerjaan_id,nama,last_sync) values (1,'Tidak bekerja',now()),(5,'Petani',now()) on conflict do nothing")
awal={k:kolom(f"coalesce({k}::text,'')") for k in ['nama','nisn','alamat','no_hp','email','kerja_ayah','status','anak_ke']}
akun_awal=sql("select email from users where email='siswa@uji.test'")
sql(f"update peserta_didik set nik='3215000000000003' where peserta_didik_id='{PD1}'")
st,d=req('GET','/api/siswa/biodata',T); cek('biodata sendiri, NIK disamarkan',st==200 and '3215000000000003' not in json.dumps(d) and '0003' in json.dumps(d),(st,str(d)[:200]))
def usul(**isi): return req('POST','/api/siswa/biodata',T,isi)
st,d=usul(alamat='Jl. Uji 1',no_hp='0812 0000 0001',kerja_ayah=5,nama='DIRETAS',nisn='1',nama_ibu='X',peserta_didik_id=PD2,active=0)
cek('usulan terkirim, kolom terkunci dibuang',st==200 and set(d['usulan']['perubahan'])=={'alamat','no_hp','kerja_ayah'},(st,str(d)[-400:]))
cek('belum tercatat sebelum disetujui',kolom("coalesce(alamat,'')")==awal['alamat'] and kolom('nama')==awal['nama'])
for n,isi in [('email salah',{'email':'x'}),('kode pos',{'kode_pos':'12'}),('pekerjaan tidak dikenal',{'kerja_ayah':9999}),('status',{'status':'Raja'}),('alamat kosong',{'alamat':''}),('hp huruf',{'no_hp':'abc'})]:
    st,d=usul(**isi); cek(f'usulan {n} 422',st==422,(st,str(d)[:120]))
st,d=daftar('wali'); u=d['biodata'][0]; cek('wali melihat lama dan baru',st==200 and len(d['biodata'])==1 and {'Petani'}<={p['baru'] for p in u['perubahan']},str(d)[:300])
st,d=usul(alamat='Jl. Uji 2',no_hp='081200000001'); st,d=jawab('wali','biodata',u['id'],setuju=True,versi=u['versi']); cek('isi berubah setelah dibaca wali 409',st==409 and kolom("coalesce(alamat,'')")==awal['alamat'],(st,d))
for x in ['guru','tu','waka','siswa']: cek(f'{x} menyetujui biodata 403',jawab(x,'biodata',u['id'],setuju=True,versi='x')[0]==403)
u=daftar('wali')[1]['biodata'][0]; st,d=jawab('wali','biodata',u['id'],setuju=True,versi=u['versi'])
cek('disetujui lalu tercatat',st==200 and kolom('alamat')=='Jl. Uji 2' and kolom('no_hp')=='081200000001' and kolom('nama')==awal['nama'],(st,d))
sql(f"update peserta_didik set email='lain@uji.test' where peserta_didik_id='{PD2}'")
st,d=usul(email='lain@uji.test'); cek('email siswa lain 422',st==422,(st,d))
usul(email='pribadi@uji.test'); u=daftar('wali')[1]['biodata'][0]; jawab('wali','biodata',u['id'],setuju=True,versi=u['versi'])
cek('email pribadi tidak mengubah email login',kolom('email')=='pribadi@uji.test' and sql("select count(*) from users where email='siswa@uji.test'")=='1')
usul(alamat='Jl. Uji 3'); st,d=usul(alamat='Jl. Uji 2'); cek('dikembalikan: usulan hilang',daftar('wali')[1]['biodata']==[],(st,str(d)[-200:]))

print('--- Teman sekelas')
sql(f"update anggota_rombel set rombongan_belajar_id='{A['rombel']}' where anggota_rombel_id='{AR2}'; update peserta_didik set no_hp='089999999999', nik='3215111111111111', alamat='Alamat Rahasia' where peserta_didik_id='{PD2}'")
st,d=req('GET','/api/siswa/teman',T); s=json.dumps(d); lain=[t for t in d['teman'] if t['nama']=='SISWA LAIN']
cek('hanya kolom yang boleh',st==200 and len(lain)==1 and set(lain[0])=={'nama','saya','ekskul','no_hp'},(st,s[:300]))
cek('tanpa data pribadi',not any(x in s for x in ['089999999999','3215111111111111','Alamat Rahasia',PD2,'lain@uji.test','2006-01-01','0011111111']),s[:300])
sql(f"insert into privasi_siswa(peserta_didik_id,bagikan_hp) values ('{PD2}',true)")
cek('HP tampil bila diizinkan','089999999999' in json.dumps(req('GET','/api/siswa/teman',T)[1]))
st,d=req('POST','/api/siswa/bagikan-hp',T,{'bagikan_hp':True,'peserta_didik_id':PD2}); cek('izin HP sendiri',st==200 and sql(f"select bagikan_hp from privasi_siswa where peserta_didik_id='{PD1}'")=='t',(st,d))
st,d=req('GET','/api/siswa/beranda',T); cek('beranda',st==200 and [x['semester_id'] for x in d['semester']]==[LALU,AKTIF,BARU] and d['semester'][2]['rata']==86.3 and d['siswa']['nama']==awal['nama'].upper(),(st,str(d)[:500]))

print('--- Akun siswa tidak bisa lewat jalur pegawai')
for m,p,b in [('GET',f'/api/referensi/pd/detil/{PD2}',None),('GET',f'/api/referensi/pd/detil/{PD1}',None),('GET',f"/api/referensi/pd?sekolah_id={A['sek']}&semester_id={AKTIF}&periode_aktif=1",None),('POST','/api/referensi/pd/update',{'peserta_didik_id':PD1,'email':'z@uji.test'})]:
    st,d=req(m,p,T,b); cek(f'siswa {m} {p.split("?")[0][:27]} 403',st==403,(st,str(d)[:100]))
st,d=req('GET',f'/api/referensi/pd/detil/{PD2}',tok['wali']); cek('pegawai tetap bisa',st==200,st)
for u in ['admin','wali','guru']:
    for m,p in [('GET','beranda'),('GET','biodata'),('POST','biodata'),('GET','teman'),('GET','banding'),('POST','bagikan-hp')]:
        st,d=req(m,f'/api/siswa/{p}',tok[u],{} if m=='POST' else None); cek(f'{u} {m} siswa/{p} 403',st==403,st)
sql(bersih_portal)
sql(f"update peserta_didik set nik=null,alamat=nullif('{awal['alamat']}',''),no_hp=nullif('{awal['no_hp']}',''),email=nullif('{awal['email']}','') where peserta_didik_id='{PD1}'")
bersih3(); bersih()
sql("delete from ref.semester where semester_id='20251'; delete from ref.tahun_ajaran where tahun_ajaran_id=2025")
total()
