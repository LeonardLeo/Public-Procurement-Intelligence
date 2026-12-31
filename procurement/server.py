"""Loopback-only, read-only aggregate evidence viewer."""
from .http_boundary import LocalServer,LocalHandler,allowed_request
from pathlib import Path
import json
import hashlib
from .competition_demo import report as competition_demo
from .lifecycle_demo import report as lifecycle_demo
DEMOS={"/api/competition-demo":competition_demo,"/api/lifecycle-demo":lifecycle_demo}
ROOT=Path(__file__).resolve().parents[1]
STATIC=ROOT/"procurement"/"web"
EVIDENCE=ROOT/"docs"/"evidence"
SCOTTISH_REPORT=ROOT/"docs"/"research"/"scottish-history-2024-2025.json"
SCOTTISH_SHA256="45b4b9e85d6827b814379953397eb68d3752f6eac5c2c4505373fdc99b7f2905"
FILES={"/scottish":(STATIC/"scottish.html","text/html; charset=utf-8"),"/scottish.js":(STATIC/"scottish.js","text/javascript; charset=utf-8"),"/api/scottish-history":(SCOTTISH_REPORT,"application/json"),"/":(STATIC/"index.html","text/html; charset=utf-8"),"/app.css":(STATIC/"app.css","text/css; charset=utf-8"),"/app.js":(STATIC/"app.js","text/javascript; charset=utf-8"),"/competition.js":(STATIC/"competition.js","text/javascript; charset=utf-8"),"/lifecycle.js":(STATIC/"lifecycle.js","text/javascript; charset=utf-8"),
       "/api/initial":(EVIDENCE/"initial-source-probe.json","application/json"),"/api/history":(EVIDENCE/"record-history.json","application/json"),"/api/cohorts":(EVIDENCE/"cohort-network.json","application/json"),"/api/reference":(EVIDENCE/"reference-merge.json","application/json"),"/api/identity-recovered":(EVIDENCE/"identity-diagnostics-recovered.json","application/json")}
class Handler(LocalHandler):
    def do_GET(self):
        if not allowed_request(self):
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
            if self.path=="/api/scottish-history" and hashlib.sha256(data).hexdigest()!=SCOTTISH_SHA256:raise ValueError("Aggregate fingerprint changed")
        except (OSError,ValueError):self.send_error(503);return
        self.send_response(200)
        self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(data)))
        self.end_headers();self.wfile.write(data)
    def log_message(self,*args):pass
def make_server(port=8000):
    return LocalServer(("127.0.0.1",port),Handler)
if __name__=="__main__":
    with make_server() as s:
        print("Research workbench: http://127.0.0.1:8000",flush=True)
        s.serve_forever()
