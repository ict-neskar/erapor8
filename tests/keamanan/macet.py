import socket, time
s=socket.socket(); s.bind(('127.0.0.1',9912)); s.listen(100); keep=[]
while True:
    c,_=s.accept(); keep.append(c)   # terima koneksi, tidak pernah menjawab
