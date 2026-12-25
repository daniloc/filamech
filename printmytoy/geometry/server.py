"""Single bounded CAD worker. Send each preview before running fit and print checks."""
import json
import os
import threading
import subprocess
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .engine import generate

busy = threading.BoundedSemaphore(1)
rendering = threading.BoundedSemaphore(1)
renderer = Path(__file__).resolve().parents[1]/'scripts/render-card.mjs'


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

    def render_card(self, payload):
        # A render can request the same preview meshes as the editor. Never
        # hold the CAD semaphore while waiting for that second request.
        if not rendering.acquire(timeout=2):
            return self.send_error(429)
        try:
            result = subprocess.run(['node',str(renderer)],input=payload,stdout=subprocess.PIPE,
                                    timeout=80,check=True)
            data=result.stdout
            if not data.startswith(b'\xff\xd8'):
                return self.send_error(502)
            self.send_response(200)
            self.send_header('Content-Type','image/jpeg')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        except (OSError,subprocess.SubprocessError):
            self.send_error(503)
        finally:
            rendering.release()

    def do_POST(self):
        if self.path not in ('/armor','/card','/visual') or self.headers.get_content_type()!='application/json' or self.headers.get('Origin'):
            return self.send_error(403)
        if not self.headers.get('Content-Length','').isdigit() or not 0<int(self.headers['Content-Length'])<=(32000 if self.path=='/card' else 24576):
            return self.send_error(413)
        payload = self.rfile.read(int(self.headers['Content-Length']))
        if self.path=='/card':
            return self.render_card(payload)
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
                for row in generate(json.loads(payload), preview_only=self.path=='/visual'):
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
