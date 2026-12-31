"""Loopback static-source inspector. Never render or fetch submitted source."""
import json
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from accesslens import inspect,naive
BASE=Path(__file__).resolve().parent
def presets():
    return json.loads((BASE/"data/fixtures.json").read_text())
def run(payload):
    if not isinstance(payload,dict):raise ValueError("Expected JSON object.")
    source=payload.get("source")
    r=inspect(source);r["baseline"]=naive(source);return r
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def allowed(self):
        port=self.server.server_port
        return self.headers.get("Host") in {f"127.0.0.1:{port}",f"localhost:{port}"} and self.headers.get("Origin") in {None,f"http://127.0.0.1:{port}",f"http://localhost:{port}"}
    def reply(self,status,data,kind="application/json"):
        if not isinstance(data,bytes):data=json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type",kind);self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if not self.allowed():self.reply(403,{"error":"Local host only."});return
        if self.path=="/":self.reply(200,(BASE/"demo.html").read_bytes(),"text/html; charset=utf-8")
        elif self.path=="/api/presets":self.reply(200,presets())
        else:self.reply(404,{"error":"Not found."})
    def do_POST(self):
        if not self.allowed():self.reply(403,{"error":"Local host only."});return
        if self.path!="/api/inspect":self.reply(404,{"error":"Not found."});return
        try:
            if self.headers.get("Content-Type","").split(";")[0]!="application/json":raise ValueError("JSON required.")
            size=int(self.headers.get("Content-Length","0"))
            if not 1<=size<=400000:raise ValueError("Request exceeds size limit.")
            self.reply(200,run(json.loads(self.rfile.read(size))))
        except (ValueError,TypeError) as e:self.reply(400,{"error":str(e)})
def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument("--port",type=int,default=8768);a=p.parse_args();s=ThreadingHTTPServer(("127.0.0.1",a.port),Handler)
    print(f"AccessLens: http://127.0.0.1:{s.server_port}/  [Ctrl+C to stop]",flush=True)
    try:s.serve_forever()
    except KeyboardInterrupt:pass
    finally:s.server_close()
if __name__=="__main__":main()
