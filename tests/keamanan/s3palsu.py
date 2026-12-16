from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
class H(BaseHTTPRequestHandler):
    def do_GET(s):
        if 'list-type' in s.path or 'prefix=' in s.path:
            b=b'<?xml version="1.0"?><ListBucketResult><Name>uji</Name><KeyCount>0</KeyCount><IsTruncated>false</IsTruncated></ListBucketResult>'
            s.send_response(200); s.send_header('Content-Type','application/xml'); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
        else:
            s.send_response(404); s.send_header('Content-Length','0'); s.end_headers()
    def do_HEAD(s): s.send_response(404); s.send_header('Content-Length','0'); s.end_headers()
    def log_message(*a): pass
ThreadingHTTPServer(('127.0.0.1',9911),H).serve_forever()
