from umum import *
U=fx['user']; LALU='20212'; AKTIF='20221'
def login(u,sem=AKTIF,pw=PW): return req('POST','/api/auth/login',body={'email':f'{u}@uji.test','password':pw,'semester_id':sem})
tok['bekas']=login('bekas',LALU)[1]['accessToken']
def sebagai(t,sem): return req('POST','/api/setting/login-sebagai',t,{'user_id':U['guru'],'semester_id':sem})
def pwptk(t,sem,pw): return req('POST','/api/setting/password-ptk',t,{'semester_id':sem,'password':pw})
def unduh(t,sem): return req('GET',f'/api/setting/unduh-pengguna?jenis=ptk&semester_id={sem}',t,raw=True)
for u in ['bekas','waka','guru','wali','tu','siswa']:
    print(f'--- {u}')
    for label,sem in [('semester aktif',AKTIF),('semester lalu',LALU)]:
        st,d=sebagai(tok[u],sem); cek(f'masuk sebagai guru ({label}) 403',st==403,(st,str(d)[:80]))
        st,d=pwptk(tok[u],sem,PW+'-bajak'); cek(f'ubah password PTK ({label}) 403',st==403,(st,str(d)[:120]))
        st,c,ct=unduh(tok[u],sem); cek(f'unduh daftar pengguna ({label}) 403',st==403,(st,ct))
cek('password PTK tidak berubah',login('guru')[0]==200,'login guru gagal')
print('--- admin')
for label,sem in [('semester aktif',AKTIF),('semester lalu',LALU)]:
    st,d=sebagai(tok['admin'],sem); cek(f'masuk sebagai guru ({label}) 200',st==200 and d['userData']['user_id']==U['guru'] and d['semester']['semester_id']==sem,(st,str(d)[:150]))
    st,c,ct=unduh(tok['admin'],sem); cek(f'unduh daftar pengguna ({label}) 200',st==200 and c[:2]==b'PK',(st,c[:150]))
    st,d=pwptk(tok['admin'],sem,PW+'-baru'); cek(f'ubah password PTK ({label}) 200',st==200 and d['color']=='success',(st,str(d)[:150]))
cek('password baru berlaku',login('guru',pw=PW+'-baru')[0]==200)
total()
