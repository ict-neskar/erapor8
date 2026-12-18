"""Uji halaman Wali Kelas: GET /api/walas, get-data, dan simpan (catatan sikap, PKL, kenaikan, kokurikuler, catatan wali)."""
from data_walas import *

DUDI=uid('e',1); MOU=uid('e',2); AKT=uid('e',3)
TABEL=['catatan_budaya_kerja','prakerin','kenaikan_kelas','catatan_wali']
def kosongkan(): sql('; '.join(f'delete from {t}' for t in TABEL))
def bersih_pkl(): sql(f"delete from anggota_akt_pd; delete from akt_pd where akt_pd_id='{AKT}'; delete from mou where mou_id='{MOU}'; delete from dudi where dudi_id='{DUDI}'; delete from ref.budaya_kerja where budaya_kerja_id=1")
siapkan(); bersih_pkl(); kosongkan()
sql("insert into ref.budaya_kerja(budaya_kerja_id,aspek,last_sync) values (1,'Uji',now())")
sql(f"insert into dudi(dudi_id,dudi_id_dapodik,sekolah_id,nama,bidang_usaha_id,nama_bidang_usaha,alamat_jalan,desa_kelurahan,kode_wilayah,lintang,bujur,last_sync) values ('{DUDI}','{DUDI}','{A['sek']}','PT Uji','1','Uji','Jl Uji','X','000000',0,0,now())")
sql(f"insert into mou(mou_id,mou_id_dapodik,id_jns_ks,dudi_id,dudi_id_dapodik,sekolah_id,nomor_mou,judul_mou,tanggal_mulai,tanggal_selesai,nama_dudi,nama_bidang_usaha,last_sync) values ('{MOU}','{MOU}',1,'{DUDI}','{DUDI}','{A['sek']}','1','Uji','2022-07-01','2023-07-01','PT Uji','Uji',now())")
sql(f"insert into akt_pd(akt_pd_id,akt_pd_id_dapodik,sekolah_id,mou_id,id_jns_akt_pd,judul_akt_pd,sk_tugas,a_komunal,last_sync) values ('{AKT}','{AKT}','{A['sek']}','{MOU}',1,'PKL','1',0,now())")
for i,pd in enumerate([PD1,PD2]):
    sql(f"insert into anggota_akt_pd(anggota_akt_pd_id,id_ang_akt_pd,sekolah_id,akt_pd_id,peserta_didik_id,nm_pd,nipd,last_sync) values ('{uid('e',10+i)}','{uid('e',10+i)}','{A['sek']}','{AKT}','{pd}','x','x',now())")

def semua(): return '|'.join(sql(f"select coalesce(string_agg(x::text,';' order by x::text),'') from {t} x") for t in TABEL)
def isian(ids):
    return {
        'catatan-sikap':{'uraian_sikap':{f'{a}#1':'catatan uji' for a in ids}},
        'praktik-kerja-lapangan':{'dudi_id':DUDI,'lokasi_prakerin':{a:'Lokasi' for a in ids},'lama_prakerin':{a:3 for a in ids},'skala':{a:1 for a in ids},'keterangan_prakerin':{a:'baik' for a in ids}},
        'kenaikan-kelas':{'status':{a:3 for a in ids},'nama_kelas':{a:'XII' for a in ids},'rombongan_belajar_id':{},'id_rombel':A['rombel']},
        'kokurikuler':{'uraian_deskripsi':{a:'koku uji' for a in ids}},
        'catatan-walas':{'uraian_deskripsi':{a:'wali uji' for a in ids}},
    }
def identitas(sem=AKTIF,sek=None,guru=None): return {'semester_id':sem,'sekolah_id':sek or A['sek'],'guru_id':guru or A['guru']}
def simpan(t,aksi,ids,**k): return req('POST','/api/walas/save',t,{'aksi':aksi,**identitas(**k),**isian(ids)[aksi]})
def jumlah(aksi,a):
    t,w={'catatan-sikap':('catatan_budaya_kerja',''),'praktik-kerja-lapangan':('prakerin',''),'kenaikan-kelas':('kenaikan_kelas',''),
         'kokurikuler':('catatan_wali'," and type='kokurikuler'"),'catatan-walas':('catatan_wali'," and type='catatan_walas'")}[aksi]
    return int(sql(f"select count(*) from {t} where anggota_rombel_id='{a}' and deleted_at is null{w}"))
SIMPAN=list(isian([AR1]))

# --- Wali kelas sah
# Kokurikuler & Catatan Wali baru ada di semester >= 20251 (periode uji ini 20221);
# jalur suksesnya di uji_kokurikuler.py dan uji_catatan_walas.py
PPA_REVISI=['kokurikuler','catatan-walas']
for aksi in PPA_REVISI:
    kosongkan(); sebelum=semua(); st,d=simpan(tok['wali'],aksi,[AR1]); cek(f'wali simpan {aksi} sebelum 20251 ditolak 403',st==403 and semua()==sebelum,(st,str(d)[:200]))
kosongkan(); sebelum=semua()
st,d=req('POST','/api/walas/save',tok['wali'],{'aksi':'catatan_walas',**identitas(),**isian([AR1])['catatan-walas']})
cek('wali simpan aksi=catatan_walas (ejaan halaman) sebelum 20251 ditolak 403',st==403 and semua()==sebelum,(st,str(d)[:200]))
for aksi in [a for a in SIMPAN if a not in PPA_REVISI]:
    kosongkan(); st,d=simpan(tok['wali'],aksi,[AR1])
    cek(f'wali simpan {aksi} siswanya',st==200 and d['color']=='success' and jumlah(aksi,AR1)==1,(st,str(d)[:200]))
    kosongkan(); st,d=simpan(tok['wali'],aksi,[AR1],sek=Bs['sek'])
    cek(f'{aksi}: sekolah_id kiriman diabaikan',st==200 and jumlah(aksi,AR1)==1 and all(sql(f"select count(*) from {t} where sekolah_id='{Bs['sek']}'")=='0' for t in TABEL),(st,str(d)[:200]))
    for label,asing in [('rombel lain',AR2),('sekolah lain',ARB),('semester lalu',ARL)]:
        kosongkan(); sebelum=semua(); st,d=simpan(tok['wali'],aksi,[AR1,asing])
        cek(f'wali simpan {aksi} siswa {label} 403, tidak berubah',st==403 and semua()==sebelum,(st,str(d)[:200]))

# Halaman Catatan Wali Kelas mengirim aksi dengan garis bawah
st,d=req('GET','/api/walas?aksi=catatan_walas&'+'&'.join(f'{a}={b}' for a,b in identitas().items()),tok['wali'])
cek('wali lihat aksi=catatan_walas (ejaan halaman)',st==200 and 'siswa a' in str(d).lower(),(st,str(d)[:200]))

# PKL: menyimpan tidak menghapus data rombel lain di DUDI yang sama
kosongkan()
sql(f"insert into prakerin(prakerin_id,sekolah_id,anggota_rombel_id,mitra_prakerin,last_sync) values (gen_random_uuid(),'{A['sek']}','{AR2}','PT Uji',now())")
st,d=simpan(tok['wali'],'praktik-kerja-lapangan',[AR1]); cek('PKL wali: data rombel lain tidak terhapus',jumlah('praktik-kerja-lapangan',AR2)==1 and jumlah('praktik-kerja-lapangan',AR1)==1,(st,str(d)[:200]))

# Kenaikan: rombel tujuan kiriman browser tidak dipakai
kosongkan(); b=isian([AR1])['kenaikan-kelas']; b['rombongan_belajar_id']={AR1:Bs['rombel']}
st,d=req('POST','/api/walas/save',tok['wali'],{'aksi':'kenaikan-kelas',**identitas(),**b})
cek('kenaikan: rombongan_belajar_id = rombel wali',sql(f"select rombongan_belajar_id from kenaikan_kelas where anggota_rombel_id='{AR1}'")==A['rombel'],(st,str(d)[:200]))

# --- Selain wali kelas periode aktif
def tolak_simpan(label,t,sem=AKTIF):
    for aksi in SIMPAN:
        kosongkan(); sebelum=semua(); st,d=simpan(t,aksi,[AR1],sem=sem)
        cek(f'{label} simpan {aksi} ditolak, tidak berubah',st==(401 if t is None else 403) and semua()==sebelum,(st,str(d)[:200]))
for u in ['admin','waka','guru','tu','siswa','adminB']: tolak_simpan(u,tok[u])
tolak_simpan('tanpa login',None)
tolak_simpan('bekas wali',tok['bekas'],LALU)
kosongkan(); sebelum=semua(); st,d=simpan(tok['bekas'],'catatan-walas',[ARL],sem=LALU,guru=G['bekas'])
cek('bekas wali simpan ke rombel lamanya 403',st==403 and semua()==sebelum,(st,str(d)[:200]))
sql(f"update rombongan_belajar set guru_id='{G['guru']}' where rombongan_belajar_id='{A['rombel']}'")
tolak_simpan('guru tanpa role wali walau tercatat wali',tok['guru'])
sql(f"update rombongan_belajar set guru_id='{A['guru']}' where rombongan_belajar_id='{A['rombel']}'")
kosongkan(); sebelum=semua(); st,d=simpan(tok['wali'],'catatan-walas',[AR1],sem=LALU); cek('wali: halaman semester lain 422',st==422 and semua()==sebelum,(st,str(d)[:200]))

# --- Baca
def lihat(t,aksi,pilihan=0,**k):
    q=identitas(**k); return req('GET',f"/api/walas?aksi={aksi}&pilihan={pilihan}&"+'&'.join(f'{a}={b}' for a,b in q.items()),t)
BACA=['catatan-sikap','praktik-kerja-lapangan','ketidakhadiran','nilai-ekskul','kenaikan-kelas','cetak-rapor','unduh-legger','kokurikuler','catatan-walas']
def bocor(d): return [n for n in ['siswa lain','siswa lalu','siswa b'] if n in str(d).lower()]
kosongkan()
for aksi in BACA:
    st,d=lihat(tok['wali'],aksi); cek(f'wali lihat {aksi} 200',st==200 and not bocor(d),(st,str(d)[:200]))
    if aksi not in ('praktik-kerja-lapangan','nilai-ekskul'):
        cek(f'{aksi}: siswa rombel sendiri tampil','siswa a' in str(d).lower(),str(d)[:200])
    st,d=lihat(tok['wali'],aksi,guru=G['lain']); cek(f'{aksi}: guru_id kiriman diabaikan',not bocor(d),(st,str(d)[:200]))
    st,d=lihat(tok['wali'],aksi,sek=Bs['sek'],guru=Bs['guru']); cek(f'{aksi}: sekolah_id kiriman diabaikan',not bocor(d),(st,str(d)[:200]))
    for u in ['admin','waka','guru','tu','siswa','adminB',None]:
        st,d=lihat(tok.get(u),aksi,guru=A['guru']); cek(f'{u or "tanpa login"} lihat {aksi} ditolak',st==(401 if u is None else 403),(st,str(d)[:100]))
    if aksi=='cetak-rapor':
        # Cetak Rapor boleh untuk semester yang dipilih saat login, asal wali kelas di semester itu (uji lengkap: uji_cetak_semester.py)
        st,d=lihat(tok['bekas'],aksi,sem=LALU,guru=G['bekas']); cek('bekas wali cetak-rapor semester lalu 200, hanya rombel lamanya',st==200 and 'siswa lalu' in str(d).lower() and 'siswa a' not in str(d).lower(),(st,str(d)[:200]))
        st,d=lihat(tok['wali'],aksi,sem=LALU); cek('wali tanpa role di semester lalu: cetak-rapor 403',st==403,(st,str(d)[:100]))
    else:
        st,d=lihat(tok['bekas'],aksi,sem=LALU,guru=G['bekas']); cek(f'bekas wali lihat {aksi} 403',st==403,(st,str(d)[:100]))
        st,d=lihat(tok['wali'],aksi,sem=LALU); cek(f'wali lihat {aksi} semester lain 422',st==422,(st,str(d)[:100]))

def anggota(t,**lain): return req('POST','/api/walas/get-data',t,{'data':'anggota-pkl','dudi_id':DUDI,**identitas(),**lain})
st,d=anggota(tok['wali']); cek('wali anggota PKL: hanya siswanya',st==200 and 'siswa a' in str(d).lower() and not bocor(d),(st,str(d)[:200]))
for label,k in [('rombongan_belajar_id',{'rombongan_belajar_id':R2}),('guru_id',{'guru_id':G['lain']})]:
    st,d=anggota(tok['wali'],**k); cek(f'anggota PKL: {label} kiriman diabaikan',not bocor(d),(st,str(d)[:200]))
for u in ['admin','waka','guru','tu','siswa','adminB','bekas']:
    st,d=anggota(tok[u]); cek(f'{u} anggota PKL 403',st==403,(st,str(d)[:100]))
for aksi in ['simpan-catatan-walas','semester-wali']:
    st,d=lihat(tok['wali'],aksi); cek(f'aksi tak dikenal ({aksi}) 404',st==404,(st,str(d)[:100]))

# --- Wali matpil (rombel jenis 16) hanya untuk leger rombel matpilnya
jadikan_pilihan('guru')
st,d=lihat(tok['guru'],'unduh-legger',pilihan=1,guru=G['guru']); cek('wali matpil lihat leger matpilnya 200',st==200 and d['rombel']['nama']=='Matpil Uji',(st,str(d)[:200]))
for aksi,p in [('unduh-legger',0),('catatan-walas',1),('cetak-rapor',0)]:
    st,d=lihat(tok['guru'],aksi,pilihan=p,guru=A['guru']); cek(f'wali matpil {aksi} pilihan={p} 403',st==403,(st,str(d)[:100]))

kosongkan(); bersih_pkl(); bersih()
total()
