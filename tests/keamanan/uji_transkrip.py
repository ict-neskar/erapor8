"""Transkrip: mapel pilihan (rombel 16) yang ber-ID sama dengan konsentrasi keahlian (rombel 1) harus jadi baris sendiri."""
import io, re, subprocess, zipfile
from umum import *
u=lambda: str(uuid.uuid4())
def sql(q):
    r=subprocess.run([os.environ['UJI_PSQL'],'-h','127.0.0.1','-p',os.environ['DB_PORT'],'-U','postgres','-d','erapor_uji','-At','-v','ON_ERROR_STOP=1','-c','SET session_replication_role=replica','-c',q],capture_output=True,text=True)
    assert r.returncode==0,r.stderr
    return r.stdout.replace('SET','',1).strip()
sek,pd,rb=A['sek'],A['pd'],A['rombel']; ar=sql(f"select anggota_rombel_id from anggota_rombel where rombongan_belajar_id='{rb}'")
klp=sql('select min(kelompok_id) from ref.kelompok') or '0'
rp,arp=u(),u()
sql(f"insert into rombongan_belajar select (jsonb_populate_record(r,jsonb_build_object('rombongan_belajar_id','{rp}','rombel_id_dapodik','{rp}','nama','Pilihan Uji','jenis_rombel',16))).* from rombongan_belajar r where rombongan_belajar_id='{rb}';"
    f"insert into anggota_rombel select (jsonb_populate_record(a,jsonb_build_object('anggota_rombel_id','{arp}','anggota_rombel_id_dapodik','{arp}','rombongan_belajar_id','{rp}'))).* from anggota_rombel a where anggota_rombel_id='{ar}'")
def mapel(rombel,anggota,mid,nama,urut,nilai):
    p=u(); sql(f"insert into pembelajaran(pembelajaran_id,sekolah_id,semester_id,rombongan_belajar_id,mata_pelajaran_id,nama_mata_pelajaran,kelompok_id,no_urut,last_sync) values('{p}','{sek}','20221','{rombel}',{mid},'{nama}',{klp},{urut},now());"
        f"insert into nilai_akhir(nilai_akhir_id,sekolah_id,pembelajaran_id,anggota_rombel_id,kompetensi_id,nilai,last_sync) values('{u()}','{sek}','{p}','{anggota}',4,{nilai},now())")
K=990001; mapel(rb,ar,K,'Konsentrasi Uji',1,81); mapel(rp,arp,K,'Pilihan Uji',2,92); mapel(rp,arp,990002,'Pilihan Lain',3,73)
T=tok['admin']
def lihat():
    st,d=req('GET',f'/api/transkrip/nilai?peserta_didik_id={pd}',T); assert st==200,(st,d)
    return {m['nama']:m for m in d['mapel']}
m=lihat(); n=lambda x,k='rapor': (m.get(x) or {}).get(k) or {}
cek('konsentrasi & pilihan ber-ID sama tampil dua-duanya',n('Konsentrasi Uji').get('12-1')==81 and n('Pilihan Uji').get('12-1')==92,m)
cek('ID baris berbeda',(m['Konsentrasi Uji']['mata_pelajaran_id'],m.get('Pilihan Uji',{}).get('mata_pelajaran_id'))==(K,-K),m)
cek('mapel pilihan tanpa bentrok tetap memakai ID asli',m['Pilihan Lain']['mata_pelajaran_id']==990002,m)
def teks(isi):
    z=zipfile.ZipFile(io.BytesIO(isi)); return ' '.join(z.read(x).decode('utf-8') for x in z.namelist() if x.endswith('.xml'))
st,c,_=req('GET',f"/downloads/transkrip-nilai-siswa/{sek}/{pd}",T,raw=True)
cek('Excel memuat keduanya',st==200 and all(x in teks(c) for x in ('Konsentrasi Uji','Pilihan Uji')),st)
st,c,ct=req('GET',f'/cetak/transkrip-nilai/{pd}/{sek}',T,raw=True); cek('PDF tercetak',st==200 and c[:4]==b'%PDF',(st,ct))
st,c,_=req('GET',f'/downloads/transkrip-nilai-template/{sek}/{rb}/12-1',T,raw=True)
cek('template impor punya kolom keduanya',st==200 and all(x in teks(c) for x in ('Konsentrasi Uji','Pilihan Uji',f'<v>-{K}</v>')),st)
st,d=req('POST','/api/transkrip/impor',T,{'rombongan_belajar_id':rb},files={'berkas':('t.xlsx',c)})
cek('impor template tanpa perubahan tidak menyimpan isian',st==200 and sql('select count(*) from transkrip_nilai_manual')=='0',(st,d))
simpan=lambda v: req('POST','/api/transkrip/nilai',T,{'peserta_didik_id':pd,'nilai':[{'mata_pelajaran_id':-K,'kunci':'12-1','nilai':v}]})
st,d=simpan(95); m=lihat()
cek('Edit Nilai pilihan tidak mengubah konsentrasi',st==200 and n('Pilihan Uji','manual').get('12-1')==95 and not n('Konsentrasi Uji','manual'),(st,d,m))
st,d=simpan(None); m=lihat(); cek('isian dikosongkan: kembali ke nilai rapor',st==200 and not n('Pilihan Uji','manual') and n('Pilihan Uji').get('12-1')==92,(st,d,m))
# Jangan tinggalkan mapel tanpa kelompok: rangkaian berikutnya mencetak rapor siswa yang sama.
sql(f"delete from nilai_akhir where anggota_rombel_id in ('{ar}','{arp}'); delete from pembelajaran where rombongan_belajar_id in ('{rb}','{rp}'); delete from anggota_rombel where anggota_rombel_id='{arp}'; delete from rombongan_belajar where rombongan_belajar_id='{rp}'")
total()
