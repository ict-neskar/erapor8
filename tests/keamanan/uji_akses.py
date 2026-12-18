from umum import *

for u in tok:
    boleh=u in('admin','waka'); T=tok[u]
    print(f'--- {u}')
    menu={'Cetak_Rapor_Kelas','Transkrip_Nilai'} if boleh else ({'Transkrip_Nilai'} if u=='tu' else set())
    cek('ability menu',abil[u]&{'Cetak_Rapor_Kelas','Transkrip_Nilai'}==menu,abil[u])
    exp=200 if boleh else 403
    for m,p,b in [('GET','/api/transkrip',None),('GET','/api/transkrip/rombel?semester_id=20221',None),('GET',f"/api/transkrip/siswa?rombongan_belajar_id={A['rombel']}",None),('GET',f"/api/transkrip/nilai?peserta_didik_id={A['pd']}",None),('POST','/api/transkrip/nilai',{'peserta_didik_id':A['pd'],'nilai':[]}),('POST','/api/transkrip/setelan',{'desimal':'2','kertas':'A4','nomor':'N/{nis}'})]:
        mau=200 if u=='tu' and m=='GET' and '/nilai' not in p else exp  # TU: hanya lihat daftar
        st,d=req(m,p,T,b); cek(f'{m} {p.split("?")[0]} = {mau}',st==mau,(st,d))
    st,d=req('POST','/api/transkrip/impor',T,{'rombongan_belajar_id':A['rombel']},files={'berkas':('a.xlsx',b'PK\x03\x04rusak')})
    cek('impor ditolak untuk non-pengelola' if not boleh else 'impor tidak 403',(st==403) != boleh,(st,str(d)[:200]))
for u in ['admin','waka']:
    T=tok[u]; print(f'--- {u}: batas sekolah & cetak')
    st,d=req('GET','/api/auth/user',T)
    st,d=req('GET',f"/api/transkrip/siswa?rombongan_belajar_id={Bs['rombel']}",T); cek('siswa rombel sekolah lain kosong',st==200 and d['siswa']==[],d)
    st,d=req('GET',f"/api/transkrip/nilai?peserta_didik_id={Bs['pd']}",T); cek('nilai siswa sekolah lain 404',st==404,(st,d))
    st,d=req('POST','/api/transkrip/nilai',T,{'peserta_didik_id':Bs['pd'],'nilai':[]}); cek('simpan nilai sekolah lain 404',st==404,(st,d))
    st,d=req('POST','/api/transkrip/impor',T,{'rombongan_belajar_id':Bs['rombel']},files={'berkas':('a.xlsx',b'PK\x03\x04x')}); cek('impor rombel sekolah lain ditolak',st in(404,422),(st,str(d)[:200]))
    st,d=req('POST','/api/monitoring/get-data',T,{'data':'rombel','semester_id':'20221','sekolah_id':Bs['sek']}); cek('get-data rombel: sekolah_id kiriman diabaikan',st==200 and [r['nama'] for r in d]==['XII A'],str(d)[:200])
    st,d=req('POST','/api/monitoring/get-data',T,{'data':'siswa','rombongan_belajar_id':Bs['rombel']}); cek('get-data siswa rombel sekolah lain 404',st==404,(st,str(d)[:200]))
    st,d=req('POST','/api/monitoring/get-data',T,{'data':'siswa','rombongan_belajar_id':A['rombel']}); cek('get-data siswa sendiri',st==200 and len(d['data_siswa'])==1,str(d)[:200])
    def sah(jenis,**k):  # rapor: hanya lewat tautan bertanda tangan dari /api/cetak/tautan
        st,d=req('POST','/api/cetak/tautan',T,{'jenis':jenis,'peserta_didik_id':A['pd'],'semester_id':'20221',**k}); return d['url'] if st==200 else f'/tautan-gagal-{st}'
    for n,p in [('PDF transkrip',f"/cetak/transkrip-nilai/{A['pd']}/{A['sek']}"),('PDF halaman depan',sah('rapor-cover')),('PDF rapor akademik',sah('rapor-akademik')),('PDF dokumen pendukung',sah('rapor-pelengkap')),('Excel kelas',f"/downloads/transkrip-nilai/{A['sek']}/{A['rombel']}"),('Excel siswa',f"/downloads/transkrip-nilai-siswa/{A['sek']}/{A['pd']}")]:
        st,c,ct=req('GET',p,T,raw=True); cek(n,st==200 and (c[:4]==b'%PDF' if n.startswith('PDF') else c[:2]==b'PK'),(st,ct,c[:150]))
    st,c,ct=req('GET',f"/downloads/transkrip-nilai-template/{A['sek']}/{A['rombel']}/12-1",T,raw=True)
    cek('unduh template',st==200 and c[:2]==b'PK',(st,c[:150]))
    st,d=req('POST','/api/transkrip/impor',T,{'rombongan_belajar_id':A['rombel']},files={'berkas':('t.xlsx',c)}); cek('impor template sah',st==200,(st,str(d)[:200]))
print('--- ubah role')
U=fx['user']; per='2022/2023 Ganjil'
def punya(uid,role):
    st,d=req('POST','/api/setting/detil-user',tok['admin'],{'user_id':uid,'periode_aktif':per})
    return any(r['name']==role for t in [d['permission']] for r in t)
for u in ['waka','guru','wali','tu','siswa']:
    st,d=req('POST','/api/setting/update-akses',tok[u],{'user_id':U[u],'akses':['admin'],'periode_aktif':per}); cek(f'{u} update-akses 403',st==403,(st,d))
    st,d=req('POST','/api/setting/update-user',tok[u],{'aksi':'hapus-akses','user_id':U['admin'],'role':'admin','periode_aktif':per}); cek(f'{u} hapus-akses 403',st==403,(st,d))
    st,d=req('POST','/api/setting/generate-pengguna',tok[u],{'aksi':'pd','sekolah_id':A['sek'],'semester_id':'20221','periode_aktif':per}); cek(f'{u} generate-pengguna 403',st==403,(st,d))
st,d=req('POST','/api/setting/update-akses',tok['admin'],{'user_id':U['guru'],'akses':['waka'],'periode_aktif':per}); cek('admin update-akses 200',st==200,(st,d))
st,d=req('POST','/api/setting/update-user',tok['admin'],{'aksi':'hapus-akses','user_id':U['guru'],'role':'waka','periode_aktif':per}); cek('admin hapus-akses 200',st==200 and d['color']=='success',(st,d))
st,d=req('POST','/api/setting/update-akses',tok['admin'],{'user_id':U['korbanB'],'akses':['waka'],'periode_aktif':per}); cek('admin ubah role sekolah lain 403',st==403,(st,d))
st,d=req('POST','/api/setting/generate-pengguna',tok['admin'],{'aksi':'pd','sekolah_id':Bs['sek'],'semester_id':'20221','periode_aktif':per}); cek('admin generate sekolah lain 403',st==403,(st,d))
st,d=req('POST','/api/setting/generate-pengguna',tok['admin'],{'aksi':'pd','sekolah_id':A['sek'],'semester_id':'20221','periode_aktif':per}); cek('admin generate sekolah sendiri',st==200,(st,str(d)[:200]))
total()
