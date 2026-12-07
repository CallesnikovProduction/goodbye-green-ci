#!/usr/bin/env python3
"""Local nginx integration test with fake upstream; no Docker or Internet needed.
Requires nginx installed. Uses temporary configuration and dummy token.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, os, socket, subprocess, tempfile, threading, time, urllib.request, urllib.error

ROOT = Path(__file__).resolve().parents[1]
seen = []
class Backend(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        seen.append((self.path,self.headers.get('Authorization'),self.headers.get('Cookie'),None))
        body=b'{"data":[{"id":"auto"}]}'
        self.send_response(200); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        seen.append((self.path,self.headers.get('Authorization'),self.headers.get('Cookie'),payload))
        body=b'data: {"choices":[]}\n\ndata: [DONE]\n\n'
        self.send_response(200); self.send_header('Content-Type','text/event-stream'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)

server=ThreadingHTTPServer(('127.0.0.1',0),Backend)
threading.Thread(target=server.serve_forever,daemon=True).start()
with socket.socket() as s:
    s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
with tempfile.TemporaryDirectory(prefix='ggci-relay-') as d:
    p=Path(d); (p/'auth.conf').write_text('proxy_set_header Authorization "Bearer mock-only";\n')
    config=(ROOT/'docker/relay/nginx.conf').read_text().replace('/tmp/',d+'/').replace('/run/lab-secrets/upstream-auth.conf',str(p/'auth.conf')).replace('listen 8080;',f'listen 127.0.0.1:{port};').replace('set $backend freellmapi:3001;',f'set $backend 127.0.0.1:{server.server_port};')
    (p/'nginx.conf').write_text(config)
    # nginx may drop worker privileges if started as root; no real token here.
    if os.getuid()==0:
        (p/'nginx.conf').write_text('user root;\n'+config)
    cmd=['nginx','-p',d+'/', '-c',str(p/'nginx.conf')]
    subprocess.run(cmd+['-t'],check=True)
    proc=subprocess.Popen(cmd+['-g','daemon off;'],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    def call(path, data=None):
        req=urllib.request.Request(f'http://127.0.0.1:{port}'+path,data=data,headers={'Authorization':'Bearer attacker-controlled','Cookie':'bad=1','Content-Type':'application/json'})
        try:
            with urllib.request.urlopen(req,timeout=3) as r: return r.status,r.read()
        except urllib.error.HTTPError as e: return e.code,e.read()
    try:
        for i in range(30):
            try:
                if call('/healthz')[0]==200: break
            except OSError: time.sleep(.1)
        assert call('/v1/models')[0]==200
        payload=b'{"model":"auto","stream":true}'
        code,body=call('/v1/chat/completions',payload)
        assert code==200 and b'[DONE]' in body
        assert call('/api/ping')[0]==404
        assert call('/v1/chat/completions')[0]==405
        assert call('/v1/models',b'{}')[0]==405
        assert seen == [('/v1/models','Bearer mock-only',None,None),('/v1/chat/completions','Bearer mock-only',None,json.loads(payload))],seen
        print('PASS: nginx config, fixed paths, auth override, no cookie forwarding, completion payload/SSE content, rejected admin and wrong-method requests')
    finally:
        proc.terminate(); proc.communicate(timeout=5)
        server.shutdown()
