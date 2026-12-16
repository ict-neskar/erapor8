from umum import *
tok={}; abil={}
for u,sem in [(x,'20221') for x in ['admin','waka','guru','wali','tu','siswa','adminB']]+[('bekas','20212')]:
    st,d=req('POST','/api/auth/login',body={'email':f'{u}@uji.test','password':PW,'semester_id':sem})
    tok[u]=d['accessToken']; ab=d['userAbility']; ab=ab.values() if isinstance(ab,dict) else ab
    abil[u]={x['subject'] for x in ab}
LIHAT=['/api/transkrip','/api/transkrip/rombel?semester_id=20221',f"/api/transkrip/siswa?rombongan_belajar_id={A['rombel']}"]
def ubah(T,k):
    yield 'GET nilai', req('GET',f"/api/transkrip/nilai?peserta_didik_id={k['pd']}",T)
    yield 'POST nilai', req('POST','/api/transkrip/nilai',T,{'peserta_didik_id':k['pd'],'nilai':[]})
    yield 'POST setelan', req('POST','/api/transkrip/setelan',T,{'desimal':'2','kertas':'A4','nomor':'N/{nis}'})
    yield 'POST impor', req('POST','/api/transkrip/impor',T,{'rombongan_belajar_id':k['rombel']},files={'berkas':('a.xlsx',b'PK\x03\x04rusak')})
for u in ['admin','waka','tu']:
    T=tok[u]; print(f'--- {u}')
    st,d=req('GET',LIHAT[0],T); cek(f'{u} index 200, boleh_kelola={u!="tu"}',st==200 and d.get('boleh_kelola')==(u!='tu'),(st,str(d)[:120]))
    st,d=req('GET',LIHAT[1],T); cek(f'{u} daftar rombel 200',st==200 and [r['nama'] for r in d]==['XII A'],(st,str(d)[:120]))
    st,d=req('GET',LIHAT[2],T); cek(f'{u} daftar siswa 200',st==200 and len(d['siswa'])==1,(st,str(d)[:120]))
    cek(f'{u} menu Transkrip Nilai','Transkrip_Nilai' in abil[u],abil[u])
    st,d=req('GET',f"/api/transkrip/siswa?rombongan_belajar_id={Bs['rombel']}",T); cek(f'{u} rombel sekolah lain kosong',st==200 and d['siswa']==[],(st,str(d)[:120]))
    for n,p in [('PDF',f"/cetak/transkrip-nilai/{A['pd']}/{A['sek']}"),('Excel kelas',f"/downloads/transkrip-nilai/{A['sek']}/{A['rombel']}"),('Excel siswa',f"/downloads/transkrip-nilai-siswa/{A['sek']}/{A['pd']}")]:
        st,c,ct=req('GET',p,T,raw=True); cek(f'{u} {n}',st==200 and c[:4 if n=='PDF' else 2]==(b'%PDF' if n=='PDF' else b'PK'),(st,ct))
for n,(st,d) in ubah(tok['tu'],A): cek(f'tu {n} 403',st==403,(st,str(d)[:120]))
cek('tu tidak dapat menu Cetak Rapor Kelas','Cetak_Rapor_Kelas' not in abil['tu'],abil['tu'])
for u in ['admin','waka']:
    for n,(st,d) in ubah(tok[u],A): cek(f'{u} {n} tidak 403',st!=403,(st,str(d)[:120]))
for u in ['bekas','guru','wali','siswa']:
    print(f'--- {u}')
    for p in LIHAT:
        st,d=req('GET',p,tok[u]); cek(f'{u} {p.split("?")[0]} 403',st==403,(st,str(d)[:80]))
    for n,(st,d) in ubah(tok[u],A): cek(f'{u} {n} 403',st==403,(st,str(d)[:80]))
    if u!='bekas': cek(f'{u} tanpa menu Transkrip Nilai','Transkrip_Nilai' not in abil[u],abil[u])
print('--- akun sekolah lain (Admin B)')
st,d=req('GET',LIHAT[2],tok['adminB']); cek('adminB siswa rombel A kosong',st==200 and d['siswa']==[],(st,str(d)[:120]))
for n,(st,d) in ubah(tok['adminB'],A):
    if n!='POST setelan': cek(f'adminB {n} sekolah A 404',st==404 or (n=='POST impor' and st==422),(st,str(d)[:120]))
total()
