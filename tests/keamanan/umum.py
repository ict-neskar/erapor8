"""Pembantu bersama rangkaian uji keamanan. Semua alamat & sandi datang dari lingkungan (lihat jalankan.sh)."""
import json, os, urllib.request, urllib.error, uuid, sys
B=os.environ['UJI_URL']
PW=os.environ['UJI_SANDI']                  # sandi akun contoh, dibuat acak setiap kali dijalankan
fx=json.load(open(sys.argv[1]))
A,Bs=fx['A'],fx['B']
def req(method,path,token=None,body=None,files=None,raw=False):
    h={'Accept':'application/json'}; data=None
    if token: h['Authorization']='Bearer '+token
    if files:
        bd=uuid.uuid4().hex; h['Content-Type']='multipart/form-data; boundary='+bd; data=b''
        for k,v in (body or {}).items(): data+=f'--{bd}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        for k,(fn,c) in files.items(): data+=f'--{bd}\r\nContent-Disposition: form-data; name="{k}"; filename="{fn}"\r\nContent-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet\r\n\r\n'.encode()+c+b'\r\n'
        data+=f'--{bd}--\r\n'.encode()
    elif body is not None: h['Content-Type']='application/json'; data=json.dumps(body).encode()
    try:
        r=urllib.request.urlopen(urllib.request.Request(B+path,data=data,headers=h,method=method),timeout=60)
        st,c,ct=r.status,r.read(),r.headers.get('content-type','')
    except urllib.error.HTTPError as e: st,c,ct=e.code,e.read(),e.headers.get('content-type','')
    if raw: return st,c,ct
    try: return st,json.loads(c)
    except Exception: return st,c[:300]
fail=0
def cek(nama,ok,info=''):
    global fail
    print(('LULUS ' if ok else 'GAGAL ')+nama+('' if ok else f'  -> {info}'))
    fail+=not ok
def total(): print('TOTAL GAGAL:',fail)
# Token & menu (ability) tiap akun contoh di periode aktif
tok={};abil={}
for u in ['admin','waka','guru','wali','tu','siswa']:
    st,d=req('POST','/api/auth/login',body={'email':f'{u}@uji.test','password':PW,'semester_id':'20221'})
    assert st==200,(u,st,d)
    tok[u]=d['accessToken']; ab=d['userAbility']; ab=ab.values() if isinstance(ab,dict) else ab
    abil[u]={x['subject'] for x in ab}
