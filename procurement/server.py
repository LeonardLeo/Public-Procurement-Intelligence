"""Loopback-only, read-only aggregate evidence viewer."""
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import json
from .competition_demo import report as competition_demo
from .lifecycle_demo import report as lifecycle_demo
DEMOS={"/api/competition-demo":competition_demo,"/api/lifecycle-demo":lifecycle_demo}
ROOT=Path(__file__).resolve().parents[1]
STATIC=ROOT/"procurement"/"web"
EVIDENCE=ROOT/"docs"/"evidence"
FILES={"/":(STATIC/"index.html","text/html; charset=utf-8"),"/app.css":(STATIC/"app.css","text/css; charset=utf-8"),"/app.js":(STATIC/"app.js","text/javascript; charset=utf-8"),"/competition.js":(STATIC/"competition.js","text/javascript; charset=utf-8"),"/lifecycle.js":(STATIC/"lifecycle.js","text/javascript; charset=utf-8"),
       "/api/initial":(EVIDENCE/"initial-source-probe.json","application/json"),"/api/history":(EVIDENCE/"record-history.json","application/json"),"/api/cohorts":(EVIDENCE/"cohort-network.json","application/json"),"/api/reference":(EVIDENCE/"reference-merge.json","application/json"),"/api/identity-recovered":(EVIDENCE/"identity-diagnostics-recovered.json","application/json")}
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        allowed={"localhost:"+str(self.server.server_port),"127.0.0.1:"+str(self.server.server_port)}
        if len(self.headers.get_all("Host",[]))!=1 or self.headers.get("Host") not in allowed or self.headers.get("Sec-Fetch-Site") in ("cross-site","same-site"):

            self.send_error(403);return
        if self.path not in FILES and self.path not in DEMOS:
            self.send_error(404);return
        try:
            if self.path in DEMOS:
                content_type="application/json"
                data=json.dumps(DEMOS[self.path](),allow_nan=False).encode()
            else:
                p,content_type=FILES[self.path]
                with p.open("rb") as src:data=src.read(4*1024*1024+1)
            if len(data)>4*1024*1024:raise ValueError()
        except (OSError,ValueError):self.send_error(503);return
        self.send_response(200)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Content-Security-Policy","default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Cache-Control","no-store")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Cross-Origin-Resource-Policy","same-origin")
        self.end_headers();self.wfile.write(data)
    def log_message(self,*args):pass
def make_server(port=8000):
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)
if __name__=="__main__":
    with make_server() as s:
        print("Research workbench: http://127.0.0.1:8000",flush=True)
        s.serve_forever()
