"""Pengaman: server uji harus memakai folder storage sementara, bukan storage/ milik repo. Gagal = hentikan."""
import os
from umum import *

folder = os.environ['LARAVEL_STORAGE_PATH'] + '/app/private/e-rapor-smk'
os.makedirs(folder, exist_ok=True)
tanda = folder + '/tanda-uji.zip'
open(tanda, 'wb').close()
st, d = req('GET', '/api/setting?data=backup&semester_id=20221', tok['admin'])
os.remove(tanda)
if st != 200 or not any(f['fileName'].endswith('tanda-uji.zip') for f in d['files']):
    sys.exit('Berhenti: server tidak memakai storage sementara.')
