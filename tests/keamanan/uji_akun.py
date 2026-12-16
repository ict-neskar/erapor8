from umum import *
U=fx['user']; per='2022/2023 Ganjil'
def login(u,pw=PW): return req('POST','/api/auth/login',body={'email':f'{u}@uji.test','password':pw,'semester_id':'20221'})[0]
tok['korbanB']=req('POST','/api/auth/login',body={'email':'korbanB@uji.test','password':PW,'semester_id':'20221'})[1]['accessToken']
def detil(t,uid): return req('POST','/api/setting/detil-user',t,{'user_id':uid,'periode_aktif':per})
def reset(t,uid): return req('POST','/api/setting/update-user',t,{'aksi':'reset-password','user_id':uid})
def daftar(t,sek): return req('GET',f'/api/setting/users?sekolah_id={sek}&periode_aktif=2022%2F2023%20Ganjil&semester_id=20221&jenis=ptk&per_page=50',t)
for u in ['waka','guru','wali','tu','siswa']:
    lain='guru' if u!='guru' else 'waka'
    print(f'--- {u}')
    for n,t in [('akun lain',U[lain]),('akun admin',U['admin']),('akun sekolah lain',U['korbanB']),('akun tak ada',str(uuid.uuid4()))]:
        st,d=detil(tok[u],t); cek(f'detil-user {n} 403 tanpa password',st==403 and 'default_password' not in json.dumps(d),(st,d))
        st,d=reset(tok[u],t); cek(f'reset-password {n} 403',st==403,(st,d))
    st,d=daftar(tok[u],A['sek']); cek('daftar pengguna 403',st==403 and 'default_password' not in json.dumps(d),(st,str(d)[:200]))
    st,d=detil(tok[u],U[u]); cek('detil-user akun sendiri 200',st==200 and d['user']['user_id']==U[u],(st,str(d)[:200]))
cek('password akun lain tidak berubah',login('admin')==200 and login('guru')==200 and login('korbanB')==200)
print('--- admin')
st,d=detil(tok['admin'],U['guru']); cek('detil-user sekolah sendiri 200',st==200 and 'password_bawaan' in d['user'] and 'password' not in d['user'],(st,str(d)[:200]))
st,d=detil(tok['admin'],U['korbanB']); cek('detil-user sekolah lain 403',st==403,(st,d))
st,d=reset(tok['admin'],U['korbanB']); cek('reset sekolah lain 403',st==403,(st,d))
st,d=daftar(tok['admin'],A['sek']); cek('daftar pengguna sekolah sendiri 200',st==200 and d['data']['total']>0,(st,str(d)[:200]))
st,d=daftar(tok['admin'],Bs['sek']); cek('daftar pengguna sekolah lain 403',st==403,(st,str(d)[:200]))
st,d=reset(tok['admin'],U['tu']); cek('reset sekolah sendiri 200',st==200 and d['color']=='success',(st,d))
bawaan=detil(tok['admin'],U['tu'])[1]['user']['default_password']
cek('login dengan password bawaan hasil reset',login('tu',bawaan)==200 and login('tu')==422)
print('--- akun sendiri')
st,d=reset(tok['wali'],U['wali']); cek('reset password sendiri 200',st==200 and d['color']=='success',(st,d))
total()
