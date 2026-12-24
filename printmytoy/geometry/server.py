"""Single bounded CAD worker. Send each preview before running fit and print checks."""
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .engine import generate

busy = threading.BoundedSemaphore(1)


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def send_record(self, data):
        raw = (json.dumps(data,separators=(',',':'))+'\n').encode()
        self.wfile.write(f'{len(raw):x}\r\n'.encode()+raw+b'\r\n')
        self.wfile.flush()

    def do_HEAD(self):
        self.close_connection = True
        self.send_response(204 if self.path == '/ready' else 404)
        self.send_header('Connection','close')
        self.end_headers()

    def do_POST(self):
        if self.path!='/armor' or self.headers.get_content_type()!='application/json' or self.headers.get('Origin'):
            return self.send_error(403)
        if not self.headers.get('Content-Length','').isdigit() or not 0<int(self.headers['Content-Length'])<=24576:
            return self.send_error(413)
        payload = self.rfile.read(int(self.headers['Content-Length']))
        if not busy.acquire(timeout=1):
            return self.send_error(429)
        try:
            self.send_response(200)
            self.send_header('Content-Type','application/x-ndjson')
            self.send_header('Connection','close')
            self.send_header('Transfer-Encoding','chunked')
            self.send_header('Cache-Control','no-store, no-transform')
            self.end_headers()
            try:
                for row in generate(json.loads(payload)):
                    self.send_record(row)
            except ValueError as exc:
                self.send_record({'error': str(exc)[:500]})
            except (TypeError, KeyError, IndexError, OverflowError, RecursionError, RuntimeError):
                self.send_record({'error':'Invalid or degenerate shape. Check the dimensions and try a smaller change.'})
            self.wfile.write(b'0\r\n\r\n')
        except (BrokenPipeError,ConnectionResetError):
            pass
        finally:
            busy.release()


if __name__=='__main__':
    server = ThreadingHTTPServer((os.getenv('CAD_HOST','127.0.0.1'),int(os.getenv('CAD_PORT','8798'))),Handler)
    print('Geometry server ready',flush=True)
    server.serve_forever()
