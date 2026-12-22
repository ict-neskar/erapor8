"""Masuk sebagai siswa: Admin, Waka Kurikulum & Tata Usaha periode aktif untuk semua kelas sekolahnya; wali kelas hanya untuk
kelas yang ia walikan, sekarang maupun dulu. Guru lain, siswa, bekas pejabat, dan sekolah lain ditolak."""
from data_walas import *

siapkan()
# PD2 (kelas guru lain) dan PDL (kelas semester lalu, wali: bekas) diberi akun; data_walas tidak membuatnya
sql("delete from users where email in ('siswa2@uji.test','siswalalu@uji.test')")
for pd,email in [(PD2,'siswa2'),(PDL,'siswalalu')]:
    sql(f"insert into users(user_id,name,email,password,sekolah_id,peserta_didik_id,created_at,updated_at,last_sync) select gen_random_uuid(),'{email}','{email}@uji.test',password,sekolah_id,'{pd}',now(),now(),now() from users where email='siswa@uji.test'")
def daftar(u): return req('GET','/api/masuk-siswa',tok[u])
def rombel(u,sem): return req('GET',f'/api/masuk-siswa/rombel?semester_id={sem}',tok[u])
def siswa(u,r): return req('GET',f'/api/masuk-siswa/siswa?rombongan_belajar_id={r}',tok[u])
def masuk(u,pd,sem=AKTIF): return req('POST','/api/masuk-siswa',tok[u],{'peserta_didik_id':pd,'semester_id':sem})
def ids(d,k): return {x[k] for x in d} if isinstance(d,list) else d
def menu(u,sem):
    ab=req('POST','/api/auth/login',body={'email':f'{u}@uji.test','password':PW,'semester_id':sem})[1]['userAbility']
    return 'Masuk_Siswa' in {x['subject'] for x in (ab.values() if isinstance(ab,dict) else ab)}

for u in ['admin','waka','tu']:
    print(f'--- {u}: semua kelas sekolahnya')
    st,d=daftar(u); cek('semester terbaru dulu',st==200 and [s['semester_id'] for s in d]==[AKTIF,LALU],(st,str(d)[:200]))
    st,d=rombel(u,AKTIF); cek('kelas semester aktif, tanpa matpil & sekolah lain',st==200 and ids(d,'rombongan_belajar_id')=={A['rombel'],R2},(st,str(d)[:200]))
    st,d=rombel(u,LALU); cek('kelas semester lalu',st==200 and ids(d,'rombongan_belajar_id')=={RL},(st,str(d)[:200]))
    st,d=siswa(u,R2); cek('daftar siswa satu kelas',st==200 and ids(d,'peserta_didik_id')=={PD2} and d[0]['punya_akun'],(st,str(d)[:200]))
    for nama,pd in [('siswa aktif',PD1),('siswa kelas lain',PD2),('siswa semester lalu',PDL)]:
        st,d=masuk(u,pd); cek(f'masuk {nama} 200',st==200 and d['userData']['peserta_didik_id']==pd,(st,str(d)[:200]))
    st,d=siswa(u,Bs['rombel']); cek('kelas sekolah lain 404',st==404,(st,str(d)[:200]))
    st,d=masuk(u,Bs['pd']); cek('siswa sekolah lain 404',st==404,(st,str(d)[:200]))
    cek('menu tampil',menu(u,AKTIF))

print('--- Wali kelas yang sedang berjalan')
st,d=daftar('wali'); cek('hanya semesternya',st==200 and ids(d,'semester_id')=={AKTIF},(st,str(d)[:200]))
st,d=rombel('wali',AKTIF); cek('hanya kelasnya',st==200 and ids(d,'rombongan_belajar_id')=={A['rombel']},(st,str(d)[:200]))
st,d=masuk('wali',PD1); cek('masuk siswa kelasnya 200',st==200 and d['userData']['peserta_didik_id']==PD1,(st,str(d)[:200]))
for nama,pd in [('kelas lain',PD2),('semester lalu milik wali lain',PDL),('sekolah lain',Bs['pd'])]:
    st,d=masuk('wali',pd); cek(f'masuk siswa {nama} 404',st==404 and 'accessToken' not in d,(st,str(d)[:200]))
for r in [R2,RL,Bs['rombel']]:
    st,d=siswa('wali',r); cek('daftar kelas lain 404',st==404,(st,str(d)[:200]))
cek('menu tampil',menu('wali',AKTIF))

print('--- Wali kelas yang sudah berlalu (bekas Admin/Waka/TU tidak ikut berlaku)')
st,d=daftar('bekas'); cek('hanya semester ia menjadi wali',st==200 and ids(d,'semester_id')=={LALU},(st,str(d)[:200]))
st,d=masuk('bekas',PDL); cek('masuk siswa kelas lamanya 200',st==200 and d['userData']['peserta_didik_id']==PDL,(st,str(d)[:200]))
for pd in [PD1,PD2,Bs['pd']]:
    st,d=masuk('bekas',pd,LALU); cek('masuk siswa lain 404',st==404,(st,str(d)[:200]))
cek('menu tampil di semester aktif maupun lama',menu('bekas',AKTIF) and menu('bekas',LALU))

print('--- Ditolak')
for u in ['guru','siswa']:   # guru = wali rombel matpil saja, bukan wali kelas
    for nama,(st,d) in {'semester':daftar(u),'rombel':rombel(u,AKTIF),'siswa':siswa(u,A['rombel']),'masuk':masuk(u,PD1)}.items():
        cek(f'{u} {nama} 403',st==403,(st,str(d)[:200]))
    cek(f'{u} tanpa menu',not menu(u,AKTIF))
for m,p in [('GET','/api/masuk-siswa'),('GET','/api/masuk-siswa/rombel'),('GET','/api/masuk-siswa/siswa'),('POST','/api/masuk-siswa')]:
    st,d=req(m,p); cek(f'tanpa login {m} {p} 401',st==401,(st,str(d)[:100]))

print('--- Sesi yang dihasilkan')
st,d=masuk('wali',PD1); T=d['accessToken']
cek('memakai semester yang diminta',d['semester']['semester_id']==AKTIF)
st,x=req('GET','/api/siswa/beranda',T); cek('portal siswa terbuka',st==200 and x['siswa']['nama'].lower()=='siswa a',(st,str(x)[:200]))
st,x=req('GET','/api/masuk-siswa',T); cek('sesi siswa tidak bisa masuk sebagai siswa lain',st==403,(st,str(x)[:100]))
req('GET','/api/auth/logout',T)
st,x=req('GET','/api/siswa/beranda',T); cek('token siswa dicabut saat kembali',st==401,(st,str(x)[:100]))
st,x=daftar('wali'); cek('sesi asal tetap berlaku',st==200,(st,str(x)[:100]))
st,x=masuk('admin',PD1,'99999'); cek('semester tidak dikenal 422',st==422,(st,str(x)[:100]))
sql(f"delete from users where email='siswa2@uji.test'")
st,x=siswa('admin',R2); cek('siswa tanpa akun ditandai',st==200 and x[0]['punya_akun'] is False,(st,str(x)[:200]))
st,x=masuk('admin',PD2); cek('siswa tanpa akun 404',st==404,(st,str(x)[:100]))
sql("delete from users where email='siswalalu@uji.test'")
bersih()
total()
