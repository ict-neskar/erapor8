# S3 tiruan: port 9913 berisi foto & logo, 9914 = akses ditolak (403), 9915 = isi bukan gambar
import struct, zlib, threading, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
def png(w,h,rgb):
    c=lambda t,d: struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    return b'\x89PNG\r\n\x1a\n'+c(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+c(b'IDAT',zlib.compress((b'\x00'+bytes(rgb)*w)*h))+c(b'IEND',b'')
ISI={'/uji/2025/2025001.JPG':png(60,80,(200,30,30)),'/uji/neskar_logo.png':png(90,90,(30,30,200))}
def buat(mode):
    class H(BaseHTTPRequestHandler):
        def kirim(s,st,b,t):
            s.send_response(st); s.send_header('Content-Type',t); s.send_header('Content-Length',str(len(b))); s.end_headers()
            if s.command!='HEAD': s.wfile.write(b)
        def do_GET(s):
            k=s.path.split('?')[0]; print(mode,k,flush=True)
            if mode=='tolak': return s.kirim(403,b'<Error><Code>AccessDenied</Code></Error>','application/xml')
            if mode=='rusak': return s.kirim(200,b'<html>bukan gambar</html>','text/html')
            if k in ISI: return s.kirim(200,ISI[k],'image/png')
            s.kirim(404,b'<Error><Code>NoSuchKey</Code></Error>','application/xml')
        do_HEAD=do_GET
        def log_message(*a): pass
    return H
srv=[ThreadingHTTPServer(('127.0.0.1',p),buat(m)) for p,m in ((9913,'isi'),(9914,'tolak'),(9915,'rusak'))]
for x in srv[1:]: threading.Thread(target=x.serve_forever,daemon=True).start()
srv[0].serve_forever()
